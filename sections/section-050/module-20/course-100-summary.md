# Summary

A pod with a failed attachment never starts. It stays in `ContainerCreating` with no address, and its events show `FailedCreatePodSandBox`. Pods without the networks annotation on the same node start normally, which tells you the fault is in the attachment and not in the default network.

One attachment runs through five steps inside a single CNI call: Multus reads the annotation, finds each NetworkAttachmentDefinition, parses `spec.config`, runs the plugin named by `type`, and the IPAM plugin hands out an address. A fault in any step fails the whole call. The event message names the failing object or plugin near its end, so read it fully.

Check the causes in a fixed order: the definition exists in the namespace the annotation selects, the name matches exactly, the JSON is valid, `type` names a binary in `/opt/cni/bin` on the node, and the range is valid and has free addresses. Repair the definition when it is wrong, or the pod manifest when its annotation is wrong. Then delete the pod and create it again, because Multus reads both only when it builds the sandbox.

A repair is finished only when the pod runs, `ip -4 addr` inside it shows the extra interface with an address from its range, the `network-status` annotation lists that interface, and a request over the default network still works.

Key facts to remember:

- A short name in the annotation is looked up in the pod's own namespace; `namespace/name` points elsewhere unless namespace isolation forbids it.
- The API server stores `spec.config` without checking the JSON.
- A wrong `type` names a plugin that is missing from `/opt/cni/bin`.
- Do not edit the node files or flannel to fix an attachment.
- Check the interface inside the pod, not only the pod status.

<!-- astrona:playground:destroy -->
