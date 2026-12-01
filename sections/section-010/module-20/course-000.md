# Installing A Network Plugin On A Cluster

A new Kubernetes cluster can run its control plane before it has a pod network, but it cannot run ordinary pods. The nodes report `NotReady`, CoreDNS waits in `Pending`, and every new pod waits with it. A network plugin fixes this, and after the install you often have to configure it as well.

This module starts on such a cluster. It explains which component reports the problem and why some pods still run, installs flannel from one pinned manifest and verifies the result, and then changes the CNI chain that flannel installs on every node.

## What you will learn

After this module, you can:

- explain why a node reports `NotReady` when no CNI configuration exists, and which pods still run;
- install flannel from a pinned manifest and say what each object in it does;
- verify the install at three levels: `Ready` nodes, pod addresses from the pod network and traffic between pods on different nodes;
- add a plugin to the flannel chain through the ConfigMap `kube-flannel-cfg` and roll the change out to every node;
- give a pod a bandwidth limit with pod annotations and find the queue that the `bandwidth` plugin creates.

## How the module is laid out

You start with **Why Nodes Stay NotReady Without A Plugin**, which reads the symptoms of a cluster with no network plugin and names the component behind each one. **Installing And Verifying Flannel** then installs flannel and checks it at three levels; a lab follows on a cluster where you do the install yourself. **Adding A Plugin To The Flannel Chain** closes the module by adding the `bandwidth` plugin, with a second lab right after it.

## Before you start

You should know the Kubernetes basics: pods, DaemonSets, ConfigMaps, namespaces, and taints and tolerations. A taint is a mark on a node that keeps pods away unless they have a matching toleration. You should also be able to use `kubectl get`, `kubectl describe` and `kubectl apply`.

## Your playground

Your playground is a `kind` cluster with two nodes that runs Kubernetes v1.37. It was created without a network plugin, so `/etc/cni/net.d` is empty on both nodes and both nodes are `NotReady`. You install flannel yourself while you read. The cluster has no example workloads; you create test pods when a step needs them.

| Namespace or node | Object | What it is |
| --- | --- | --- |
| `kube-system` | `cni-plugins` DaemonSet | Copies the reference CNI plugins v1.9.1, such as `bridge`, `host-local` and `bandwidth`, to `/opt/cni/bin` on every node |
| control-plane node | Node | Runs the API server and the other control plane components |
| worker node | Node | Runs ordinary pods |

`kubectl` already points at the playground cluster. Start your playground now and keep it running while you read:

<!-- astrona:playground -->
