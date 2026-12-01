# Shared helpers for this lab's live checks. check.py runs this file in its own
# globals, so wants(), kubectl(), get() and command() are available here.
import ipaddress
import json

NETWORKS = 'k8s.v1.cni.cncf.io/networks'
NETWORK_STATUS = 'k8s.v1.cni.cncf.io/network-status'
POD_NETWORK = ipaddress.ip_network('10.244.0.0/16')


def attachment_config(namespace, name):
    """spec.config of a NetworkAttachmentDefinition, parsed as JSON."""
    definition = get('network-attachment-definitions.k8s.cni.cncf.io', name, namespace)
    text = definition.get('spec', {}).get('config') or ''
    try:
        return json.loads(text)
    except ValueError:
        raise AssertionError(f'spec.config of {name} in {namespace} is not valid JSON')


def plugins_of(config):
    """The plugin list of a configuration list, or the single plugin of a configuration."""
    return config.get('plugins') or [config]


def main_plugin(config, plugin_type):
    found = [plugin for plugin in plugins_of(config) if plugin.get('type') == plugin_type]
    assert found, f'The configuration has no {plugin_type} plugin'
    return found[0]


def requested_networks(pod):
    """The networks annotation as a list of objects with name, namespace and interface."""
    value = (pod['metadata'].get('annotations') or {}).get(NETWORKS, '').strip()
    assert value, 'The pod has no ' + NETWORKS + ' annotation'
    if value.startswith('['):
        try:
            return json.loads(value)
        except ValueError:
            raise AssertionError('The networks annotation is not valid JSON')
    items = []
    for item in (part.strip() for part in value.split(',')):
        if not item:
            continue
        entry = {}
        if '@' in item:
            item, entry['interface'] = item.split('@', 1)
        if '/' in item:
            entry['namespace'], item = item.split('/', 1)
        entry['name'] = item
        items.append(entry)
    return items


def ready_pod(namespace, name):
    pod = get('pod', name, namespace)
    status = pod.get('status', {})
    ready = any(condition['type'] == 'Ready' and condition['status'] == 'True' for condition in status.get('conditions', []))
    assert status.get('phase') == 'Running' and ready, f'Pod {name} in {namespace} must be Running and Ready'
    return pod


def pod_command(namespace, pod, *args):
    return command(['kubectl', '-n', namespace, 'exec', pod, '--', *args], success=False)


def interface_addresses(namespace, pod, interface):
    """IPv4 addresses (with prefix) of one interface inside a pod."""
    result = pod_command(namespace, pod, 'ip', '-4', 'addr', 'show', 'dev', interface)
    assert result.returncode == 0, f'Pod {pod} has no interface {interface}'
    found = []
    for line in result.stdout.splitlines():
        words = line.split()
        if len(words) > 1 and words[0] == 'inet':
            found.append(ipaddress.ip_interface(words[1]))
    assert found, f'Interface {interface} of pod {pod} has no IPv4 address'
    return found


def expect_pod_network(namespace, pod):
    """eth0 must keep an address from the flannel pod range."""
    addresses = interface_addresses(namespace, pod, 'eth0')
    assert any(address.ip in POD_NETWORK for address in addresses), f'eth0 of {pod} has no address in {POD_NETWORK}'


def status_entry(pod, interface):
    value = (pod['metadata'].get('annotations') or {}).get(NETWORK_STATUS)
    assert value, f'Multus wrote no {NETWORK_STATUS} annotation on the pod'
    for entry in json.loads(value):
        if entry.get('interface') == interface:
            return entry
    raise AssertionError(f'The {NETWORK_STATUS} annotation does not list the interface {interface}')


def in_range(address, first, last):
    return ipaddress.ip_address(first) <= address <= ipaddress.ip_address(last)

NS = 'starfleet-083-050-01-03'
SUBNET = ipaddress.ip_network('192.168.90.0/24')


def backend_net():
    """The ipvlan plugin of the NetworkAttachmentDefinition backend-net."""
    return main_plugin(attachment_config(NS, 'backend-net'), 'ipvlan')


def gateway():
    """The running pod gateway, attached to backend-net as back0."""
    pod = get('pod', 'gateway', NS)
    wanted = [item for item in requested_networks(pod) if item.get('name') == 'backend-net']
    assert len(wanted) == 1, 'The networks annotation of gateway must ask for backend-net once'
    assert wanted[0].get('namespace') in (None, NS), 'gateway must use backend-net from ' + NS
    assert wanted[0].get('interface') == 'back0', 'gateway must name the backend-net interface back0'
    images = [container['image'] for container in pod['spec']['containers']]
    assert images == ['curlimages/curl:8.22.0'], 'gateway must run the image curlimages/curl:8.22.0'
    return ready_pod(NS, 'gateway')


def mac_of(text):
    value = (text or '').strip().lower()
    assert value, 'The MAC address is empty'
    return value


if wants('backend-net-defined'):
    ipvlan = backend_net()
    assert ipvlan.get('master') == 'eth0', 'ipvlan must use the master interface eth0'
    assert ipvlan.get('mode', 'l2') == 'l2', 'ipvlan must run in mode l2'
    ipam = ipvlan.get('ipam') or {}
    assert ipam.get('type') == 'host-local', 'backend-net must use host-local IPAM'
    ranges = [ipam] if 'subnet' in ipam else [item for group in ipam.get('ranges') or [] for item in group]
    assert any(ipaddress.ip_network(item.get('subnet', '0.0.0.0/32'), strict=False) == SUBNET for item in ranges), \
        'backend-net must hand out addresses from 192.168.90.0/24'
if wants('gateway-attached'):
    backend_net()
    pod = gateway()
    addresses = interface_addresses(NS, 'gateway', 'back0')
    assert any(address.ip in SUBNET for address in addresses), 'back0 must hold an address from 192.168.90.0/24'
    expect_pod_network(NS, 'gateway')
    entry = status_entry(pod, 'back0')
    assert any(ipaddress.ip_address(ip) in SUBNET for ip in entry.get('ips') or []), 'The network-status annotation must report the back0 address'
if wants('mac-recorded'):
    backend_net()
    pod = gateway()
    data = get('configmap', 'ipvlan-check', NS).get('data') or {}
    result = pod_command(NS, 'gateway', 'cat', '/sys/class/net/back0/address')
    assert result.returncode == 0, 'gateway has no interface back0'
    node = pod['spec'].get('nodeName')
    assert node in (NODE, WORKER), 'gateway must run on a node of this cluster'
    node_mac = mac_of(node_exec(node, 'cat', '/sys/class/net/eth0/address').stdout)
    assert mac_of(data.get('back0-mac')) == mac_of(result.stdout), 'back0-mac must be the MAC address of back0 in gateway'
    assert mac_of(data.get('node-mac')) == node_mac, 'node-mac must be the MAC address of eth0 on the node that runs gateway'
