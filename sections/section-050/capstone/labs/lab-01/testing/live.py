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


def expect_guard(namespace):
    """The default network keeps working: shuttle reaches probe through its Service."""
    result = pod_command(namespace, 'shuttle', 'curl', '-s', '-o', '/dev/null', '-w', '%{http_code}', '--max-time', '5', 'http://probe:9898/healthz')
    assert result.returncode == 0 and result.stdout.strip() == '200', 'shuttle must still reach probe on port 9898 over the default network'


def expect_secondary(namespace, name, subnet):
    """A running pod with a non-default interface that holds an address from subnet."""
    pod = ready_pod(namespace, name)
    network = ipaddress.ip_network(subnet)
    value = (pod['metadata'].get('annotations') or {}).get(NETWORK_STATUS)
    assert value, f'Multus wrote no {NETWORK_STATUS} annotation on {name}'
    for entry in json.loads(value):
        if entry.get('default') or not entry.get('interface'):
            continue
        if any(ipaddress.ip_address(ip) in network for ip in entry.get('ips') or []):
            found = interface_addresses(namespace, name, entry['interface'])
            assert any(address.ip in network for address in found), f'{entry["interface"]} of {name} has no address from {subnet}'
            expect_pod_network(namespace, name)
            return entry['interface']
    raise AssertionError(f'{name} has no second interface with an address from {subnet}')


def expect_bridge(namespace, name, bridge_name, subnet):
    bridge = main_plugin(attachment_config(namespace, name), 'bridge')
    assert bridge.get('bridge') == bridge_name, f'{name} must use the bridge {bridge_name}'
    ipam = bridge.get('ipam') or {}
    assert ipam.get('type') == 'host-local', f'{name} must use host-local IPAM'
    assert ipaddress.ip_network(ipam.get('subnet', '0.0.0.0/32'), strict=False) == ipaddress.ip_network(subnet), f'{name} must hand out addresses from {subnet}'

STARFLEET = 'starfleet-083-050-cap'
OUTPOST = 'outpost-083-050-cap'


def request_for(namespace, pod_name, network):
    pod = get('pod', pod_name, namespace)
    wanted = [item for item in requested_networks(pod) if item.get('name') == network]
    assert len(wanted) == 1, f'The networks annotation of {pod_name} must ask for {network} once'
    assert wanted[0].get('namespace') in (None, namespace), f'{pod_name} must use {network} from {namespace}'
    return wanted[0]


if wants('relay-attached'):
    expect_guard(STARFLEET)
    request_for(STARFLEET, 'relay', 'uplink-net')
    expect_secondary(STARFLEET, 'relay', '192.168.80.0/24')
if wants('backend-net-defined'):
    expect_guard(STARFLEET)
    ipvlan = main_plugin(attachment_config(OUTPOST, 'backend-net'), 'ipvlan')
    assert ipvlan.get('master') == 'eth0', 'ipvlan must use the master interface eth0'
    assert ipvlan.get('mode', 'l2') == 'l2', 'ipvlan must run in mode l2'
    ipam = ipvlan.get('ipam') or {}
    assert ipam.get('type') == 'host-local', 'backend-net must use host-local IPAM'
    assert ipaddress.ip_network(ipam.get('subnet', '0.0.0.0/32'), strict=False) == ipaddress.ip_network('192.168.90.0/24'), 'backend-net must hand out addresses from 192.168.90.0/24'
if wants('gateway-attached'):
    expect_guard(STARFLEET)
    request = request_for(OUTPOST, 'gateway', 'backend-net')
    assert request.get('interface') == 'back0', 'gateway must name the backend-net interface back0'
    assert expect_secondary(OUTPOST, 'gateway', '192.168.90.0/24') == 'back0', 'The backend-net address must sit on back0'
