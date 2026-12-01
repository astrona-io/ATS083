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


def crew_on_worker():
    deployment = get('deployment', 'crew')
    assert deployment['spec'].get('replicas') == 3, 'crew must keep 3 replicas'
    terms = deployment['spec']['template']['spec'].get('affinity', {}).get('nodeAffinity', {}).get('requiredDuringSchedulingIgnoredDuringExecution', {}).get('nodeSelectorTerms', [])
    assert terms and terms[0]['matchExpressions'][0]['key'] == 'node-role.kubernetes.io/control-plane', 'crew must keep its worker node affinity'
    worker = node_named('worker')
    pods = [pod for pod in json.loads(kubectl('-n', NAMESPACE, 'get', 'pods', '-l', 'app=crew', '-o', 'json'))['items'] if not pod['metadata'].get('deletionTimestamp')]
    ready = [pod for pod in pods if running_ready(pod)]
    assert len(ready) == 3, 'All 3 crew pods must be running and ready'
    for pod in ready:
        assert pod['spec'].get('nodeName') == worker['metadata']['name'], 'crew pods must run on the worker node'
        assert in_range(pod['status'].get('podIP'), worker['spec']['podCIDR']), 'crew pods must hold addresses from the worker range'


if wants('crew-running'):
    crew_on_worker()

if wants('stale-files-removed'):
    owners = allocation_files()
    known = sandboxes()
    stale = sorted(address for address, owner in owners.items() if owner not in known)
    assert not stale, 'Stale allocation files remain on the worker: ' + str(len(stale))

if wants('live-files-kept'):
    crew_on_worker()
    owners = allocation_files()
    for pod in worker_network_pods():
        assert pod['status']['podIP'] in owners, 'The allocation file of a running pod was removed: ' + pod['metadata']['name']
