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

NS = 'starfleet-083-050-01-01'


def side_net():
    config = attachment_config(NS, 'side-net')
    bridge = main_plugin(config, 'bridge')
    return bridge


def tender():
    pod = get('pod', 'tender', NS)
    wanted = [item for item in requested_networks(pod) if item.get('name') == 'side-net']
    assert len(wanted) == 1, 'The networks annotation of tender must ask for side-net once'
    assert wanted[0].get('namespace') in (None, NS), 'tender must use side-net from ' + NS
    assert wanted[0].get('interface') == 'data0', 'tender must name the side-net interface data0'
    return pod


if wants('side-net-defined'):
    bridge = side_net()
    assert bridge.get('bridge') == 'side0', 'The bridge plugin must use the bridge side0'
    ipam = bridge.get('ipam') or {}
    assert ipam.get('type') == 'host-local', 'The IPAM plugin must be host-local'
    ranges = [ipam] if 'subnet' in ipam else [item for group in ipam.get('ranges') or [] for item in group]
    assert ranges, 'host-local needs a subnet'
    assert any(ipaddress.ip_network(item.get('subnet', '0.0.0.0/32'), strict=False) == ipaddress.ip_network('192.168.50.0/24')
               and item.get('rangeStart') == '192.168.50.10' and item.get('rangeEnd') == '192.168.50.50'
               for item in ranges), 'host-local must hand out 192.168.50.10 to 192.168.50.50 of 192.168.50.0/24'
if wants('tender-attached'):
    pod = tender()
    images = [container['image'] for container in pod['spec']['containers']]
    assert images == ['curlimages/curl:8.22.0'], 'tender must run the image curlimages/curl:8.22.0'
    ready_pod(NS, 'tender')
if wants('data0-address'):
    side_net()
    tender()
    pod = ready_pod(NS, 'tender')
    addresses = interface_addresses(NS, 'tender', 'data0')
    assert any(in_range(address.ip, '192.168.50.10', '192.168.50.50') for address in addresses), 'data0 must hold an address from 192.168.50.10 to 192.168.50.50'
    expect_pod_network(NS, 'tender')
    entry = status_entry(pod, 'data0')
    assert any(in_range(ipaddress.ip_address(ip), '192.168.50.10', '192.168.50.50') for ip in entry.get('ips') or []), 'The network-status annotation must report the data0 address'
