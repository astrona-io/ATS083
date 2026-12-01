# IPAM In The CNI Plugin

A node range is only a block of addresses. Someone must still pick one free address for each new pod, remember that it is taken and release it when the pod stops. This work is called IP address management (IPAM), and the CNI plugin does it on every node, without asking the control plane.

This module follows one pod start through flannel and the standard `host-local` IPAM plugin, and shows the files that keep the state on the node. You then see what happens when a range runs out or overlaps another network. The module ends with the third address range of the cluster: the Service range, which the API server manages itself.

## What you will learn

After this module, you can:

- explain what an IPAM plugin does and how a network plugin calls it;
- describe the fields of a `host-local` configuration: `ranges`, `subnet`, `rangeStart`, `rangeEnd`, `gateway` and `dataDir`;
- find the allocation files of `host-local`, read what each file holds and release stale ones;
- calculate the capacity of a node range and compare it with the pod limit of the kubelet;
- give a Service a static cluster IP and read the ServiceCIDR and IPAddress objects.

## How the module is laid out

You start with **The host-local IPAM Plugin**, which explains the configuration and the files of the plugin. **Capacity, Exhaustion And Overlap** then shows how many pods a range can hold, what a full range looks like and how to release addresses that stale files hold. **Service ClusterIP Allocation** closes the module with the static and dynamic bands of the Service range.

A lab follows the second and the third part, so you can practise the skill right away.

## Before you start

You should know that each node has a pod CIDR and that the CNI plugin is called when a pod starts. The previous module covers both.

## Your playground

Your playground is a two-node `kind` cluster that runs Kubernetes v1.37 with flannel v0.28.11. The pod network is `10.244.0.0/16`. It already runs these workloads:

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | `probe` Deployment and Service | A small HTTP server on port 9898 |
| `starfleet` | `crew` Deployment | Four pods with the same small HTTP server |
| `starfleet` | `shuttle` pod | A client pod with `curl` |
| `outpost` | `drifter` pod | A client pod with `curl` in another namespace |

`kubectl` already points at the playground cluster. Start your playground now and keep it running while you read:

<!-- astrona:playground -->
