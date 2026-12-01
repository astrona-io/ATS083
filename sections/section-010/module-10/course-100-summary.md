# Summary

Kubernetes leaves pod networking to the container runtime, and the runtime leaves it to a CNI plugin. The runtime finds the plugin by reading a configuration file in `/etc/cni/net.d` and by running the binary named in `type` from `/opt/cni/bin`. The kubelet takes no part in this call, so a network error during pod start comes from the runtime and from the files on the node.

When the directory holds several files, the runtime sorts them by name and uses the first valid one. A stale file with a lower prefix therefore wins over a new plugin's file, and every new pod on that node fails, even though the new plugin's pods look healthy. The fix is to move the stale file out of the directory, not to edit the new plugin's file.

The runtime calls the plugin binary once for each change. `ADD` connects a pod sandbox, `DEL` removes it, `CHECK` tests it and `VERSION` reports the versions the binary speaks. `GC` removes leftovers of attachments that no longer exist, and `STATUS` reports whether the plugin can serve `ADD` calls. The runtime passes the operation and the details of the pod in environment variables and sends the configuration on standard input. The plugin answers on standard output with a result of interfaces, addresses and routes, or with an error object and a non-zero exit code.

A network configuration list is more than settings. The runtime picks the highest version from `cniVersion` and `cniVersions`, builds a separate input for each plugin with `name`, `runtimeConfig` and `prevResult`, calls the plugins in list order on `ADD` and in reverse order on `DEL`, and stops at the first error. Capabilities carry Kubernetes data such as host ports and bandwidth annotations to the plugins that ask for them.

- The configuration directory is `/etc/cni/net.d`; the binary directory is `/opt/cni/bin`.
- The first valid file in name order is the active configuration.
- `type` is the file name of the binary; a missing binary leaves pods in `ContainerCreating`.
- A chained plugin gets the earlier result as `prevResult` and must pass it on.
- An IPAM plugin returns a result without `interfaces`.
- Error codes 0 to 99 belong to the specification; 7 is an invalid configuration and 11 means try again later.
- Flannel installs `10-flannel.conflist` with the plugins `flannel` and `portmap`, copied from the ConfigMap `kube-flannel-cfg` by the init container `install-cni`.

<!-- astrona:playground:destroy -->
