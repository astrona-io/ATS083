import ipaddress

configuration_directory = '/etc/cni/net.d'
expected_types = ['flannel', 'portmap', 'bandwidth']


def flannel():
    daemonset = get('daemonset', 'kube-flannel-ds', 'kube-flannel')
    images = [container['image'] for container in daemonset['spec']['template']['spec']['containers']]
    assert images == ['ghcr.io/flannel-io/flannel:v0.28.11'], 'kube-flannel-ds must run ghcr.io/flannel-io/flannel:v0.28.11'
    status = daemonset.get('status', {})
    desired = status.get('desiredNumberScheduled', 0)
    assert desired >= 2 and status.get('numberReady', 0) == desired, 'kube-flannel-ds must be ready on both nodes'
    return daemonset


def node_json(node, path):
    result = node_exec(node, 'cat', path, success=False)
    assert result.returncode == 0, 'Missing ' + path + ' on ' + node
    return json.loads(result.stdout)


def check_chain(configuration, where):
    plugins = configuration.get('plugins', [])
    assert [plugin.get('type') for plugin in plugins] == expected_types, where + ' must call flannel, portmap and then bandwidth'
    assert plugins[2].get('capabilities') == {'bandwidth': True}, where + ': bandwidth must have the capability bandwidth set to true'
    assert configuration.get('name') == 'cbr0', where + ' must keep the network name cbr0'


if wants('nodes-ready'):
    flannel()
    nodes = json.loads(kubectl('get', 'nodes', '-o', 'json'))['items']
    assert len(nodes) >= 2, 'The cluster must keep both nodes'
    for node in nodes:
        ready = any(condition['type'] == 'Ready' and condition['status'] == 'True' for condition in node['status'].get('conditions', []))
        assert ready, 'Node is not Ready: ' + node['metadata']['name']
if wants('worker-config'):
    flannel()
    listing = node_exec(WORKER, 'ls', '-1', configuration_directory).stdout.split()
    files = sorted(name for name in listing if name.endswith(('.conf', '.conflist', '.json')))
    assert files == ['10-flannel.conflist'], 'The only CNI configuration file on the worker node must be 10-flannel.conflist'
if wants('bandwidth-chain'):
    flannel()
    data = get('configmap', 'kube-flannel-cfg', 'kube-flannel').get('data', {})
    check_chain(json.loads(data['cni-conf.json']), 'cni-conf.json in kube-flannel-cfg')
    for node in (NODE, WORKER):
        check_chain(node_json(node, configuration_directory + '/10-flannel.conflist'), '10-flannel.conflist on ' + node)
if wants('probe-ready'):
    pod = get('pod', 'probe')
    assert pod['spec'].get('nodeName') == WORKER, 'probe must run on the worker node'
    assert pod['spec']['containers'][0]['image'] == 'ghcr.io/stefanprodan/podinfo:6.15.0', 'probe must run ghcr.io/stefanprodan/podinfo:6.15.0'
    assert pod['metadata'].get('annotations', {}).get('kubernetes.io/ingress-bandwidth') == '10M', 'probe must have kubernetes.io/ingress-bandwidth: 10M'
    status = pod.get('status', {})
    ready = any(condition['type'] == 'Ready' and condition['status'] == 'True' for condition in status.get('conditions', []))
    assert status.get('phase') == 'Running' and ready, 'probe must be running and ready'
    pod_range = ipaddress.ip_network(get('node', WORKER, namespace=None)['spec']['podCIDR'])
    assert ipaddress.ip_address(status['podIP']) in pod_range, 'probe must get an address from the pod range of the worker node'
    qdiscs = node_exec(WORKER, 'tc', 'qdisc', 'show', success=False)
    assert qdiscs.returncode == 0 and ' tbf ' in qdiscs.stdout, 'The worker node has no tbf queue for probe'
