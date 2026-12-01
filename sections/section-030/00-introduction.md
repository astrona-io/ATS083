# Using Linux Tools (iptables, ip, tcpdump) for Packet-level Issues

Picture a pod that cannot reach a Service. `kubectl get` shows that the pod is `Running`, the Service has an address and the EndpointSlice lists a ready pod. Every object looks right, and still the request fails. The cause is below the Kubernetes API, in the Linux network stack of a pod or a node.

Linux keeps that state in plain kernel objects: interfaces, addresses, routes, neighbour entries and packet filter rules. The command `ip` reads and changes interfaces, addresses and routes. The commands `iptables` and `nft` read and change the packet filter rules that kube-proxy and the network plugin write. The command `tcpdump` shows the packets that really cross an interface.

These tools answer questions that no Kubernetes object answers: which route did the kernel choose, which rule dropped the packet, and did the reply ever come back. In this section, you learn to read each layer and to repair a fault from the node.

## What you will learn

The section follows one packet from a pod to a Service and back:

- **Inspecting Pod Network Interfaces With ip.** What the network namespace of a pod holds, how a veth pair joins it to the node, how to read links, addresses, routes and neighbours, and how to enter the namespace of a pod from the node with `crictl` and `nsenter` to repair it.
- **Packet-level Tools: iptables, nftables And tcpdump.** How kube-proxy turns a Service into iptables rules, where to capture packets with `tcpdump` and how to read a TCP handshake, and how nftables, the iptables backends and the nftables mode of kube-proxy fit together.

## How this section works

Each module has its own playground: a private `kind` cluster with two nodes that runs Kubernetes v1.35 and the flannel network plugin. Start it from the first page of the module and keep it running while you read, because every page has commands to try.

When a page teaches a skill you can be graded on, a lab comes right after it. A lab gives you a short task in a fresh cluster and checks your result. The section ends with a capstone lab that combines the skills, and a short knowledge check.

## By the end of this section

You will be able to:

- read the interfaces, addresses, MTU, routes and neighbour entries of a pod and of a node with `ip`;
- find the process ID of a container with `crictl` and run `ip` in its network namespace with `nsenter`;
- match the `eth0` of a pod to the host end of its veth pair by the interface index;
- follow a Service request through the `KUBE-SERVICES`, `KUBE-SVC-` and `KUBE-SEP-` chains and read their counters;
- tell the `nf_tables` and `legacy` backends of `iptables` apart, and list and delete nftables tables and rules with `nft`;
- capture packets on the right interface with `tcpdump`, write them to a file and read a TCP handshake.
