# Multus And Network Attachment Definitions

A normal pod has one network interface, `eth0`, which connects it to the cluster pod network. Some workloads need a second one: a separate network for storage traffic, a leg on another network for a router function, or a fixed address in a range that the data centre already uses. Kubernetes has no field in the pod specification for this.

Multus adds it without changing Kubernetes. Multus is itself a Container Network Interface (CNI) plugin. The container runtime calls it instead of the cluster network plugin, and Multus then calls the cluster network plugin for `eth0` and one more plugin for every extra network that the pod asks for.

## What you will learn

After this module, you can:

- explain how Multus calls the default network first and the additional networks after it;
- find the Multus file on a node and tell which plugin is the default network;
- write a NetworkAttachmentDefinition and attach a pod to it with the text or the JSON form of the networks annotation;
- choose between the `bridge`, `macvlan`, `ipvlan` and `host-device` plugins, and between `host-local`, `static` and a cluster-wide IPAM plugin;
- set a fixed address and MAC address for one pod from its annotation;
- read the interfaces of a pod and the `network-status` annotation that Multus writes back.

## How the module is laid out

You start with **How Multus Adds Interfaces**, which follows one CNI call from the runtime through Multus to the plugins it calls. **Network Attachment Definitions And Annotations** shows the object that describes a network, the annotation that asks for it, and the status that Multus writes back. A lab follows, in which you attach a second interface to a pod. **Secondary Plugins And Address Plans** compares the plugins that build an extra interface and the ways to give it an address. Two labs follow: in the first you give pods fixed addresses and a fixed MAC address, and in the second you attach a pod to an ipvlan network and show that it shares the MAC address of the node interface.

## Before you start

You should know pods, annotations and namespaces, and know that the container runtime calls a CNI plugin when a pod starts. You should be able to use `kubectl get`, `kubectl apply` and `kubectl exec`.

## Your playground

Your playground is a two-node `kind` cluster that runs Kubernetes v1.37 with flannel v0.28.11 as the default network and Multus v4.3.2. The cluster already runs these workloads:

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server on port 9898 |
| `starfleet` | Pod `shuttle` | A client pod with `curl` |
| `starfleet` | NetworkAttachmentDefinition `side-net` | A bridge network on `192.168.50.0/24` |
| `starfleet` | Pod `tender` | A client pod with a second interface on `side-net` |
| `outpost` | Pod `drifter` | A client pod with `curl` in another namespace |

`kubectl` already points at the playground cluster. Start your playground now and keep it running while you read:

<!-- astrona:playground -->
