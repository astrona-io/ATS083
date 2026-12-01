# Network Attachment Definitions And Annotations

An additional network is described by a NetworkAttachmentDefinition, and a pod chooses it with an annotation. This part shows both objects in detail, the annotation forms you can use and the status that Multus writes back after the pod starts.

## The NetworkAttachmentDefinition object

The Multus installation adds a custom resource definition named `network-attachment-definitions.k8s.cni.cncf.io`. The kind is `NetworkAttachmentDefinition`, the API version is `k8s.cni.cncf.io/v1`, and the short name is `net-attach-def`. The object is namespaced.

The object has one important field: `spec.config`. It is a string, and the string holds a CNI configuration in JSON. The object adds nothing else that Multus needs. This is the example from the playground:

```yaml
apiVersion: k8s.cni.cncf.io/v1
kind: NetworkAttachmentDefinition
metadata:
  name: side-net
  namespace: starfleet
spec:
  config: '{"cniVersion": "1.0.0", "name": "side-net", "type": "bridge", "bridge": "side0", "ipam": {"type": "host-local", "subnet": "192.168.50.0/24"}}'
```

Read the JSON as a normal CNI configuration:

- `cniVersion` is the version of the CNI specification that the configuration follows.
- `name` is the name of the network. Keep it equal to the name of the object, so that errors and the status annotation are easy to match.
- `type` is the name of the main plugin. It must match a binary in `/opt/cni/bin` on every node that can run the pod.
- `bridge` is the name of the Linux bridge that the `bridge` plugin creates or reuses on the node.
- `ipam` selects the IPAM plugin and its settings. Here `host-local` hands out addresses from `192.168.50.0/24`.

The JSON sits inside a YAML string, so the single quotes around it matter. A missing quote or a trailing comma makes the JSON invalid, and the pod cannot start.

## Where the plugin looks for the definition

A definition belongs to a namespace. When a pod names an attachment without a namespace, Multus looks for the object in the namespace of the pod. A pod in `outpost` that names `side-net` does not find the object in `starfleet`.

To use a definition from another namespace, write the namespace in front of the name, for example `starfleet/side-net`. Cluster administrators can switch off this cross-namespace use in the Multus configuration, so the form works only where the cluster allows it.

## The networks annotation

The annotation key is `k8s.v1.cni.cncf.io/networks`. It is read when the pod sandbox is created. There are two forms.

The text form is a comma-separated list. Each item is a definition name with two optional parts:

- `side-net` selects the definition `side-net` in the namespace of the pod.
- `starfleet/side-net` adds the namespace in front of the name.
- `side-net@storage0` adds `@` and the name of the interface inside the pod.
- Items are separated by commas, so `side-net,other-net` attaches two networks.

The JSON form is a list of objects:

```yaml
k8s.v1.cni.cncf.io/networks: '[{"name": "side-net", "namespace": "starfleet", "interface": "storage0"}]'
```

Each object has a `name` and these optional keys:

- `namespace` is the namespace of the definition, the same as the `namespace/` prefix of the text form.
- `interface` is the interface name inside the pod, the same as the `@` suffix.
- `ips` is a list of addresses with prefix length, such as `["192.168.100.20/24"]`, for this pod only.
- `mac` is a MAC address for this pod only.
- `default-route` is a list of gateway addresses. It asks Multus to send the default route of the pod over this attachment instead of `eth0`. Use it only when you want to change the route of the pod on purpose.

`ips` and `mac` work only when the plugins in the definition accept them. The part **Secondary Plugins And Address Plans** shows how.

Without a chosen interface name, Multus names the interfaces `net1`, `net2` and so on, in the order of the list. The name `eth0` belongs to the default network. Naming the interface makes scripts inside the pod easier to read.

## The status that Multus writes back

After the pod starts, Multus writes a second annotation on the pod: `k8s.v1.cni.cncf.io/network-status`. Its value is a JSON list with one entry for each network, including the default one. Each entry has these keys:

- `name` is the network. For an additional network it includes the namespace of the definition.
- `interface` is the interface name inside the pod, such as `eth0`, `net1` or the name from the annotation.
- `ips` is the list of addresses that the plugin returned.
- `mac` is the MAC address of the interface.
- `default` is `true` on the entry whose network holds the default route, normally the cluster network.
- `dns` holds DNS settings, when the plugin returned any.

The status lets you check from outside the pod which network got which address. Match an entry by its `interface` rather than by its `name`, because the name of the default network depends on the cluster network plugin.

## Try it on the playground

Read the definition and the annotation of the pod `tender`:

```sh
kubectl -n starfleet get net-attach-def side-net -o yaml
kubectl -n starfleet get pod tender -o jsonpath='{.metadata.annotations}'
```

Print the interfaces inside the pod. The `ip` command comes from the busybox tools in the image:

```sh
kubectl -n starfleet exec tender -- ip -4 addr
```

Find `eth0` with an address from `10.244.0.0/16` and `net1` with an address from `192.168.50.0/24`. Then read the status annotation:

```sh
kubectl -n starfleet get pod tender -o jsonpath="{.metadata.annotations['k8s\.v1\.cni\.cncf\.io/network-status']}"
```

Create your own definition and a pod. This example uses a second bridge named `lab0` and the range `192.168.55.0/24`. Save the definition as `networkattachmentdefinition-lab-net.yaml`:

```yaml
apiVersion: k8s.cni.cncf.io/v1
kind: NetworkAttachmentDefinition
metadata:
  name: lab-net
  namespace: starfleet
spec:
  config: '{"cniVersion": "1.0.0", "name": "lab-net", "type": "bridge", "bridge": "lab0", "ipam": {"type": "host-local", "subnet": "192.168.55.0/24"}}'
```

Save the pod as `pod-tender-two.yaml`:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: tender-two
  namespace: starfleet
  annotations:
    k8s.v1.cni.cncf.io/networks: lab-net@storage0
spec:
  containers:
  - name: client
    image: curlimages/curl:8.22.0
    command: ["sh", "-c", "while true; do sleep 30; done"]
```

Apply both files in this order, because the definition must exist before the pod starts, then read the new interface:

```sh
kubectl apply -f networkattachmentdefinition-lab-net.yaml
kubectl apply -f pod-tender-two.yaml
kubectl -n starfleet wait --for=condition=Ready pod/tender-two --timeout=120s
kubectl -n starfleet exec tender-two -- ip -4 addr show dev storage0
```

The interface is named `storage0` because the annotation asked for that name.

## A limit of host-local on extra networks

The `host-local` plugin keeps its state in files on each node. Two nodes that use the same range do not know about each other, so they can give the same address to two pods. This is harmless for a bridge that never leaves the node. If pods on different nodes must share one additional range, give each node its own part of the range, set the addresses yourself with `static` IPAM, or use an IPAM plugin that keeps its state in the cluster. The next part compares these choices.

## Common pitfalls

> [!WARNING]
> - **Editing the annotation of a running pod.** Multus reads it only when it builds the pod sandbox. Delete the pod and create it again.
> - **Creating the pod before the definition.** The definition must exist, in the namespace that the annotation selects, before the pod starts.
> - **Breaking the JSON.** `spec.config` is a plain string to the API server. A trailing comma or a missing quote is accepted, and the pod then stays in `ContainerCreating`.
> - **Using `ips` or `mac` without the matching capability.** The keys are ignored unless a plugin in the definition accepts them.
