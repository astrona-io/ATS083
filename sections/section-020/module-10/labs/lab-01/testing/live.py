# Live checks for this lab. check.py runs this file in its own globals, so
# wants(), kubectl(), get(), command() and node_exec() are available here.
import ipaddress
import json


def nodes():
    return json.loads(kubectl('get', 'nodes', '-o', 'json'))['items']


def node_named(role):
    """The Node object of the control plane ('control-plane') or the worker ('worker')."""
    for node in nodes():
        is_control = 'node-role.kubernetes.io/control-plane' in node['metadata'].get('labels', {})
        if is_control == (role == 'control-plane'):
            return node
    raise AssertionError('Missing the ' + role + ' node')


def in_range(address, cidr):
    return bool(address) and ipaddress.ip_address(address) in ipaddress.ip_network(cidr)


def running_ready(pod):
    status = pod.get('status', {})
    return status.get('phase') == 'Running' and any(c['type'] == 'Ready' and c['status'] == 'True' for c in status.get('conditions', []))


def ready_endpoints(service, namespace=NAMESPACE):
    """Addresses of the ready endpoints that the EndpointSlices of a Service list."""
    slices = json.loads(kubectl('-n', namespace, 'get', 'endpointslices', '-l', 'kubernetes.io/service-name=' + service, '-o', 'json'))['items']
    found = set()
    for item in slices:
        for endpoint in item.get('endpoints') or []:
            if (endpoint.get('conditions') or {}).get('ready'):
                found.update(endpoint.get('addresses') or [])
    return found


def configmap_data(name, namespace=NAMESPACE):
    return get('configmap', name, namespace).get('data') or {}


def check_relay(pod_name, role):
    pod = get('pod', pod_name)
    node = node_named(role)
    assert pod['spec']['containers'][0]['image'] == 'ghcr.io/stefanprodan/podinfo:6.15.0', pod_name + ' must use the podinfo 6.15.0 image'
    assert running_ready(pod), pod_name + ' must be running and ready'
    assert pod['spec'].get('nodeName') == node['metadata']['name'], pod_name + ' must run on the ' + role + ' node'
    assert not pod['spec'].get('hostNetwork'), pod_name + ' must use the pod network'
    assert in_range(pod['status'].get('podIP'), node['spec']['podCIDR']), pod_name + ' must hold an address from the range of its node'


if wants('worker-pod'):
    check_relay('relay-worker', 'worker')

if wants('control-plane-pod'):
    check_relay('relay-cp', 'control-plane')

if wants('node-ranges'):
    data = configmap_data('node-ranges')
    expected = {node['metadata']['name']: node['spec']['podCIDR'] for node in nodes()}
    assert set(data) == set(expected), 'node-ranges must have one key per node name and no other key'
    for key, value in expected.items():
        assert data[key].strip() == value, 'node-ranges holds a wrong range for ' + key
