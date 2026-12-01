expected_types = ['flannel', 'portmap', 'bandwidth']
node_file = '/etc/cni/net.d/10-flannel.conflist'


def check_chain(configuration, where):
    plugins = configuration.get('plugins', [])
    assert [plugin.get('type') for plugin in plugins] == expected_types, where + ' must call flannel, portmap and then bandwidth'
    assert plugins[2].get('capabilities') == {'bandwidth': True}, where + ': bandwidth must have the capability bandwidth set to true'
    assert configuration.get('name') == 'cbr0', where + ' must keep the network name cbr0'


def tender():
    pod = get('pod', 'tender')
    annotations = pod['metadata'].get('annotations', {})
    assert annotations.get('kubernetes.io/ingress-bandwidth') == '10M', 'tender must have kubernetes.io/ingress-bandwidth: 10M'
    assert annotations.get('kubernetes.io/egress-bandwidth') == '10M', 'tender must have kubernetes.io/egress-bandwidth: 10M'
    status = pod.get('status', {})
    ready = any(condition['type'] == 'Ready' and condition['status'] == 'True' for condition in status.get('conditions', []))
    assert status.get('phase') == 'Running' and ready, 'tender must be running and ready'
    return pod


if wants('configmap-chain'):
    data = get('configmap', 'kube-flannel-cfg', 'kube-flannel').get('data', {})
    check_chain(json.loads(data['cni-conf.json']), 'cni-conf.json in kube-flannel-cfg')
if wants('node-conflist'):
    for node in (NODE, WORKER):
        result = node_exec(node, 'cat', node_file, success=False)
        assert result.returncode == 0, 'Missing ' + node_file + ' on ' + node
        check_chain(json.loads(result.stdout), node_file + ' on ' + node)
if wants('limited-pod'):
    tender()
if wants('traffic-shaped'):
    node = {NODE: NODE, WORKER: WORKER}.get(tender()['spec'].get('nodeName'))
    assert node, 'tender must run on one of the lab nodes'
    qdiscs = node_exec(node, 'tc', 'qdisc', 'show', success=False)
    assert qdiscs.returncode == 0 and ' tbf ' in qdiscs.stdout, 'The node of tender has no tbf queue: create tender after the new chain is on its node'
