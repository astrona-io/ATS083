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

NS = 'starfleet-083-050-01-02'


def static_net():
    config = attachment_config(NS, 'static-net')
    assert config.get('plugins'), 'static-net must be a configuration list with a plugins array'
    return config


def asked_for(name):
    """The pod's single request for static-net from its own namespace."""
    pod = get('pod', name, NS)
    wanted = [item for item in requested_networks(pod) if item.get('name') == 'static-net']
    assert len(wanted) == 1, f'The networks annotation of {name} must ask for static-net once'
    assert wanted[0].get('namespace') in (None, NS), f'{name} must use static-net from {NS}'
    return pod, wanted[0]


def interface_of(request):
    return request.get('interface') or 'net1'


def expect_address(name, request, address):
    assert request.get('ips') == [address], f'The annotation of {name} must ask for the address {address}'
    ready_pod(NS, name)
    found = interface_addresses(NS, name, interface_of(request))
    assert ipaddress.ip_interface(address) in found, f'{interface_of(request)} of {name} must hold {address}'
    expect_pod_network(NS, name)


if wants('static-net-defined'):
    config = static_net()
    types = [plugin.get('type') for plugin in config['plugins']]
    assert types == ['macvlan', 'tuning'], 'The plugins must be macvlan followed by tuning, not ' + str(types)
    macvlan, tuning = config['plugins']
    assert macvlan.get('master') == 'eth0', 'macvlan must use the master interface eth0'
    assert macvlan.get('mode', 'bridge') == 'bridge', 'macvlan must run in bridge mode'
    assert (macvlan.get('ipam') or {}).get('type') == 'static', 'macvlan must use the static IPAM plugin'
    assert (macvlan.get('capabilities') or {}).get('ips') is True, 'macvlan must enable the ips capability'
    assert (tuning.get('capabilities') or {}).get('mac') is True, 'tuning must enable the mac capability'
if wants('beacon-address'):
    static_net()
    pod, request = asked_for('beacon')
    expect_address('beacon', request, '192.168.100.20/24')
if wants('marker-mac'):
    static_net()
    pod, request = asked_for('marker')
    assert str(request.get('mac', '')).lower() == '02:00:00:00:01:21', 'The annotation of marker must ask for the MAC address 02:00:00:00:01:21'
    expect_address('marker', request, '192.168.100.21/24')
    result = pod_command(NS, 'marker', 'cat', f'/sys/class/net/{interface_of(request)}/address')
    assert result.returncode == 0 and result.stdout.strip().lower() == '02:00:00:00:01:21', f'{interface_of(request)} of marker must carry the MAC address 02:00:00:00:01:21'
