# Troubleshooting Secondary Interfaces

An extra network depends on more parts than the default network: the annotation on the pod, a NetworkAttachmentDefinition in the right namespace, valid JSON in that definition, a plugin binary on the node and an IPAM plugin with free addresses. A fault in any of them stops the pod from starting, while pods without the annotation keep running as if nothing were wrong.

This module shows how to find out which part failed and how to repair it without touching the default network.

## What you will learn

After this module, you can:

- recognise a pod that waits for a failed attachment;
- read the events of the pod to find the step that failed;
- name the common causes: a missing definition, a wrong namespace or name, a wrong plugin type, invalid JSON and an exhausted range;
- repair the definition or the pod, and create the pod again;
- prove that the pod got the interfaces it asked for and that the default network still works.

## How the module is laid out

You start with **Reading Attachment Failures**, which follows the steps of one attachment and shows where the error text appears. **Repairing Attachments And Checking Results** gives the repair for each cause and the checks that prove a repair worked. A lab follows, in which you repair several broken attachments at once.

## Before you start

You should know how Multus calls the default network and the additional networks, and how a NetworkAttachmentDefinition and the networks annotation work. The module **Multus And Network Attachment Definitions** covers both.

## Your playground

Your playground is a two-node `kind` cluster that runs Kubernetes v1.37 with flannel v0.28.11 and Multus v4.3.2. Two pods in it cannot start because their attachments are broken.

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server on port 9898 |
| `starfleet` | Pod `shuttle` | A client pod with `curl` |
| `starfleet` | NetworkAttachmentDefinition `side-net` | A bridge network on `192.168.60.0/24` |
| `starfleet` | NetworkAttachmentDefinition `dock-net` | A network with a wrong plugin type |
| `starfleet` | Pod `cutter` | Uses `dock-net`, cannot start |
| `outpost` | Pod `ferry` | Uses `side-net`, cannot start |
| `outpost` | Pod `drifter` | A client pod with `curl` |

`kubectl` already points at the playground cluster. Start your playground now and keep it running while you read:

<!-- astrona:playground -->
