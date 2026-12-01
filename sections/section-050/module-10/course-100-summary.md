# Summary

Multus is a meta plugin: a CNI plugin that calls other CNI plugins. Its file in `/etc/cni/net.d` starts with `00-`, so the container runtime calls Multus instead of the cluster network plugin. Multus first calls the default network, here flannel, which builds `eth0`. In the automatic mode the installer takes the default network from the first other CNI file on the node, and in a hand-written configuration `clusterNetwork` names it. Multus then calls one plugin for each additional network that the pod asks for, all inside one CNI call. If any of them fails, the pod does not start.

An additional network is described by a NetworkAttachmentDefinition. Its `spec.config` holds a CNI configuration as a JSON string. A pod asks for it with the annotation `k8s.v1.cni.cncf.io/networks`, in a text form (`name`, `namespace/name`, `name@interface`) or a JSON form with the keys `name`, `namespace`, `interface`, `ips`, `mac` and `default-route`. The definition is looked up in the pod's namespace unless the annotation names another one. Multus reads the annotation only when it builds the pod sandbox, and after the pod starts it writes `k8s.v1.cni.cncf.io/network-status` with the interface, addresses and MAC address of every network.

The main plugin decides where traffic goes. `bridge` stays on one node, `macvlan` and `ipvlan` put the pod on the network of a node interface (with its own MAC address or with the shared one), and `host-device` hands a whole node interface to the pod. The IPAM plugin decides the address. `host-local` keeps per-node records and can hand out the same address on two nodes. `static` takes addresses from the definition or, with the `ips` capability, from the pod annotation. A cluster-wide IPAM plugin such as whereabouts keeps one record in the Kubernetes API. A MAC address from the annotation needs the `tuning` plugin with the `mac` capability, in a configuration list after the main plugin.

Key facts to remember:

- The default network always runs first and builds `eth0`. Services and DNS use only that network.
- `spec.config` is a plain string to the API server, so broken JSON is stored without an error.
- Without `@interface`, extra interfaces are named `net1`, `net2` and so on, in the order of the annotation.
- `ips` and `mac` in the annotation work only when a plugin in the definition lists the matching capability.
- One master interface carries macvlan or ipvlan interfaces, not both.

<!-- astrona:playground:destroy -->
