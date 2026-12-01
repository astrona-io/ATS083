# Packet-level Tools: iptables, nftables And tcpdump

Some faults cannot be found by reading Kubernetes objects. The Service exists, the EndpointSlice lists a ready pod and the pod is `Running`, but the connection still fails. To find the fault, you must look at what the node does with each packet.

Two kinds of tools answer this. `iptables` and `nft` show the packet filter rules in the kernel: the rules that kube-proxy writes to turn a Service address into a pod address, and any rule that drops traffic. `tcpdump` shows the packets that really cross an interface. The rules tell you what should happen to a packet; the capture proves what did happen.

## What you will learn

After this module, you can:

- explain what kube-proxy writes into the `nat` table for a Service and its endpoints, and follow a packet through `KUBE-SERVICES`, `KUBE-SVC-` and `KUBE-SEP-`;
- read the rules and packet counters of a node with `iptables-save` and `iptables -L -n -v`;
- capture traffic with `tcpdump` in a pod, on a node and in a host-network pod, with a filter, into a file, and read a TCP handshake;
- tell the `nf_tables` and `legacy` backends of `iptables` apart with `iptables -V`;
- list tables and rules with `nft list ruleset` and `nft list table`, and delete a rule or a table;
- explain how the nftables mode of kube-proxy differs from its iptables mode.

## How the module is laid out

You start with **iptables And The Service Rules**, which follows a packet to a Service address through the chains of kube-proxy. **Capturing Packets With tcpdump** then shows where to capture, how to get `tcpdump` onto a node that has none, and how to read the result. **nftables And The iptables Backends** closes the module: it shows the rules that `iptables-save` does not show, and how kube-proxy works in nftables mode.

A lab follows **Capturing Packets With tcpdump**, in which you save a capture of a Service request and its reply in a host-network pod. A second lab follows the last part, so you can practise finding and removing the rules that drop a Service's traffic.

## Before you start

You should know the Kubernetes basics: Services, EndpointSlices, DaemonSets and the commands `kubectl exec` and `kubectl debug`. You should also know what TCP and UDP are, and what the TCP three-way handshake is.

## Your playground

Your playground is a `kind` cluster with two nodes that runs Kubernetes v1.37 with flannel v0.28.11. kube-proxy runs on each node in its default iptables mode. The cluster already runs these workloads:

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | `probe` Deployment and Service | A small HTTP server (podinfo) on port 9898 |
| `starfleet` | `shuttle` pod | A client pod with `curl` and the busybox tools |
| `outpost` | `drifter` pod | A client pod with `curl`, in another namespace |

`kubectl` already points at the playground cluster. Start your playground now and keep it running while you read:

<!-- astrona:playground -->
