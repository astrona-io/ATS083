import ipaddress

pod_network = ipaddress.ip_network('10.244.0.0/16')


def flannel():
    return get('daemonset', 'kube-flannel-ds', 'kube-flannel')


def running_pod(name, node):
    pod = get('pod', name)
    assert pod['spec'].get('nodeName') == node, f'{name} must run on node {node}'
    status = pod.get('status', {})
    ready = any(condition['type'] == 'Ready' and condition['status'] == 'True' for condition in status.get('conditions', []))
    assert status.get('phase') == 'Running' and ready, f'{name} must be running and ready'
    assert ipaddress.ip_address(status['podIP']) in pod_network, f'{name} must get an address from 10.244.0.0/16'
    return pod


if wants('flannel-running'):
    flannel()
    network = json.loads(get('configmap', 'kube-flannel-cfg', 'kube-flannel')['data']['net-conf.json'])
    assert network.get('Network') == '10.244.0.0/16', 'flannel must use the pod network 10.244.0.0/16'
if wants('nodes-ready'):
    flannel()
    nodes = json.loads(kubectl('get', 'nodes', '-o', 'json'))['items']
    assert len(nodes) >= 2, 'The cluster must keep both nodes'
    for node in nodes:
        ready = any(condition['type'] == 'Ready' and condition['status'] == 'True' for condition in node['status'].get('conditions', []))
        assert ready, 'Node is not Ready: ' + node['metadata']['name']
if wants('cross-node-traffic'):
    probe = running_pod('probe', NODE)
    assert probe['spec']['containers'][0]['image'] == 'ghcr.io/stefanprodan/podinfo:6.15.0', 'probe must run ghcr.io/stefanprodan/podinfo:6.15.0'
    running_pod('shuttle', WORKER)
    probe_ip = probe['status']['podIP']
    request = command(['kubectl', '-n', NAMESPACE, 'exec', 'shuttle', '--', 'curl', '-s', '-o', '/dev/null', '-w', '%{http_code}', '--max-time', '5', f'http://{probe_ip}:9898/healthz'], success=False)
    assert request.returncode == 0 and request.stdout.strip() == '200', 'shuttle must get HTTP 200 from the probe pod address on port 9898'
