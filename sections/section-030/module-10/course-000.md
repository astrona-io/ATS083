# Inspecting Pod Network Interfaces With ip

When a pod cannot reach another pod or a Service, the cause is often in the network stack of the pod: a missing address, a missing default route, a wrong MTU or a broken neighbour entry. The Kubernetes API shows the address of a pod, but it does not show the interfaces, routes and neighbour entries that Linux uses to send each packet.

The command `ip` from the iproute2 package shows them. `ip` always shows the network namespace it runs in. So the same command gives a different answer in a pod and on a node, and you must know where you run it.

## What you will learn

After this module, you can:

- explain what a network namespace holds and how a veth pair connects a pod to its node;
- run `ip` in a pod with `kubectl exec`, in an ephemeral debug container and on a node with `kubectl debug node`;
- read the state, MTU and MAC address of a link, the address of a pod, its routes and its neighbour entries;
- find the process ID of a container with `crictl` and run commands in its network namespace with `nsenter`;
- match the `eth0` of a pod to the host end of its veth pair, and repair a route or an MTU from the node.

## How the module is laid out

You start with **The Network Namespace Of A Pod**, which explains what the kernel gives each pod and how the CNI plugin connects it to the node. **Reading Links, Routes And Neighbours** then reads each `ip` object and links its fields to faults. **Entering A Pod Network Namespace From The Node** closes the module: it uses `crictl` and `nsenter` to reach a pod whose image has no tools, and to change what the pod cannot change itself.

A lab follows the last part, so you can practise the repair right away.

## Before you start

You should know the Kubernetes basics: pods, nodes, namespaces and the commands `kubectl get`, `kubectl exec` and `kubectl describe`. You should also know what an IP address, a subnet prefix and a default gateway are.

## Your playground

Your playground is a `kind` cluster with two nodes that runs Kubernetes v1.35 with flannel v0.28.10. The pod network is `10.244.0.0/16`, and each node gets one `/24` range of it. The cluster already runs these workloads:

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | `probe` Deployment and Service | A small HTTP server (podinfo) on port 9898 |
| `starfleet` | `shuttle` pod | A client pod with `curl` and the busybox tools |
| `outpost` | `drifter` pod | A client pod with `curl`, in another namespace |

`kubectl` already points at the playground cluster. Start your playground now and keep it running while you read:

<!-- astrona:playground -->
