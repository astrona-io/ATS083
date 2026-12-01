# Live checks for this lab. check.py runs this file in its own globals, so
# wants(), kubectl(), get() and command() are available here.
import json

NS, OUTPOST = 'starfleet-083-040-cap', 'outpost-083-040-cap'
FULL_NAME = 'probe.' + NS + '.svc.cluster.local'
IMAGE = 'curlimages/curl:8.22.0'


def ready(pod):
    status = pod.get('status', {})
    return status.get('phase') == 'Running' and any(condition['type'] == 'Ready' and condition['status'] == 'True' for condition in status.get('conditions', []))


def http_code(namespace, pod, url):
    """Ask a client pod for a URL; curl prints 000 when the name or connection fails."""
    result = command(['kubectl', '-n', namespace, 'exec', pod, '--', 'curl', '-s', '-m', '5', '-o', '/dev/null', '-w', '%{http_code}', url], success=False)
    return result.stdout.strip() or 'no answer'


def expect_200(namespace, pod, url):
    code = http_code(namespace, pod, url)
    assert code == '200', f'{namespace}/{pod} must get status 200 from {url} but got {code}'


def client_pod(namespace, name):
    """A client pod: same name and image, running and ready."""
    pod = get('pod', name, namespace)
    images = [container['image'] for container in pod['spec']['containers']]
    assert images == [IMAGE], f'Pod {name} must run only the image {IMAGE}'
    assert ready(pod), f'Pod {name} in {namespace} must be running and ready'
    return pod


def probe_pods():
    pods = json.loads(kubectl('-n', NS, 'get', 'pods', '-l', 'app=probe', '-o', 'json'))['items']
    pods = [pod for pod in pods if ready(pod) and not pod['metadata'].get('deletionTimestamp')]
    assert len(pods) == 2, 'Two ready probe pods are needed'
    return pods


def probe_endpoints():
    """The Service selects exactly the probe pods and its EndpointSlices list both as ready."""
    selector = get('service', 'probe', NS)['spec'].get('selector') or {}
    assert selector, 'Service probe must have a selector'
    pods = probe_pods()
    for pod in pods:
        labels = pod['metadata'].get('labels', {})
        assert all(labels.get(key) == value for key, value in selector.items()), 'The selector of Service probe must match the labels of the probe pods'
    for name in ('shuttle', 'beacon'):
        other = command(['kubectl', '-n', NS, 'get', 'pod', name, '-o', 'json'], success=False)
        if other.returncode == 0:
            labels = json.loads(other.stdout)['metadata'].get('labels', {})
            assert not all(labels.get(key) == value for key, value in selector.items()), f'The selector of Service probe must not match pod {name}'
    slices = json.loads(kubectl('-n', NS, 'get', 'endpointslices', '-l', 'kubernetes.io/service-name=probe', '-o', 'json'))['items']
    listed = {address for item in slices for endpoint in item.get('endpoints') or [] if (endpoint.get('conditions') or {}).get('ready') for address in endpoint.get('addresses', [])}
    wanted = {pod['status']['podIP'] for pod in pods}
    assert listed == wanted, 'The EndpointSlices of Service probe must list both probe pod addresses as ready, and nothing else'
    return pods


def target_port_ok():
    ports = get('service', 'probe', NS)['spec'].get('ports', [])
    assert len(ports) == 1 and ports[0].get('port') == 9898, 'Service probe must keep one port, 9898'
    assert ports[0].get('targetPort') in (9898, 'http'), 'Service probe must forward to the container port 9898 or its name http'


if wants('probe-endpoints'):
    target_port_ok()
    probe_endpoints()

if wants('shuttle-dns'):
    spec = client_pod(NS, 'shuttle')['spec']
    assert spec.get('dnsPolicy') == 'ClusterFirst', 'Pod shuttle must use dnsPolicy ClusterFirst, not ' + str(spec.get('dnsPolicy'))
    assert not spec.get('dnsConfig'), 'Pod shuttle must not keep a custom dnsConfig'
    assert not spec.get('hostNetwork'), 'Pod shuttle must stay in its own network namespace'
    expect_200(NS, 'shuttle', 'http://probe:9898/')

if wants('beacon-dns'):
    spec = client_pod(NS, 'beacon')['spec']
    assert spec.get('hostNetwork') is True, 'Pod beacon must keep hostNetwork: true'
    assert spec.get('dnsPolicy') == 'ClusterFirstWithHostNet', 'Pod beacon must use dnsPolicy ClusterFirstWithHostNet, not ' + str(spec.get('dnsPolicy'))
    expect_200(NS, 'beacon', 'http://' + FULL_NAME + ':9898/')

if wants('drifter-reaches-probe'):
    client_pod(OUTPOST, 'drifter')
    expect_200(OUTPOST, 'drifter', 'http://' + FULL_NAME + ':9898/')
