# Capturing Packets With tcpdump

`iptables` tells you what the node should do with a packet. `tcpdump` shows what really crosses an interface. When a connection fails, a capture answers questions that no Kubernetes object can answer: did the request leave the client, did it arrive, did the server answer, and did the answer come back. This page explains how to get `tcpdump` where you need it, where to capture, how to write a filter and how to read the result.

## What tcpdump does

`tcpdump` opens a network interface in the namespace where it runs, receives a copy of each packet and prints one line per packet. It does not change traffic. It needs the right to open a raw socket, so it runs as root with the capability `NET_RAW`, and with `NET_ADMIN` to switch an interface into promiscuous mode.

Two facts decide what a capture shows. First, `tcpdump` sees only the interfaces of its own network namespace. A capture in the node namespace does not show traffic on the loopback interface of a pod. Second, a capture shows each packet as it is on that interface. Before the Service `DNAT` the destination is the ClusterIP; after it, the destination is the pod address. The same request looks different at different points of the path.

## Getting tcpdump where you need it

The `kind` node image has no `tcpdump`, and most application images have none either. So you bring it in a tool image. `nicolaka/netshoot:v0.14` is a network troubleshooting image that contains `tcpdump`, `ip`, `curl` and `nft`.

To capture inside a pod, add an ephemeral debug container to it. The container shares the network namespace of the pod, so `eth0` is the pod's interface. The `netadmin` profile gives the container `NET_ADMIN` and `NET_RAW`:

```sh
PROBE_POD=$(kubectl -n starfleet get pods -l app=probe -o jsonpath='{.items[0].metadata.name}')
kubectl -n starfleet debug -it "pod/$PROBE_POD" --profile=netadmin --image=nicolaka/netshoot:v0.14 --target=probe -- tcpdump -nn -i eth0 tcp port 9898
```

To capture on a node, start a node debug pod with the same image. A node debug pod uses the host network, so `tcpdump` runs from the image but sees every interface of the node. Do not add `chroot /host` here, because the node has no `tcpdump`:

```sh
kubectl debug node/<NODE_NAME> -it --profile=sysadmin --image=nicolaka/netshoot:v0.14 -- tcpdump -nn -i any tcp port 9898
```

The interface name `any` captures on all interfaces at once, which helps when you do not know the path yet. Stop either capture with Ctrl+C.

## Where to capture

Choose the point of capture by the question you want to answer:

- In the client pod: the packet as the application sent it, with the ClusterIP as destination. It shows whether the client sends anything and whether replies arrive.
- In the server pod: the packet after the `DNAT`, with the pod address as destination. It shows whether the request reaches the server at all.
- On the node, on the host `veth` of one pod: all traffic of that pod, seen from the node.
- On the node, on `cni0`: traffic of all pods of the node.
- On the node interface `eth0`: traffic between nodes. Flannel's VXLAN backend wraps pod packets in UDP, and in the default flannel setup the outer port is UDP 8472, so the filter `udp port 8472` shows the tunnel.

The host `veth` of a pod is the node interface whose index is the number after `eth0@if` in the pod. Read the number in the pod, then find the name in the node debug pod:

```sh
kubectl -n starfleet exec shuttle -- ip link show dev eth0
ip -o link | awk -F': ' '$1 == <PEER_INDEX> {split($2, name, "@"); print name[1]}'
```

Run the second command in the node debug pod of the node that runs `shuttle`, with `<PEER_INDEX>` set to that number. Then `tcpdump -nn -i <VETH_NAME>` captures only the traffic of `shuttle`, even on a busy node.

Capture on both sides of one hop and compare. A packet that appears on the sender side and is missing on the receiver side was dropped between them.

## Writing a filter

Without a filter, a capture on a busy node is unreadable. A filter uses the pcap expression language, and these options and parts cover most cases:

- `-n` prints addresses as numbers, and `-nn` also prints ports as numbers. This stops name lookups, which slow the output and add DNS traffic of their own.
- `-i <interface>` selects the interface.
- `-c <count>` stops after that many packets.
- `host <address>`, `src host <address>` and `dst host <address>` select by address.
- `port <number>`, `tcp`, `udp` and `icmp` select by protocol and port.
- `and`, `or` and `not` combine parts; parentheses group them, inside quotes.
- `-w <file>` writes raw packets to a file, and `-r <file>` reads a file back.
- `-U` writes each packet to the `-w` file at once instead of when a buffer is full.
- `-e` prints the link-layer header with the MAC addresses.

A capture to a file lets you start it, run the test, and read it later without racing the output. In the node debug pod, write the packets for one pod address to a file, and read it back after the test:

```sh
tcpdump -i any -nn -U -c 20 -w /tmp/probe.pcap "tcp port 9898 and host <PROBE_POD_IP>"
tcpdump -nn -r /tmp/probe.pcap
```

Replace `<PROBE_POD_IP>` with an address from `kubectl -n starfleet get pods -l app=probe -o wide`. While the first command waits, send a request from `shuttle` to the `probe` Service in a second terminal. The file lives in the debug pod and goes away with it.

## Keeping a capture in a host-network pod

A node debug pod has a generated name, and its files go away with it. When a capture must stay for a colleague or for a later check, run `tcpdump` in a pod of your own that uses the host network. A pod with `hostNetwork: true` runs in the network namespace of its node, so it sees the same interfaces as a node debug pod: `eth0`, `cni0` and the host end of every pod `veth` pair.

Save this as `pod-netcheck.yaml`, with `<NODE_NAME>` set to the node of `shuttle` from `kubectl -n starfleet get pod shuttle -o wide`:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: netcheck
  namespace: starfleet
spec:
  nodeName: <NODE_NAME>
  hostNetwork: true
  containers:
  - name: netshoot
    image: nicolaka/netshoot:v0.14
    command: ["sleep", "infinity"]
    securityContext:
      capabilities:
        add: ["NET_ADMIN", "NET_RAW"]
```

`nodeName` places the pod on that node without the scheduler. The capabilities `NET_ADMIN` and `NET_RAW` let `tcpdump` open the interfaces, and `sleep infinity` keeps the container running so you can run commands in it. Apply it:

```sh
kubectl apply -f pod-netcheck.yaml
```

Then run the capture in the pod with `kubectl exec`, and send the request from `shuttle` in a second terminal while it waits. `timeout 20` ends the capture after 20 seconds if fewer than 20 packets arrive:

```sh
kubectl -n starfleet exec netcheck -- timeout 20 tcpdump -i any -nn -U -c 20 -w /tmp/probe.pcap "tcp port 9898 and host <PROBE_POD_IP>"
kubectl -n starfleet exec netcheck -- tcpdump -nn -r /tmp/probe.pcap
```

The file stays in `/tmp` of the `netcheck` container until you delete the pod. Because the filter names the pod address of `probe`, the file holds the request after the Service `DNAT`, with the pod address as destination, and the replies of `probe`. Delete the pod with `kubectl -n starfleet delete pod netcheck` when you no longer need it: a host-network pod with these capabilities can read all traffic of the node.

## Reading a TCP capture

Each line has a time stamp, the protocol, the source and destination with ports, and the TCP flags. The flags show the stage of the connection:

- `[S]` is a SYN, the first packet of a new connection.
- `[S.]` is a SYN-ACK, the answer of the server.
- `[.]` is an ACK, `[P.]` is data with an ACK, and `[F.]` closes the connection.
- `[R]` or `[R.]` is a reset: the receiver refused the connection or does not know it.

Four patterns cover most faults:

| What you see | What it means |
| --- | --- |
| SYN repeats, no SYN-ACK | The packet is lost on the way, or the server host does not answer |
| SYN answered with a reset | The packet reached the host, but no process listens on the port |
| Handshake completes, data stops | A size problem on the path, often the MTU, or an application that does not answer |
| SYN seen on the client but not on the server | A rule or route dropped it between the two captures |

Check the addresses as well as the flags. In the client capture the destination should be the ClusterIP, and in the server capture it should be the pod address. If the server never sees the request and the client shows a repeated SYN, look for a `DROP` rule on the node between them.

The same method works for UDP. A DNS query is a UDP packet to port 53, and the capture shows the query and the answer as two lines with the same transaction number. The filter `udp port 53` shows only DNS traffic.

You can now bring `tcpdump` to a pod or a node, pick the interface that answers your question, and read where a connection stops. When a capture shows a packet that enters the node and never leaves, and `iptables-save` shows nothing that drops it, the rule is in a place `iptables` does not show.

## Common pitfalls

> [!WARNING]
> `kubectl debug node/... -- chroot /host tcpdump` fails on a `kind` node, because the node has no `tcpdump`. Run `tcpdump` from the tool image instead.
>
> A capture can show passwords and tokens in unencrypted traffic. Capture only what you need, use a filter, and delete capture files when you are done.
>
> Ephemeral containers stay in the pod spec, and node debug pods keep running after you leave them. Delete the `node-debugger-...` pods, because they hold a privileged view of the node.
>
> On a busy node, `tcpdump` can drop packets from its own buffer. The summary at the end of a capture says how many packets the kernel dropped; a capture with dropped packets is not proof that a packet never arrived.
