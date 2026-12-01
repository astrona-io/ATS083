# Live checks for this lab. check.py runs this file in its own globals, so
# wants(), kubectl(), get() and command() are available here.
NS, OUTPOST = 'starfleet-083-040-01-01', 'outpost-083-040-01-01'
IMAGE = 'curlimages/curl:8.22.0'
FULL_NAME = 'probe.' + NS + '.svc.cluster.local'


def http_code(namespace, pod, url):
    """Ask a client pod for a URL; curl prints 000 when the name or connection fails."""
    result = command(['kubectl', '-n', namespace, 'exec', pod, '--', 'curl', '-s', '-m', '5', '-o', '/dev/null', '-w', '%{http_code}', url], success=False)
    return result.stdout.strip() or 'no answer'


def client_pod(namespace, name):
    """The student's client pod: same name and image, running and ready."""
    pod = get('pod', name, namespace)
    images = [container['image'] for container in pod['spec']['containers']]
    assert images == [IMAGE], f'Pod {name} must run only the image {IMAGE}'
    status = pod.get('status', {})
    assert status.get('phase') == 'Running' and any(condition['type'] == 'Ready' and condition['status'] == 'True' for condition in status.get('conditions', [])), f'Pod {name} in {namespace} must be running and ready'
    return pod


def kube_dns_ip():
    return get('service', 'kube-dns', 'kube-system')['spec']['clusterIP']


def expect_200(namespace, pod, url):
    code = http_code(namespace, pod, url)
    assert code == '200', f'{namespace}/{pod} must get status 200 from {url} but got {code}'


if wants('shuttle-cluster-dns'):
    spec = client_pod(NS, 'shuttle')['spec']
    assert spec.get('dnsPolicy') == 'ClusterFirst', 'Pod shuttle must use dnsPolicy ClusterFirst, not ' + str(spec.get('dnsPolicy'))
    assert not spec.get('hostNetwork'), 'Pod shuttle must stay in its own network namespace'
    expect_200(NS, 'shuttle', 'http://probe:9898/')

if wants('beacon-host-network-dns'):
    spec = client_pod(NS, 'beacon')['spec']
    assert spec.get('hostNetwork') is True, 'Pod beacon must keep hostNetwork: true'
    assert spec.get('dnsPolicy') == 'ClusterFirstWithHostNet', 'Pod beacon must use dnsPolicy ClusterFirstWithHostNet, not ' + str(spec.get('dnsPolicy'))
    expect_200(NS, 'beacon', f'http://{FULL_NAME}:9898/')

if wants('lookout-dns-config'):
    spec = client_pod(OUTPOST, 'lookout')['spec']
    assert spec.get('dnsPolicy') == 'None', 'Pod lookout must use dnsPolicy None'
    config = spec.get('dnsConfig') or {}
    assert config.get('nameservers') == [kube_dns_ip()], 'The only nameserver of lookout must be the ClusterIP of the Service kube-dns'
    searches = config.get('searches') or []
    assert searches[:1] == [NS + '.svc.cluster.local'], 'The first search domain of lookout must be ' + NS + '.svc.cluster.local'
    ndots = [str(option.get('value')) for option in config.get('options') or [] if option.get('name') == 'ndots']
    assert ndots == ['2'], 'Pod lookout must set the option ndots to 2'
    expect_200(OUTPOST, 'lookout', 'http://probe:9898/')
