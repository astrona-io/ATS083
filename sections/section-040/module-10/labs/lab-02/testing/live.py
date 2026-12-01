# Live checks for this lab. check.py runs this file in its own globals, so
# wants(), kubectl(), get() and command() are available here.
import json

NS = 'starfleet-083-040-01-02'
SERVER_IMAGE = 'ghcr.io/stefanprodan/podinfo:6.15.0'
CREW = ('nav', 'helm')


def ready(pod):
    status = pod.get('status', {})
    return status.get('phase') == 'Running' and any(condition['type'] == 'Ready' and condition['status'] == 'True' for condition in status.get('conditions', []))


def crew_pod(name):
    """A crew pod: same image and label, running and ready."""
    pod = get('pod', name, NS)
    images = [container['image'] for container in pod['spec']['containers']]
    assert images == [SERVER_IMAGE], f'Pod {name} must run only the image {SERVER_IMAGE}'
    assert pod['metadata'].get('labels', {}).get('app') == 'crew', f'Pod {name} must keep the label app=crew'
    assert ready(pod), f'Pod {name} must be running and ready'
    return pod


def crew_service():
    service = get('service', 'crew', NS)
    spec = service['spec']
    assert spec.get('clusterIP') == 'None', 'Service crew must be headless (clusterIP: None)'
    assert spec.get('selector') == {'app': 'crew'}, 'Service crew must select only app=crew'
    ports = [(port.get('name'), port.get('protocol', 'TCP'), port.get('port')) for port in spec.get('ports', [])]
    assert ('http', 'TCP', 9898) in ports, 'Service crew must have a TCP port named http on 9898'
    return service


def slice_hostnames():
    raw = kubectl('-n', NS, 'get', 'endpointslices', '-l', 'kubernetes.io/service-name=crew', '-o', 'json')
    return {endpoint.get('hostname') for item in json.loads(raw)['items'] for endpoint in item.get('endpoints') or []}


def answer_hostname(url):
    result = command(['kubectl', '-n', NS, 'exec', 'shuttle', '--', 'curl', '-s', '-m', '5', url], success=False)
    assert result.returncode == 0, 'Pod shuttle got no answer from ' + url
    try:
        return json.loads(result.stdout).get('hostname')
    except ValueError:
        raise AssertionError('Pod shuttle got an unexpected answer from ' + url)


if wants('crew-service'):
    crew_service()

if wants('pod-hostnames'):
    crew_service()
    for name in CREW:
        spec = crew_pod(name)['spec']
        assert spec.get('hostname') == name, f'Pod {name} must set hostname {name}'
        assert spec.get('subdomain') == 'crew', f'Pod {name} must set subdomain crew'
    missing = set(CREW) - slice_hostnames()
    assert not missing, 'The EndpointSlice of crew has no hostname for: ' + ', '.join(sorted(missing))

if wants('pod-names-resolve'):
    crew_service()
    shuttle = get('pod', 'shuttle', NS)
    assert ready(shuttle), 'Pod shuttle must be running and ready'
    for name in CREW:
        crew_pod(name)
        url = f'http://{name}.crew.{NS}.svc.cluster.local:9898/'
        hostname = answer_hostname(url)
        assert hostname == name, f'{url} must be answered by pod {name}, not {hostname}'
