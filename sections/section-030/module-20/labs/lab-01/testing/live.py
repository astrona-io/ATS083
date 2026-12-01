# Live checks for this lab. check.py runs this file in its own globals, so
# wants(), command(), get(), node_exec(), NAMESPACE and WORKER are available
# here. The node checks run on the worker node, where the lab pods run.
import re


def service_rules_intact():
    """kube-proxy's Service rules must survive the repair: no flushed nat table."""
    rules = node_exec(WORKER, 'iptables-save', '-t', 'nat').stdout
    assert '-A KUBE-SERVICES' in rules, 'The nat table on the worker node has no KUBE-SERVICES rules; do not flush kube-proxy rules'
    assert NAMESPACE + '/probe' in rules, 'kube-proxy has no nat rule for the probe Service on the worker node'


def dropping_lines(text):
    return [line for line in text.splitlines() if '9898' in line and re.search(r'\b(DROP|drop)\b', line)]


if wants('iptables-backend'):
    recorded = get('configmap', 'node-firewall')['data'].get('iptables-backend', '').strip()
    assert recorded, 'ConfigMap node-firewall has no iptables-backend key'
    version = node_exec(WORKER, 'iptables', '-V').stdout
    found = re.search(r'\((nf_tables|legacy)\)', version)
    assert found, 'iptables -V on the worker node shows no backend'
    assert recorded == found.group(1), f'iptables-backend must be {found.group(1)}, got {recorded}'

if wants('raw-rule-removed'):
    service_rules_intact()
    left = dropping_lines(node_exec(WORKER, 'iptables-save', '-t', 'raw').stdout)
    assert not left, 'The raw table on the worker node still drops TCP port 9898: ' + left[0]

if wants('nft-rule-removed'):
    service_rules_intact()
    table = node_exec(WORKER, 'nft', 'list', 'table', 'inet', 'node-guard', success=False)
    if table.returncode == 0:
        left = dropping_lines(table.stdout)
        assert not left, 'The nftables table inet node-guard still drops TCP port 9898: ' + left[0].strip()

if wants('service-reachable'):
    service_rules_intact()
    service_ip = get('service', 'probe')['spec']['clusterIP']
    result = command(['kubectl', '-n', NAMESPACE, 'exec', 'shuttle', '--', 'curl', '-s', '-o', '/dev/null', '-w', '%{http_code}', '--max-time', '5', f'http://{service_ip}:9898/healthz'], success=False)
    assert result.stdout.strip() == '200', 'shuttle must get HTTP 200 from the probe Service, got: ' + (result.stdout.strip() or 'no response')
