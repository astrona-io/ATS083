# Pod CIDR Allocation To Nodes

Every pod in a Kubernetes cluster needs its own IP address, and no two pods may share one. Someone must keep track of which addresses are in use. Kubernetes solves this in two steps. First it gives each node a block of addresses that belongs only to that node. Then the network plugin on the node hands out addresses from that block, without asking any other node.

This module covers the first step: how the blocks are made, where you can read them, and how a network plugin such as flannel learns the block of its own node. It also covers clusters that run IPv4 and IPv6 side by side, where every node, pod and Service can hold one address of each family.

## What you will learn

After this module, you can:

- explain what a CIDR block is and how many addresses a `/24` block holds;
- explain what the node IPAM controller does and which kube-controller-manager flags control it;
- read the range of a node from `spec.podCIDR` and `spec.podCIDRs`, and the pod network from the cluster configuration;
- explain how flannel learns the range of its node and where it stores it;
- set `ipFamilyPolicy` and `ipFamilies` on a Service and predict its cluster IPs on a single-stack and a dual-stack cluster.

## How the module is laid out

You start with **The Cluster CIDR And Node Ranges**, which explains how the cluster-wide pod network is cut into one range per node. **Reading Ranges In Kubernetes Objects** then shows where the range of a node, the address of a pod and the network of flannel are stored. **IPv4/IPv6 Dual-Stack** closes the module with the flags, the plural fields and the Service settings of a cluster with two address families.

A lab follows the second and the third part, so you can practise the skill right away.

## Before you start

You should know the Kubernetes basics: pods, nodes, namespaces and Services. You should also be able to use `kubectl get`, `kubectl describe` and `kubectl apply`.

## Your playground

Your playground is a two-node `kind` cluster that runs Kubernetes v1.37 with flannel v0.28.11 as the network plugin. The cluster pod network is `10.244.0.0/16`, and the cluster has IPv4 only. It already runs these workloads:

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | `probe` Deployment and Service | A small HTTP server on port 9898 |
| `starfleet` | `shuttle` pod | A client pod with `curl` |
| `outpost` | `drifter` pod | A client pod with `curl` in another namespace |

`kubectl` already points at the playground cluster. Start your playground now and keep it running while you read:

<!-- astrona:playground -->
