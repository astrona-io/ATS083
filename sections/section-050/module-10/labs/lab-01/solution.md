# Attach A Second Interface To A Pod — Solution

You solve this lab with one NetworkAttachmentDefinition and one pod. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

Check that Multus runs on both nodes, that its custom resource exists, and that the namespace is empty:

```sh
kubectl -n kube-system get daemonset kube-multus-ds
kubectl get crd network-attachment-definitions.k8s.cni.cncf.io
kubectl -n starfleet-083-050-01-01 get network-attachment-definitions,pods
```

The DaemonSet has one ready pod on each node, and the namespace has no objects yet.

## Step 2: describe the network (check `side-net-defined`)

A NetworkAttachmentDefinition holds a CNI configuration as a JSON string in `spec.config`. Multus passes that JSON to the plugin named in `type`. Here the `bridge` plugin creates the Linux bridge `side0` on the node, and the `host-local` IPAM plugin hands out addresses only between `rangeStart` and `rangeEnd`.

Save this as `networkattachmentdefinition-side-net.yaml`:

```yaml
apiVersion: k8s.cni.cncf.io/v1
kind: NetworkAttachmentDefinition
metadata:
  name: side-net
  namespace: starfleet-083-050-01-01
spec:
  config: '{"cniVersion": "1.0.0", "name": "side-net", "type": "bridge", "bridge": "side0", "ipam": {"type": "host-local", "subnet": "192.168.50.0/24", "rangeStart": "192.168.50.10", "rangeEnd": "192.168.50.50"}}'
```

Apply it:

```sh
kubectl apply -f networkattachmentdefinition-side-net.yaml
```

## Step 3: create the pod with the annotation (check `tender-attached`)

The pod asks for the network with the annotation `k8s.v1.cni.cncf.io/networks`. The text form `side-net@data0` means "the definition `side-net` in the pod's own namespace, with the interface name `data0`". Without `@data0`, Multus would call the interface `net1`.

Save this as `pod-tender.yaml`:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: tender
  namespace: starfleet-083-050-01-01
  annotations:
    k8s.v1.cni.cncf.io/networks: side-net@data0
spec:
  containers:
  - name: client
    image: curlimages/curl:8.22.0
    command: ["sh", "-c", "while true; do sleep 30; done"]
```

Apply it and wait until the pod is ready:

```sh
kubectl apply -f pod-tender.yaml
kubectl -n starfleet-083-050-01-01 wait --for=condition=Ready pod/tender --timeout=180s
```

## Step 4: check both interfaces (check `data0-address`)

Multus called flannel first for `eth0` and then the `bridge` plugin for `data0`. List the IPv4 addresses inside the pod:

```sh
kubectl -n starfleet-083-050-01-01 exec tender -- ip -4 addr show dev eth0
kubectl -n starfleet-083-050-01-01 exec tender -- ip -4 addr show dev data0
```

`eth0` must show an address from `10.244.0.0/16`, and `data0` an address from `192.168.50.10` to `192.168.50.50`. Then read the status that Multus wrote back on the pod:

```sh
kubectl -n starfleet-083-050-01-01 get pod tender -o jsonpath="{.metadata.annotations['k8s\.v1\.cni\.cncf\.io/network-status']}"
```

The JSON list has one entry for the default network and one entry with `"interface": "data0"` and the same address.

## Step 5: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Multus reads the annotation only when it builds the pod's network. If you create `tender` first, or with a wrong annotation, editing the annotation later changes nothing: delete the pod and create it again.
>
> Keep the JSON in `spec.config` valid. A trailing comma or a missing quote is accepted by the API server, but the pod then stays in `ContainerCreating`.
>
> `host-local` needs `subnet`; `rangeStart` and `rangeEnd` only narrow it. An address outside `192.168.50.10` to `192.168.50.50` fails the check even when it is inside the subnet.
