# The Network Configuration List And Versions

A `.conflist` file looks like plain JSON settings, but the container runtime treats it as a program: it picks a specification version, builds a separate input for every plugin in the list, calls them in a fixed order and stops at the first error. When a pod fails to start, the error usually comes from one of these steps. This part follows the rules of version 1.1.0 of the CNI specification, so that you can read any list and predict what the runtime does with it.

## The top-level fields

Start with a list you can read on a running cluster. The flannel ConfigMap holds the list that every node uses:

```sh
kubectl -n kube-flannel get configmap kube-flannel-cfg -o jsonpath='{.data.cni-conf\.json}'
```

The list has the network name `cbr0`, the field `cniVersion` with the value `1.0.0` and two entries under `plugins`. A network configuration list can carry these top-level fields:

- `cniVersion`: the one specification version the list is written for.
- `cniVersions`: a list of versions the configuration supports, for example `["0.3.1", "1.0.0", "1.1.0"]`. A runtime that knows this field picks the highest version in the list that it also supports itself. When both fields are set, the runtime picks the highest version from both.
- `name`: the name of the network. It must be unique among the networks on the node. Plugins use it to keep their own state apart, for example `host-local` stores its address records under a directory with this name.
- `disableCheck`: when `true`, the runtime does not call `CHECK` for this network.
- `disableGC`: when `true`, the runtime does not call `GC` for this network. Use it when two runtimes share one network, because each runtime knows only its own containers.
- `loadOnlyInlinedPlugins`: when `true`, the runtime uses only the plugins written in this file, and not plugin files from a subdirectory of the configuration directory.
- `plugins`: the ordered list of plugin entries.

Before version 1.0.0, a node could also have a `.conf` file with one plugin and no `plugins` list. Version 1.0.0 removed that form from the specification. Runtimes still read it, but a new configuration should always be a list.

## What the runtime builds for each plugin

Each entry under `plugins` needs the field `type`, which is the file name of the binary in `/opt/cni/bin`. Some other fields have a fixed meaning:

- `capabilities`: the dynamic data this plugin wants from the runtime, for example `{"portMappings": true}` or `{"bandwidth": true}`.
- `ipMasq`, `ipam` and `dns`: common names for address masquerading, the address management plugin (`ipam.type`) and name server settings. A plugin may use them or ignore them.
- `runtimeConfig`, `args` and every key that starts with `cni.dev/`: reserved. The runtime fills them; you do not write them in the file.

The runtime does not send the list as it is. For each plugin, it builds a new JSON object from that plugin's entry and adds four things: `cniVersion` and `name` from the top of the list, `runtimeConfig` with the data for the capabilities the plugin asked for, and `prevResult` with the result of the plugin before it. It also removes `capabilities`. The first plugin of an `ADD` gets no `prevResult`.

A capability is how Kubernetes data reaches a plugin. containerd reads the `hostPort` fields of a pod and passes them as `runtimeConfig.portMappings` to every plugin that has `"portMappings": true`. In the same way, it reads the pod annotations `kubernetes.io/ingress-bandwidth` and `kubernetes.io/egress-bandwidth` and passes them as `runtimeConfig.bandwidth` to a plugin with `"bandwidth": true`. A plugin that does not ask for a capability never sees that data.

## The order of the calls

The order of the list decides the order of the work, and the direction changes with the operation.

![Diagram: the runtime calls the plugins of a list in order for ADD and in reverse order for DEL](images/chain-add-and-del-order.svg)

The drawing shows the flannel list. On `ADD`, the runtime calls `flannel` first, then calls `portmap` with the result of `flannel` as `prevResult`. On `DEL`, it calls `portmap` first and `flannel` last.

- `ADD` runs the plugins in list order. If a plugin fails, the runtime stops and returns that error; later plugins are not called.
- `DEL` runs the plugins in reverse order. Each plugin gets the final result of the last `ADD` as `prevResult`. The runtime must call `DEL` even after a failed `ADD`, so a plugin must clean up a half-finished attachment and must not fail when there is nothing to remove.
- `CHECK` runs in list order with the final `ADD` result. The runtime skips it when `disableCheck` is `true`.
- An attachment is the pair of `CNI_CONTAINERID` and `CNI_IFNAME`. The runtime never runs two operations on the same attachment at the same time.

A chained plugin must return the result it received, changed or not. If `portmap` dropped the `ips` list, the runtime would not learn the pod address.

## Delegation and the IPAM result

A plugin can call another plugin itself. This is delegation. The `flannel` plugin delegates to `bridge`, and `bridge` delegates address management to `host-local`. The caller finds the binary through `CNI_PATH`, passes the same environment variables and sends a full configuration on standard input. If the delegated plugin fails during `ADD`, the caller calls `DEL` on it before it returns its own error.

An IP Address Management (IPAM) plugin returns an abbreviated result. It has `ips`, `routes` and `dns`, but no `interfaces` list, and its entries in `ips` have no `interface` index, because the IPAM plugin creates no interface. The main plugin, `bridge` here, adds the interfaces and the index before it returns the full result.

## Version, garbage collection and status

Three operations do not work on one pod. `VERSION` asks the binary which versions it speaks. The answer has the field `cniVersion` and the list `supportedVersions`. A runtime that wants version 1.1.0 from a plugin whose `supportedVersions` stops at `1.0.0` gets error code 1. You can ask a plugin on a node without side effects, because `VERSION` does not touch any network namespace:

```sh
NODE="$(kubectl get nodes -o jsonpath='{.items[0].metadata.name}')"
kubectl debug node/"$NODE" -it --image=busybox:1.37.0 -- chroot /host sh -c 'echo "{\"cniVersion\":\"1.0.0\"}" | CNI_COMMAND=VERSION /opt/cni/bin/bandwidth'
```

The output is one JSON object, and its `supportedVersions` list names every version the binary accepts in its input. Delete the `node-debugger` pod when you finish.

`GC` removes leftovers. The runtime sends the list of attachments that are still valid in the field `cni.dev/valid-attachments`, as objects with `containerID` and `ifname`. The plugin frees every resource, for example an IP address, that belongs to an attachment not in that list. `GC` continues past errors, runs only while no `ADD` or `DEL` runs for that network, and does not replace `DEL`: the runtime must still call `DEL` for every container it removes.

`STATUS` asks whether the plugin is ready for `ADD` calls now. A plugin answers with exit code 0, or with error 50 (the plugin is not available) or 51 (the plugin is not available and existing containers may have limited connectivity).

## The error codes

A failed call prints an error object with `cniVersion`, `code`, `msg` and optional `details`, and exits with a non-zero code. Codes 0 to 99 are reserved for the specification. Codes 100 and above are free for each plugin to use.

| Code | Meaning |
| --- | --- |
| 1 | Incompatible CNI version |
| 2 | Unsupported field in the network configuration |
| 3 | Container unknown or does not exist; nothing needs to be cleaned up |
| 4 | Invalid environment variables, such as a bad `CNI_COMMAND` |
| 5 | I/O failure, for example the plugin could not read its input |
| 6 | Failed to decode the content, for example invalid JSON |
| 7 | Invalid network configuration |
| 11 | Try again later; the plugin hit a short failure |
| 50 | The plugin is not available (`STATUS`) |
| 51 | The plugin is not available, and existing containers may have limited connectivity (`STATUS`) |

The kubelet does not show these numbers itself. It shows the `msg` text in the pod events, so a code 7 from a wrong `ipam` block reaches you as a sentence in `kubectl describe pod`.

You can now read a list as the runtime reads it: which version it picks, what each plugin receives, in which order the plugins run and what a failure means. What is still open is how a real installer puts such a list on every node and how you prove that the node and its pods are then ready.

## Common pitfalls

> [!WARNING]
> Do not add `runtimeConfig` or `prevResult` to a list by hand; the runtime fills them, and a plugin that asked for no capability ignores the data. Put a plugin that needs a result, such as `portmap` or `bandwidth`, after the plugin that creates the interface, never first. Do not raise `cniVersion` above what every plugin in the list supports, because one old binary fails the whole `ADD` with code 1. A `GC` or a manual cleanup does not replace `DEL`.
