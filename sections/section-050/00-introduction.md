# Configuring Multi-interface Pods

A normal pod has one network interface, `eth0`, on the cluster pod network. Some workloads need more: a router that sits between two networks, a storage client that keeps its traffic off the pod network, or an application that must reach a fixed address range in the data centre. Kubernetes has no field for a second interface.

Multus is a Container Network Interface (CNI) plugin that fills this gap. The container runtime calls Multus, and Multus calls other CNI plugins in turn: first the cluster network plugin for `eth0`, then one plugin for each extra network that the pod asks for in an annotation. Each extra network is described in a NetworkAttachmentDefinition object.

An extra interface depends on one more object, one more plugin and one more annotation, so it fails in more ways than the default network. In this section, you learn how to build these attachments and how to find out why one fails.

## What you will learn

- **Multus And Network Attachment Definitions.** How Multus sits in front of the cluster network plugin, how a NetworkAttachmentDefinition describes a network, how a pod asks for it, and how Multus reports the result. You also choose between the `bridge`, `macvlan`, `ipvlan` and `host-device` plugins, and give a pod a fixed address and MAC address.
- **Troubleshooting Secondary Interfaces.** How to read the events of a pod that never starts, check the causes in a fixed order, repair the definition or the pod, and prove that the pod got what it asked for.

## How this section works

Each module has its own playground: a private `kind` cluster that runs Kubernetes v1.35 with flannel as the default network and Multus v4.3.1. Start it from the first page of the module and keep it running while you read, because every page has commands to try.

When a page teaches a skill you can be graded on, a lab comes right after it. A lab gives you a short task in a fresh cluster and checks your result. The section ends with a capstone lab and a knowledge check.

## By the end of this section

You will be able to:

- explain how Multus calls the default network and each additional network, and which file on the node makes that happen;
- write a NetworkAttachmentDefinition and attach a pod to it with the text or the JSON form of the networks annotation;
- choose a plugin and an IPAM plugin that fit the network you need, and set a fixed address and MAC address from the annotation;
- read the `network-status` annotation and the interfaces inside a pod;
- find and repair a missing definition, a wrong namespace, a wrong plugin type and invalid JSON.
