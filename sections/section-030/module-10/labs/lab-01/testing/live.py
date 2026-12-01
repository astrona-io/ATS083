# Live checks for this lab. check.py runs this file in its own globals, so
# wants(), command(), kubectl(), get(), node_exec(), NAMESPACE and WORKER are
# available here. Every check runs on the worker node, where shuttle runs.
import json
import re


def shuttle():
    """The original shuttle pod, still running on the worker node."""
    pod = get('pod', 'shuttle')
    annotations = get('namespace', NAMESPACE, None)['metadata'].get('annotations', {})
    assert pod['metadata']['uid'] == annotations.get('astrona.io/shuttle-uid'), 'Pod shuttle was replaced; repair the running pod instead'
    assert pod['spec'].get('nodeName') == WORKER, 'Pod shuttle must run on ' + WORKER
    return pod


def shuttle_pid():
    """The process ID of the shuttle container, read with crictl on the node."""
    pod_ids = node_exec(WORKER, 'crictl', 'pods', '--name', '^shuttle$', '--namespace', '^' + NAMESPACE + '$', '--state', 'ready', '-q').stdout.split()
    assert len(pod_ids) == 1, 'crictl must find exactly one ready shuttle pod sandbox'
    container_ids = node_exec(WORKER, 'crictl', 'ps', '--pod', pod_ids[0], '--name', '^client$', '-q').stdout.split()
    assert len(container_ids) == 1, 'crictl must find exactly one running client container in shuttle'
    return str(json.loads(node_exec(WORKER, 'crictl', 'inspect', container_ids[0]).stdout)['info']['pid'])


def in_shuttle(*args):
    """Run a command in the network namespace of shuttle."""
    return node_exec(WORKER, 'nsenter', '-t', shuttle_pid(), '-n', *args).stdout


def bridge_address():
    """The IPv4 address of cni0 on the worker node: the pod gateway."""
    output = node_exec(WORKER, 'ip', '-4', '-o', 'addr', 'show', 'dev', 'cni0').stdout
    found = re.search(r'inet (\d+\.\d+\.\d+\.\d+)/', output)
    assert found, 'cni0 on the worker node has no IPv4 address'
    return found.group(1)


def flannel_mtu():
    output = node_exec(WORKER, 'cat', '/run/flannel/subnet.env').stdout
    found = re.search(r'^FLANNEL_MTU=(\d+)$', output, re.MULTILINE)
    assert found, 'FLANNEL_MTU is missing from /run/flannel/subnet.env'
    return int(found.group(1))


def eth0():
    """The one-line ip link entry of eth0 in shuttle, for example 3: eth0@if7: ... mtu 1450 ..."""
    return in_shuttle('ip', '-o', 'link', 'show', 'dev', 'eth0')


if wants('default-route'):
    shuttle()
    routes = [line.split() for line in in_shuttle('ip', '-4', 'route', 'show', 'default').splitlines() if line.strip()]
    assert len(routes) == 1, f'shuttle must have exactly one IPv4 default route, found {len(routes)}'
    route = routes[0]
    assert 'via' in route and route[route.index('via') + 1] == bridge_address(), 'The default route of shuttle must go via the cni0 address of its node'
    assert 'dev' in route and route[route.index('dev') + 1] == 'eth0', 'The default route of shuttle must use eth0'

if wants('pod-mtu'):
    shuttle()
    found = re.search(r' mtu (\d+) ', eth0())
    assert found, 'eth0 of shuttle shows no MTU'
    assert int(found.group(1)) == flannel_mtu(), f'eth0 of shuttle has MTU {found.group(1)}; it must match FLANNEL_MTU {flannel_mtu()}'

if wants('reaches-probe'):
    shuttle()
    service_ip = get('service', 'probe')['spec']['clusterIP']
    result = command(['kubectl', '-n', NAMESPACE, 'exec', 'shuttle', '--', 'curl', '-s', '-o', '/dev/null', '-w', '%{http_code}', '--max-time', '5', f'http://{service_ip}:9898/healthz'], success=False)
    assert result.stdout.strip() == '200', 'shuttle must get HTTP 200 from the probe Service, got: ' + (result.stdout.strip() or 'no response')

if wants('host-interface'):
    recorded = get('configmap', 'shuttle-path')['data'].get('host-interface', '').strip()
    assert recorded, 'ConfigMap shuttle-path has no host-interface key'
    shuttle()
    peer = re.search(r'^\d+: eth0@if(\d+):', eth0())
    assert peer, 'eth0 of shuttle shows no peer interface index'
    host = [line for line in node_exec(WORKER, 'ip', '-o', 'link').stdout.splitlines() if line.startswith(peer.group(1) + ': ')]
    assert host, 'No interface with index ' + peer.group(1) + ' on the worker node'
    name = host[0].split(': ')[1].split('@')[0]
    assert recorded == name, f'host-interface must be the host end of the veth pair of shuttle ({name}), got {recorded}'
