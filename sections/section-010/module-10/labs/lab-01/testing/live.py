import ipaddress

configuration_directory = '/etc/cni/net.d'
backup_file = '/root/cni-backup/05-old-net.conflist'
stale_content = json.loads((DIRECTORY.parent / 'bootstrap' / '05-old-net.conflist').read_text())


def worker_configuration_files():
    listing = node_exec(WORKER, 'ls', '-1', configuration_directory).stdout.split()
    return sorted(name for name in listing if name.endswith(('.conf', '.conflist', '.json')))


def node_file(path):
    result = node_exec(WORKER, 'cat', path, success=False)
    assert result.returncode == 0, 'Missing file on the worker node: ' + path
    return json.loads(result.stdout)


def shuttle():
    pod = get('pod', 'shuttle')
    assert pod['spec'].get('nodeName') == WORKER, 'shuttle must run on the worker node'
    return pod


if wants('worker-config'):
    files = worker_configuration_files()
    assert files and files[0] == '10-flannel.conflist', 'The first CNI configuration file on the worker node must be 10-flannel.conflist'
    flannel = node_file(configuration_directory + '/10-flannel.conflist')
    types = [plugin.get('type') for plugin in flannel.get('plugins', [])]
    assert types[:2] == ['flannel', 'portmap'], '10-flannel.conflist must still call flannel and then portmap'
if wants('stale-config-kept'):
    assert node_file(backup_file) == stale_content, backup_file + ' must hold the stale configuration unchanged'
    assert '05-old-net.conflist' not in worker_configuration_files(), '05-old-net.conflist must not stay in ' + configuration_directory
if wants('shuttle-running'):
    pod = shuttle()
    status = pod.get('status', {})
    ready = any(condition['type'] == 'Ready' and condition['status'] == 'True' for condition in status.get('conditions', []))
    assert status.get('phase') == 'Running' and ready, 'shuttle must be running and ready'
    pod_range = ipaddress.ip_network(get('node', WORKER, namespace=None)['spec']['podCIDR'])
    assert ipaddress.ip_address(status['podIP']) in pod_range, 'shuttle must get an address from the pod range of the worker node'
if wants('probe-reached'):
    shuttle()
    service_ip = get('service', 'probe')['spec']['clusterIP']
    request = command(['kubectl', '-n', NAMESPACE, 'exec', 'shuttle', '--', 'curl', '-s', '-o', '/dev/null', '-w', '%{http_code}', '--max-time', '5', f'http://{service_ip}:9898/readyz'], success=False)
    assert request.returncode == 0 and request.stdout.strip() == '200', 'shuttle must get HTTP 200 from the probe Service on port 9898'
