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


STATIC = '10.96.0.20'


def holder(address):
    result = command(['kubectl', 'get', 'ipaddress', address, '-o', 'json'], success=False)
    if result.returncode != 0:
        return None
    return json.loads(result.stdout)['spec'].get('parentRef') or {}


if wants('address-freed'):
    result = command(['kubectl', '-n', NAMESPACE, 'get', 'service', 'old-lantern'], success=False)
    assert result.returncode != 0, 'Service old-lantern must be deleted'
    parent = holder(STATIC)
    assert not parent or parent.get('name') != 'old-lantern', STATIC + ' is still held by old-lantern'

if wants('lantern-static-ip'):
    service = get('service', 'lantern')
    spec = service['spec']
    assert spec.get('clusterIP') == STATIC, 'lantern must have cluster IP ' + STATIC
    assert spec.get('selector') == {'app': 'lantern'}, 'lantern must select app=lantern'
    ports = spec.get('ports') or []
    assert len(ports) == 1 and ports[0]['port'] == 80 and str(ports[0].get('targetPort')) == '9898', 'lantern must map port 80 to 9898'
    pods = json.loads(kubectl('-n', NAMESPACE, 'get', 'pods', '-l', 'app=lantern', '-o', 'json'))['items']
    addresses = {pod['status'].get('podIP') for pod in pods if running_ready(pod)}
    assert len(addresses) == 2 and ready_endpoints('lantern') == addresses, 'lantern must send traffic to both lantern pods'
    parent = holder(STATIC)
    assert parent and (parent.get('resource'), parent.get('namespace'), parent.get('name')) == ('services', NAMESPACE, 'lantern'), 'IPAddress ' + STATIC + ' must name Service lantern as its parent'

if wants('service-network-report'):
    data = configmap_data('service-network')
    cidr = get('servicecidr', 'kubernetes', None)['spec']['cidrs'][0]
    network = ipaddress.ip_network(cidr)
    end = str(network.network_address + min(max(16, network.num_addresses // 16), 256))
    assert set(data) == {'service-cidr', 'static-band-end'}, 'service-network must have exactly the keys service-cidr and static-band-end'
    assert data['service-cidr'].strip() == cidr, 'service-cidr must be the range of the ServiceCIDR kubernetes'
    assert data['static-band-end'].strip() == end, 'static-band-end is not the last address of the static band'
