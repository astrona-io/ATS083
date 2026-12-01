# How The Runtime Finds And Calls A CNI Plugin

Kubernetes does not connect pods to a network itself. The container runtime on each node does it, and the runtime hands the work to a program called a CNI plugin. The Container Network Interface (CNI) is the specification that says how the runtime finds that program, what it passes to it and what the program must return.

When a pod stays in `ContainerCreating` with a network error, the answer is almost never in the Kubernetes API. It is in two directories on the node and in the rules the runtime follows when it reads them. This module teaches you to read those files and calls, so that you can say which plugin runs on a node, in which order and with which settings.

## What you will learn

After this module, you can:

- name the directories `/etc/cni/net.d` and `/opt/cni/bin` and say what each one holds;
- explain how the runtime chooses between several configuration files, and fix a node where a stale file wins;
- name the operations `ADD`, `DEL`, `CHECK`, `VERSION`, `GC` and `STATUS`, and the environment variables of a call;
- read a network configuration list: the version fields, the network name, the plugin order, `capabilities` and `prevResult`;
- read a plugin result and an error object, and say what the common error codes mean.

## How the module is laid out

You start with **The CNI Configuration And Binary Directories**, which shows where the files live, how flannel puts them there and why the first file in name order wins. A lab follows right after it, on a node that has a stale configuration file. **The CNI Operations And Their Result** then follows one call from the runtime to the plugin and back. **The Network Configuration List And Versions** closes the module with the rules for versions, chaining, delegation, garbage collection and errors.

## Before you start

You should know the Kubernetes basics: pods, DaemonSets, ConfigMaps and namespaces. You should also be able to use `kubectl get`, `kubectl describe` and `kubectl exec`.

## Your playground

Your playground is a `kind` cluster with two nodes that runs Kubernetes v1.37. A node is a machine that runs pods. The cluster was created without kind's default network plugin. The playground installs the reference CNI plugins v1.9.1 on both nodes, installs flannel v0.28.11 and starts these workloads:

| Namespace | Object | What it is |
| --- | --- | --- |
| `kube-system` | `cni-plugins` DaemonSet | Copies the reference CNI plugins to `/opt/cni/bin` on every node |
| `kube-flannel` | `kube-flannel-ds` DaemonSet | The flannel pods, one per node |
| `kube-flannel` | `kube-flannel-cfg` ConfigMap | The CNI configuration list and the network settings of flannel |
| `starfleet` | `probe` Deployment and Service | A small web server on port 9898 |
| `starfleet` | `shuttle` pod | A client pod with `curl` |
| `outpost` | `drifter` pod | A client pod with `curl`, in another namespace |

`kubectl` already points at the playground cluster. Start your playground now and keep it running while you read:

<!-- astrona:playground -->
