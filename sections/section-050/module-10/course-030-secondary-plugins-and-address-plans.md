# Secondary Plugins And Address Plans

So far every extra network in this module used the `bridge` plugin and `host-local` addresses. That pair is easy to try, but it builds a network that never leaves the node. Real secondary networks usually reach something outside the cluster: a storage network, a management network, a range that a router already knows.

Two choices decide what a secondary network can do. The main plugin decides how the interface is built and where its traffic goes. The IPAM plugin decides how the interface gets its address. This part compares the common choices for both, and shows how one pod can get a fixed address and MAC address from its annotation.

## How the main plugins build an interface

The reference CNI plugins include four main plugins that you meet most often on a secondary network.

![Diagram: bridge connects the pod through a veth pair to a node-local bridge, macvlan and ipvlan create a child interface of the node eth0, and host-device moves a whole node interface into the pod](images/secondary-plugin-types.svg)

**bridge** creates a Linux bridge on the node (or reuses it) and connects the pod to it with a virtual Ethernet (veth) pair. Pods on the same node and the same bridge can talk to each other. Nothing joins the bridges of two nodes, so the network stays on one node unless you connect the bridge to something yourself. Use it for pod-to-pod traffic on one node and for practice.

**macvlan** creates a new interface on top of a node interface, called the master, set with `master`. Each macvlan interface has its own MAC address, so on the wire it looks like a separate machine. Without `master`, the plugin uses the interface of the node's default route. The `mode` field takes `bridge` (the default, macvlan interfaces on the same master can talk to each other), `private`, `vepa` or `passthru`. Use macvlan when the pod must appear on an existing layer-2 network with its own MAC address.

**ipvlan** also creates an interface on top of a master, but every ipvlan interface shares the MAC address of the master. The `mode` field takes `l2` (the default), `l3` or `l3s`. Use ipvlan when the network or the switch port allows only one MAC address per port, or limits how many it learns. An ipvlan interface cannot talk to its own master interface. Because the MAC is shared, DHCP works on ipvlan only with a client ID.

**host-device** moves an existing interface of the node into the pod, so the pod owns it alone and the node no longer sees it. You name it with `device`, `hwaddr`, `kernelpath` or `pciBusID`. When the pod is deleted, the plugin moves the interface back to the node. Use it when one pod needs a whole network card, for example a card reserved for a single network function.

The reference plugins also include `ptp` (a veth pair to the node without a bridge), `vlan` (a VLAN sub-interface of a master) and `tap`. Every plugin that a definition names must be in `/opt/cni/bin` on each node that can run the pod.

A master interface can carry macvlan interfaces or ipvlan interfaces, but not both at the same time. Plan one type per master.

## How the interface gets its address

The IPAM plugin is set in the `ipam` block of the main plugin. The reference plugins include three.

**host-local** hands out addresses from `subnet`, optionally narrowed by `rangeStart` and `rangeEnd`, and can add `routes` and `gateway`. It keeps its record of used addresses in files on each node. Two nodes with the same range do not know about each other, so both can hand out the same address. That is harmless on a bridge that never leaves the node, but it causes address conflicts on macvlan or ipvlan, where pods on different nodes share one wire. On a shared network, give each node its own range, or use one of the other choices.

**static** gives exactly the addresses it is told. They can come from the definition (`addresses`, each with `address` and an optional `gateway`, plus `routes` and `dns`), but then every pod using the definition gets the same address. On a secondary network you usually leave `addresses` out and let each pod bring its own address in the annotation, as the next heading shows. When the same address arrives from several places, the `ips` capability wins over the `args` field, which wins over the `IP` value in the environment variable `CNI_ARGS`.

**dhcp** asks a DHCP server on the outside network for an address. It needs the `dhcp` daemon running on each node, which this course does not install.

A cluster-wide IPAM plugin such as whereabouts keeps its record of used addresses in the Kubernetes API instead of in node files. All nodes then share one view of the range, so a single range can span every node without conflicts. It is installed separately from the reference plugins, and the playgrounds and labs of this course do not include it. Know what it is for, and why `host-local` cannot do the same.

## A fixed address and MAC address for one pod

The annotation keys `ips` and `mac` from the previous part ask for an address and a MAC address for one pod. Multus passes them to the plugins as runtime values, but a plugin receives a runtime value only when its configuration lists that capability:

- `"capabilities": {"ips": true}` on a plugin with `static` IPAM accepts the addresses from `ips`.
- `"capabilities": {"mac": true}` on the `tuning` plugin applies the MAC address from `mac`.

`tuning` is a meta plugin: it does not build an interface, it changes the interface that the plugin before it built. So the definition must be a configuration list, with `plugins` instead of `type`, and the main plugin first:

```yaml
apiVersion: k8s.cni.cncf.io/v1
kind: NetworkAttachmentDefinition
metadata:
  name: static-demo
  namespace: starfleet
spec:
  config: '{"cniVersion": "1.0.0", "name": "static-demo", "plugins": [{"type": "macvlan", "master": "eth0", "mode": "bridge", "capabilities": {"ips": true}, "ipam": {"type": "static"}}, {"type": "tuning", "capabilities": {"mac": true}}]}'
```

The pod then uses the JSON form of the annotation, because the text form has no place for an address:

```yaml
k8s.v1.cni.cncf.io/networks: '[{"name": "static-demo", "ips": ["192.168.100.30/24"], "mac": "02:00:00:00:00:30"}]'
```

Pick MAC addresses from the locally administered range: the second hex digit is `2`, `6`, `A` or `E`, as in `02:...`. Those never clash with the address burned into a real network card.

## Try it on the playground

Save the definition above as `networkattachmentdefinition-static-demo.yaml`. Then save this pod as `pod-pinned.yaml`:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: pinned
  namespace: starfleet
  annotations:
    k8s.v1.cni.cncf.io/networks: '[{"name": "static-demo", "ips": ["192.168.100.30/24"], "mac": "02:00:00:00:00:30"}]'
spec:
  containers:
  - name: client
    image: curlimages/curl:8.22.0
    command: ["sh", "-c", "while true; do sleep 30; done"]
```

Apply both files and wait for the pod:

```sh
kubectl apply -f networkattachmentdefinition-static-demo.yaml
kubectl apply -f pod-pinned.yaml
kubectl -n starfleet wait --for=condition=Ready pod/pinned --timeout=120s
```

Read the address and the MAC address of `net1`:

```sh
kubectl -n starfleet exec pinned -- ip -4 addr show dev net1
kubectl -n starfleet exec pinned -- cat /sys/class/net/net1/address
```

The first command shows `192.168.100.30/24`, and the second prints `02:00:00:00:00:30`. Now read the status annotation and find the entry with `"interface": "net1"`:

```sh
kubectl -n starfleet get pod pinned -o jsonpath="{.metadata.annotations['k8s\.v1\.cni\.cncf\.io/network-status']}"
```

Remove these test objects before you try ipvlan. The definition uses `eth0` as a macvlan master, and a master carries macvlan or ipvlan interfaces, not both:

```sh
kubectl delete -f pod-pinned.yaml -f networkattachmentdefinition-static-demo.yaml
```

### An ipvlan interface shares the MAC address of its master

The same steps show what makes ipvlan different from macvlan. This definition builds an ipvlan interface on the node's `eth0` in mode `l2`, with `host-local` addresses. Save it as `networkattachmentdefinition-ipvlan-demo.yaml`:

```yaml
apiVersion: k8s.cni.cncf.io/v1
kind: NetworkAttachmentDefinition
metadata:
  name: ipvlan-demo
  namespace: starfleet
spec:
  config: '{"cniVersion": "1.0.0", "name": "ipvlan-demo", "type": "ipvlan", "master": "eth0", "mode": "l2", "ipam": {"type": "host-local", "subnet": "192.168.110.0/24"}}'
```

Then save this pod as `pod-shared-mac.yaml`. The text after `@` in the annotation names the interface `side0` instead of `net1`:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: shared-mac
  namespace: starfleet
  annotations:
    k8s.v1.cni.cncf.io/networks: ipvlan-demo@side0
spec:
  containers:
  - name: client
    image: curlimages/curl:8.22.0
    command: ["sh", "-c", "while true; do sleep 30; done"]
```

Apply both files and wait for the pod:

```sh
kubectl apply -f networkattachmentdefinition-ipvlan-demo.yaml
kubectl apply -f pod-shared-mac.yaml
kubectl -n starfleet wait --for=condition=Ready pod/shared-mac --timeout=120s
```

Read the MAC address of `side0` in the pod and the name of the node that runs it:

```sh
kubectl -n starfleet exec shared-mac -- cat /sys/class/net/side0/address
kubectl -n starfleet get pod shared-mac -o jsonpath='{.spec.nodeName}{"\n"}'
```

The node's `eth0` is not visible from the pod, because the pod's own `eth0` belongs to the flannel `veth` pair. A node debug pod runs in the network namespace of the node, so it sees the node's `eth0`. Start one on the node from the last command, then run `cat /sys/class/net/eth0/address` in its shell and leave with `exit`:

```sh
kubectl debug node/<NODE_NAME> -it --image=curlimages/curl:8.22.0 -- sh
```

Both MAC addresses are the same: the `ipvlan` plugin gave `side0` the MAC address of its master. A macvlan interface on the same master would show a MAC address of its own. Remove the test objects and the `node-debugger-...` pod in the `default` namespace when you are done:

```sh
kubectl delete -f pod-shared-mac.yaml -f networkattachmentdefinition-ipvlan-demo.yaml
kubectl get pods -n default
kubectl delete pod -n default <NODE_DEBUGGER_POD>
```

## Common pitfalls

> [!WARNING]
> - **Sharing one host-local range across nodes.** Each node keeps its own record, so two pods on two nodes can get the same address. Split the range per node, use `static`, or use a cluster-wide IPAM plugin.
> - **Forgetting the capability.** Without `"ips": true` or `"mac": true` on the right plugin, the annotation keys are silently ignored.
> - **Putting `tuning` alone.** `tuning` changes an interface that another plugin built. It belongs in a `plugins` list after the main plugin.
> - **Mixing macvlan and ipvlan on one master.** A master interface can carry one of the two types, not both.
> - **Expecting the pod to reach its node over ipvlan.** An ipvlan interface cannot talk to its own master interface.
