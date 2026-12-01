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


def single_ipv4(service):
    spec = service['spec']
    assert spec.get('ipFamilyPolicy') == 'PreferDualStack', service['metadata']['name'] + ' must use ipFamilyPolicy PreferDualStack'
    assert spec.get('ipFamilies') == ['IPv4'], service['metadata']['name'] + ' must list only IPv4 on this single-stack cluster'
    assert len(spec.get('clusterIPs') or []) == 1 and spec['clusterIPs'][0] == spec.get('clusterIP'), service['metadata']['name'] + ' must hold one cluster IP'


if wants('beacon-service'):
    service = get('service', 'beacon')
    single_ipv4(service)
    spec = service['spec']
    assert spec.get('type', 'ClusterIP') == 'ClusterIP', 'beacon must be a ClusterIP Service'
    assert spec.get('selector') == {'app': 'beacon'}, 'beacon must select app=beacon'
    ports = spec.get('ports') or []
    assert len(ports) == 1 and ports[0]['port'] == 80 and str(ports[0].get('targetPort')) == '9898', 'beacon must map port 80 to 9898'
    pods = json.loads(kubectl('-n', NAMESPACE, 'get', 'pods', '-l', 'app=beacon', '-o', 'json'))['items']
    addresses = {pod['status'].get('podIP') for pod in pods if running_ready(pod)}
    assert len(addresses) == 2 and ready_endpoints('beacon') == addresses, 'beacon must have both beacon pods as ready endpoints'

if wants('lantern-policy'):
    origin = configmap_data('lantern-origin-083-020-01-02', 'kube-system')
    service = get('service', 'lantern')
    assert service['metadata']['uid'] == origin['uid'], 'lantern must be changed in place, not deleted and created again'
    assert service['spec'].get('clusterIP') == origin['cluster-ip'], 'lantern must keep its cluster IP'
    single_ipv4(service)

if wants('family-report'):
    data = configmap_data('family-report')
    worker = node_named('worker')
    shuttle = get('pod', 'shuttle')
    expected = {
        'worker-pod-cidrs': ','.join(worker['spec'].get('podCIDRs') or []),
        'shuttle-pod-ips': ','.join(item['ip'] for item in shuttle['status'].get('podIPs') or []),
    }
    assert all(expected.values()), 'The live fields are empty'
    assert set(data) == set(expected), 'family-report must have exactly the keys worker-pod-cidrs and shuttle-pod-ips'
    for key, value in expected.items():
        assert data[key].strip() == value, 'family-report holds a wrong value for ' + key
