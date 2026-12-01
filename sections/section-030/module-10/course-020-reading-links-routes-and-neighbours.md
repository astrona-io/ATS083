# Reading Links, Routes And Neighbours

A pod that cannot send a packet usually has one wrong value somewhere in its namespace: an interface that is down, a missing default route, an MTU that does not fit the overlay, or a gateway that does not answer. The command `ip` has one object for each kind of information: `link` for interfaces, `addr` for addresses, `route` for the routing table and `neigh` for the neighbour table. This page reads each object and links its fields to the faults they reveal.

The numbers in the output depend on your cluster, so this page describes the fields instead of showing sample output. Run each command in the playground and read your own values.

## Links: ip link

`ip link` lists the interfaces and their layer 2 properties, the properties below the IP layer:

```sh
kubectl -n starfleet exec shuttle -- ip link show
```

For each interface, read these fields:

- The flags in angle brackets. `UP` means the interface is switched on. `LOWER_UP` means the other end is connected. An interface that is `UP` but has no `LOWER_UP` carries no traffic.
- `mtu`, the maximum transmission unit: the largest packet, in bytes, that the interface sends without splitting it.
- `state`, the operational state. `UP` is normal; `DOWN` means no traffic passes.
- `link/ether`, the MAC address of the interface.
- The suffix after the name, as in `eth0@if` and a number: the interface index of the veth peer on the node.

The MTU needs care with flannel. The VXLAN backend wraps each pod packet in an outer UDP packet, which adds 50 bytes of headers. So the pod MTU must be 50 bytes lower than the MTU of the node interface. Flannel writes the right value as `FLANNEL_MTU` in `/run/flannel/subnet.env` on each node, and the CNI plugin sets it on `eth0` when the pod starts. If a pod MTU is higher than that value, small packets pass and large ones are dropped: a short request works, and a response with a large body hangs.

## Addresses: ip addr

The MTU tells you how big a packet may be; the address tells you who sends it. `ip addr` lists the addresses of each interface:

```sh
kubectl -n starfleet exec shuttle -- ip -4 addr show dev eth0
```

Read the line that starts with `inet`. It holds the address and the prefix length in one field, in the form `A.B.C.D/N`. In a flannel cluster the pod address lies inside the `/24` range of its node. The option `-4` prints only IPv4, `-o` prints one line per address (handy in scripts), and `dev eth0` limits the output to one interface.

If `eth0` has no `inet` line, the CNI plugin did not finish its work. Check the events of the pod and the log of the flannel pod on that node.

## Routes: ip route

An address alone does not send a packet anywhere. The routing table tells the kernel which interface and which next hop to use for each destination:

```sh
kubectl -n starfleet exec shuttle -- ip route show
```

A flannel pod has three entries. The default route, `default via <gateway> dev eth0`, covers every destination that no other route matches. A route for `10.244.0.0/16` via the same gateway covers the whole pod network. A connected route for the node's `/24` range covers the pods of the same node. The gateway is the address of `cni0` on the node, the first address of the node's range.

To ask which route the kernel would choose for one destination, use `ip route get`. It prints the chosen route, the source address and the device:

```sh
kubectl -n starfleet exec shuttle -- ip route get 10.96.0.1
```

`10.96.0.1` is the ClusterIP of the `kubernetes` Service in `kind`. It is not in the pod network, so only the default route matches. This is worth remembering: **a pod reaches every ClusterIP through its default route**. Without it, the pod still reaches other pods by their pod IP through the `10.244.0.0/16` route, but every Service request fails at once with "Network is unreachable".

The node has a larger table. It has one route for the range of each other node, through `flannel.1`, and one route for its own range, through `cni0`. A missing route for another node's range makes the pods on that node unreachable.

## Neighbours: ip neigh

The route names a gateway, but the pod still needs the MAC address of that gateway to send a frame. The neighbour table maps IP addresses on the same link to MAC addresses. Before the first packet to the gateway, the pod sends an ARP request and stores the answer:

```sh
kubectl -n starfleet exec shuttle -- ip neigh show
```

The table can be empty if the pod sent nothing recently. Send a request first, for example with `curl`, and look again. Read the state at the end of each line:

- `REACHABLE`: the entry was confirmed recently.
- `STALE`: the entry is known but was not confirmed for a while. This is not an error.
- `FAILED`: the neighbour did not answer ARP requests. The gateway or the veth link is broken.
- `INCOMPLETE`: a request is out and no answer has come yet.

## From symptom to cause

The four objects together explain most faults inside a pod:

| Symptom | What to check with ip |
| --- | --- |
| Pod has no address | `ip addr show dev eth0` has no `inet` line |
| Pod reaches pod IPs but no Service | `ip route show` has no `default` line |
| Pod cannot leave the node at all | `ip neigh` shows `FAILED` for the gateway, or `ip link` shows `eth0` without `LOWER_UP` |
| Large responses hang | `ip link` shows an MTU above `FLANNEL_MTU` |
| Traffic goes to the wrong interface | `ip route get` picks another device than expected |

You can now read every value that decides where a packet from a pod goes. The open question is how to reach a pod whose image has no `ip` at all, and how to fix a value the pod is not allowed to change.

## Common pitfalls

> [!WARNING]
> Read the device name at the end of each route line. A pod with several interfaces can have routes on `eth0` and on a second interface, and the kernel uses the most specific match, not the first line.
>
> `ip route get` shows the route the kernel would choose. It does not send a packet and does not prove that the next hop answers. Check `ip neigh` or send a real request for that.
>
> A `STALE` neighbour entry is normal. Only `FAILED` or a long-lasting `INCOMPLETE` point to a fault.
