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


CNI_DIRECTORY = '/var/lib/cni/networks/cbr0'


def allocation_files():
    """Map each address file on the worker to the container ID in its first line."""
    listing = node_exec(WORKER, 'sh', '-c',
                        'for file in ' + CNI_DIRECTORY + '/*; do printf "%s %s\n" "${file##*/}" "$(head -n 1 "$file" | tr -d "\r")"; done').stdout
    owners = {}
    for line in listing.splitlines():
        parts = line.split()
        if not parts:
            continue
        try:
            ipaddress.ip_address(parts[0])
        except ValueError:
            continue
        owners[parts[0]] = parts[1] if len(parts) > 1 else ''
    return owners


def sandboxes():
    return set(node_exec(WORKER, 'crictl', 'pods', '-q', '--no-trunc').stdout.split())


def worker_network_pods():
    """Running pods on the worker that hold an address from the pod network."""
    worker = node_named('worker')['metadata']['name']
    pods = json.loads(kubectl('get', 'pods', '-A', '--field-selector', 'spec.nodeName=' + worker, '-o', 'json'))['items']
    return [pod for pod in pods if not pod['spec'].get('hostNetwork') and pod.get('status', {}).get('phase') == 'Running' and pod['status'].get('podIP')]


STATIC = '10.96.0.30'


def latecomer():
    pod = get('pod', 'latecomer')
    assert pod['metadata'].get('labels', {}).get('app') == 'latecomer', 'latecomer must have label app=latecomer'
    images = [container.get('image') for container in pod['spec']['containers']]
    assert images == ['ghcr.io/stefanprodan/podinfo:6.15.0'], 'latecomer must run only the image ghcr.io/stefanprodan/podinfo:6.15.0'
    assert running_ready(pod), 'latecomer must be running and ready'
    worker = node_named('worker')
    assert pod['spec'].get('nodeName') == worker['metadata']['name'], 'latecomer must run on the worker node'
    assert in_range(pod['status'].get('podIP'), worker['spec']['podCIDR']), 'latecomer must hold an address from the worker range'
    return pod


if wants('latecomer-placed'):
    latecomer()

if wants('relay-service'):
    pod = latecomer()
    spec = get('service', 'relay')['spec']
    assert spec.get('ipFamilyPolicy') == 'PreferDualStack', 'relay must use ipFamilyPolicy PreferDualStack'
    assert spec.get('clusterIP') == STATIC, 'relay must have cluster IP ' + STATIC
    ports = spec.get('ports') or []
    assert len(ports) == 1 and ports[0]['port'] == 80 and str(ports[0].get('targetPort')) == '9898', 'relay must map port 80 to 9898'
    assert ready_endpoints('relay') == {pod['status']['podIP']}, 'relay must send traffic to latecomer only'

if wants('stale-reservation-removed'):
    pod = latecomer()
    owners = allocation_files()
    known = sandboxes()
    stale = sorted(address for address, owner in owners.items() if owner not in known)
    assert not stale, 'Stale allocation files remain on the worker: ' + ', '.join(stale)
    assert pod['status']['podIP'] in owners, 'The allocation file of latecomer must stay'
    for running in worker_network_pods():
        assert running['status']['podIP'] in owners, 'The allocation file of a running pod was removed: ' + running['metadata']['name']

if wants('ipam-report'):
    data = configmap_data('ipam-report')
    expected = {
        'control-plane-cidr': node_named('control-plane')['spec']['podCIDR'],
        'worker-cidr': node_named('worker')['spec']['podCIDR'],
        'service-cidr': get('servicecidr', 'kubernetes', None)['spec']['cidrs'][0],
    }
    assert set(data) == set(expected), 'ipam-report must have exactly the keys ' + ', '.join(sorted(expected))
    for key, value in expected.items():
        assert data[key].strip() == value, key + ' does not match the cluster'
