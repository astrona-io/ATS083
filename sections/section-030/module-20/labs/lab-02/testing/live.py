# Live checks for this lab. check.py runs this file in its own globals, so
# wants(), command(), get(), NAMESPACE and WORKER are available here. The lab
# pods run on the worker node.
import json
import re

PACKET = re.compile(r'\bIP6? (\S+) > (\S+?):')


def netcheck():
    """The capture pod: netshoot on the host network of the worker node."""
    pod = get('pod', 'netcheck')
    spec = pod['spec']
    assert spec.get('hostNetwork') is True, 'Pod netcheck must use the host network'
    assert spec.get('nodeName') == WORKER, 'Pod netcheck must run on ' + WORKER
    assert any(container.get('image') == 'nicolaka/netshoot:v0.14' for container in spec['containers']), 'Pod netcheck must run the image nicolaka/netshoot:v0.14'
    assert pod.get('status', {}).get('phase') == 'Running', 'Pod netcheck must be running'
    return pod


def addresses():
    """The pod address of shuttle and the pod addresses of probe."""
    shuttle_ip = get('pod', 'shuttle')['status'].get('podIP')
    probe_pods = json.loads(command(['kubectl', '-n', NAMESPACE, 'get', 'pods', '-l', 'app=probe', '-o', 'json']).stdout)['items']
    probe_ips = [pod['status'].get('podIP') for pod in probe_pods if pod['status'].get('podIP')]
    assert shuttle_ip and probe_ips, 'shuttle and probe must have pod IP addresses'
    return shuttle_ip, probe_ips


def packets():
    """(source, destination) of every IP packet in /tmp/probe.pcap, read in
    netcheck, and the lines of the packets that are not IP."""
    netcheck()
    result = command(['kubectl', '-n', NAMESPACE, 'exec', 'netcheck', '--', 'tcpdump', '-nn', '-r', '/tmp/probe.pcap'], success=False)
    assert result.returncode == 0, 'tcpdump cannot read /tmp/probe.pcap in netcheck'
    lines = [line for line in result.stdout.splitlines() if line.strip()]
    assert lines, 'The capture /tmp/probe.pcap holds no packets'
    found, other = [], []
    for line in lines:
        match = PACKET.search(line)
        if match:
            found.append((match.group(1), match.group(2)))
        else:
            other.append(line)
    return found, other


if wants('netcheck-running'):
    netcheck()

if wants('capture-request'):
    found, other = packets()
    assert not other, 'The capture must hold only TCP port 9898 packets, found: ' + other[0]
    other = [pair for pair in found if not (pair[0].endswith('.9898') or pair[1].endswith('.9898'))]
    assert not other, 'The capture must hold only TCP port 9898 packets, found ' + ' > '.join(other[0])
    shuttle_ip, probe_ips = addresses()
    assert any(source.startswith(shuttle_ip + '.') and any(target == address + '.9898' for address in probe_ips) for source, target in found), \
        'The capture holds no request from shuttle to the probe pod address on port 9898'

if wants('capture-reply'):
    found, _ = packets()
    shuttle_ip, probe_ips = addresses()
    assert any(any(source == address + '.9898' for address in probe_ips) and target.startswith(shuttle_ip + '.') for source, target in found), \
        'The capture holds no reply from the probe pod on port 9898 to shuttle'
