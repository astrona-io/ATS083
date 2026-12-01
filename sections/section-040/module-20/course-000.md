# Troubleshooting Pod-to-Pod Connectivity

When a request from one pod to another pod or to a Service fails, the cause can sit in many places: the name, the Service, its endpoints, the port, the pod itself, or the network between two nodes. Guessing wastes time. This module teaches a fixed order of checks that narrows the fault to one layer.

## What you will learn

After this module, you can:

- explain how a Service selector, its EndpointSlices and `targetPort` decide where traffic goes;
- read the `ready`, `serving` and `terminating` conditions of an endpoint;
- explain how flannel carries a packet from a pod on one node to a pod on another node;
- tell a name problem, a Service problem and a pod network problem apart;
- tell a refused connection, a timeout and a reset apart;
- test pod-to-pod traffic by pod address, also across nodes.

## How the module is laid out

You start with **How Service Traffic Reaches A Pod**, which follows one request from a client pod through the node rules and the pod network to a server pod on another node. **Diagnosing Connection Failures** then gives the ordered checks, the meaning of each failure type and the commands for each check. A lab follows the second part.

## Before you start

You should know the Kubernetes basics: pods, labels, Services, and the commands `kubectl get`, `kubectl exec` and `kubectl describe`. The module **Troubleshooting Pod DNS** covers the name side, which this module checks first.

## Your playground

Your playground is a `kind` cluster with two nodes that runs Kubernetes v1.37 with the flannel network plugin. Everything works at the start. The cluster already runs these workloads:

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | `probe` Deployment and `probe` Service | A small web server (podinfo) on port 9898 |
| `starfleet` | `shuttle` pod | A client pod with `curl` |
| `outpost` | `drifter` pod | A client pod with `curl`, in another namespace |

`kubectl` already points at the playground cluster. Start your playground now and keep it running while you read:

<!-- astrona:playground -->
