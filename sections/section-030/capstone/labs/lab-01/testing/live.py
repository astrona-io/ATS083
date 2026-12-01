# Live checks for this lab. check.py runs this file in its own globals, so
# wants(), command(), get(), node_exec(), NAMESPACE and WORKER are available
# here. The node checks run on the worker node, where the lab pods run.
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


def service_rules_intact():
    """kube-proxy's Service rules must survive the repair: no flushed nat table."""
    rules = node_exec(WORKER, 'iptables-save', '-t', 'nat').stdout
    assert '-A KUBE-SERVICES' in rules, 'The nat table on the worker node has no KUBE-SERVICES rules; do not flush kube-proxy rules'
    assert NAMESPACE + '/probe' in rules, 'kube-proxy has no nat rule for the probe Service on the worker node'


def netcheck():
    pod = get('pod', 'netcheck')
    spec = pod['spec']
    assert spec.get('hostNetwork') is True, 'Pod netcheck must use the host network'
    assert spec.get('nodeName') == WORKER, 'Pod netcheck must run on ' + WORKER
    assert any(container.get('image') == 'nicolaka/netshoot:v0.14' for container in spec['containers']), 'Pod netcheck must run the image nicolaka/netshoot:v0.14'
    status = pod.get('status', {})
    assert status.get('phase') == 'Running', 'Pod netcheck must be running'
    return pod


if wants('shuttle-route'):
    shuttle()
    output = node_exec(WORKER, 'ip', '-4', '-o', 'addr', 'show', 'dev', 'cni0').stdout
    gateway = re.search(r'inet (\d+\.\d+\.\d+\.\d+)/', output)
    assert gateway, 'cni0 on the worker node has no IPv4 address'
    routes = [line.split() for line in node_exec(WORKER, 'nsenter', '-t', shuttle_pid(), '-n', 'ip', '-4', 'route', 'show', 'default').stdout.splitlines() if line.strip()]
    assert len(routes) == 1, f'shuttle must have exactly one IPv4 default route, found {len(routes)}'
    route = routes[0]
    assert 'via' in route and route[route.index('via') + 1] == gateway.group(1), 'The default route of shuttle must go via the cni0 address of its node'
    assert 'dev' in route and route[route.index('dev') + 1] == 'eth0', 'The default route of shuttle must use eth0'

if wants('node-rule-removed'):
    service_rules_intact()
    table = node_exec(WORKER, 'nft', 'list', 'table', 'inet', 'node-guard', success=False)
    if table.returncode == 0:
        left = [line.strip() for line in table.stdout.splitlines() if '9898' in line and re.search(r'\bdrop\b', line)]
        assert not left, 'The nftables table inet node-guard still drops TCP port 9898: ' + left[0]

if wants('service-reachable'):
    shuttle()
    service_rules_intact()
    service_ip = get('service', 'probe')['spec']['clusterIP']
    result = command(['kubectl', '-n', NAMESPACE, 'exec', 'shuttle', '--', 'curl', '-s', '-o', '/dev/null', '-w', '%{http_code}', '--max-time', '5', f'http://{service_ip}:9898/healthz'], success=False)
    assert result.stdout.strip() == '200', 'shuttle must get HTTP 200 from the probe Service, got: ' + (result.stdout.strip() or 'no response')

if wants('capture-saved'):
    netcheck()
    shuttle_ip = shuttle()['status'].get('podIP')
    probe_pods = json.loads(command(['kubectl', '-n', NAMESPACE, 'get', 'pods', '-l', 'app=probe', '-o', 'json']).stdout)['items']
    probe_ips = [pod['status'].get('podIP') for pod in probe_pods if pod['status'].get('podIP')]
    assert shuttle_ip and probe_ips, 'shuttle and probe must have pod IP addresses'
    result = command(['kubectl', '-n', NAMESPACE, 'exec', 'netcheck', '--', 'tcpdump', '-nn', '-r', '/tmp/probe.pcap'], success=False)
    assert result.returncode == 0, 'tcpdump cannot read /tmp/probe.pcap in netcheck'
    replies = [line for line in result.stdout.splitlines() if any(f'{address}.9898 > {shuttle_ip}.' in line for address in probe_ips)]
    assert replies, 'The capture /tmp/probe.pcap holds no packet from probe port 9898 to shuttle'
