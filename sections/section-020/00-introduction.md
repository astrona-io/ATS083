# Managing IPAM and Pod CIDR Allocation

Picture a cluster where new pods suddenly stay in `ContainerCreating` on one node, while the same pods start fine on every other node. Nothing is wrong with the image or the scheduler. The node has simply run out of pod addresses. To find and fix faults like this, you need to know who hands out pod addresses, and where they keep track of them.

Kubernetes splits this work into two levels. The cluster gives each node a range of addresses, called the pod CIDR. The Container Network Interface (CNI) plugin on the node then hands out single addresses from that range, a job called IP address management (IPAM). Services get their addresses from a third range, which the API server manages.

In this section, you learn how each of these ranges is set, where you can read it, and what goes wrong when a range is full, overlaps another network or needs a second address family.

## What you will learn

The section moves from the cluster down to a single address:

- **Pod CIDR Allocation To Nodes.** How the node IPAM controller cuts the cluster CIDR into one range per node, how flannel learns that range, and how IPv4/IPv6 dual-stack adds a second range for every node, pod and Service.
- **IPAM In The CNI Plugin.** How the `host-local` IPAM plugin picks and records each pod address, how many pods a range can hold, what an exhausted range looks like, and how the API server allocates Service cluster IPs.

## How this section works

Each module has its own playground: a private two-node `kind` cluster that runs Kubernetes v1.35 with flannel. Start it from the first page of the module and keep it running while you read, because every page has commands to try.

When a page teaches a skill you can be graded on, a lab comes right after it. A lab gives you a short task in a fresh cluster and checks your result. Each module ends with a summary, and the section ends with a capstone lab and a short knowledge check.

## By the end of this section

You will be able to:

- read the cluster CIDR, the range of each node and the address of each pod, and match them;
- explain the kube-controller-manager flags that control node ranges, also for a dual-stack cluster;
- set `ipFamilyPolicy` and `ipFamilies` on a Service and predict the cluster IPs it gets;
- find the allocation files of `host-local` and release addresses that stale files hold;
- give a Service a fixed cluster IP from the static band of the Service range.
