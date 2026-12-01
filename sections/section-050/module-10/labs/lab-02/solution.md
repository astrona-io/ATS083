# Give Pods Static Addresses On A macvlan Network — Solution

You solve this lab with one NetworkAttachmentDefinition and two pods. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

Check that Multus runs and that the plugins you need are on a node. `kubectl debug node` starts a pod on the node with the node's root file system under `/host`:

```sh
kubectl -n kube-system get daemonset kube-multus-ds
kubectl get nodes
kubectl debug node/<NODE> -it --image=busybox:1.37.0 -- ls /host/opt/cni/bin
```

Replace `<NODE>` with a name from `kubectl get nodes`. The list has `macvlan`, `static` and `tuning`. Remove the debug pod afterwards with `kubectl delete pod <name>` in the `default` namespace.

## Step 2: describe the network (check `static-net-defined`)

The `macvlan` plugin creates a new interface with its own MAC address on top of a host interface, the master. Here the master is the node's `eth0`. The `static` IPAM plugin gives the address that it is told to give. With `"capabilities": {"ips": true}`, the plugin accepts the addresses that Multus passes from the pod annotation, so the definition itself holds no address.

A MAC address from the annotation needs a plugin that sets it. The `tuning` plugin changes an existing interface, and with `"capabilities": {"mac": true}` it applies the MAC from the annotation. Because `tuning` works on the interface that `macvlan` created, both must sit in one configuration list, with `plugins` in this order.

Save this as `networkattachmentdefinition-static-net.yaml`:

```yaml
apiVersion: k8s.cni.cncf.io/v1
kind: NetworkAttachmentDefinition
metadata:
  name: static-net
  namespace: starfleet-083-050-01-02
spec:
  config: '{"cniVersion": "1.0.0", "name": "static-net", "plugins": [{"type": "macvlan", "master": "eth0", "mode": "bridge", "capabilities": {"ips": true}, "ipam": {"type": "static"}}, {"type": "tuning", "capabilities": {"mac": true}}]}'
```

Apply it:

```sh
kubectl apply -f networkattachmentdefinition-static-net.yaml
```

## Step 3: create beacon with a fixed address (check `beacon-address`)

The text form of the annotation cannot carry an address. Use the JSON form: a list of objects, each with `name` and, here, `ips`. With no `interface` key, Multus names the interface `net1`.

Save this as `pod-beacon.yaml`:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: beacon
  namespace: starfleet-083-050-01-02
  annotations:
    k8s.v1.cni.cncf.io/networks: '[{"name": "static-net", "ips": ["192.168.100.20/24"]}]'
spec:
  containers:
  - name: client
    image: curlimages/curl:8.22.0
    command: ["sh", "-c", "while true; do sleep 30; done"]
```

Apply it:

```sh
kubectl apply -f pod-beacon.yaml
```

## Step 4: create marker with an address and a MAC (check `marker-mac`)

The `mac` key in the same JSON object asks for the MAC address. Use a locally administered address (second hex digit `2`, `6`, `A` or `E`), as `02:00:00:00:01:21` is.

Save this as `pod-marker.yaml`:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: marker
  namespace: starfleet-083-050-01-02
  annotations:
    k8s.v1.cni.cncf.io/networks: '[{"name": "static-net", "ips": ["192.168.100.21/24"], "mac": "02:00:00:00:01:21"}]'
spec:
  containers:
  - name: client
    image: curlimages/curl:8.22.0
    command: ["sh", "-c", "while true; do sleep 30; done"]
```

Apply it and wait for both pods:

```sh
kubectl apply -f pod-marker.yaml
kubectl -n starfleet-083-050-01-02 wait --for=condition=Ready pod/beacon pod/marker --timeout=180s
```

## Step 5: test the result

Read the address of `net1` in each pod and the MAC address of `marker`:

```sh
kubectl -n starfleet-083-050-01-02 exec beacon -- ip -4 addr show dev net1
kubectl -n starfleet-083-050-01-02 exec marker -- ip -4 addr show dev net1
kubectl -n starfleet-083-050-01-02 exec marker -- cat /sys/class/net/net1/address
```

`beacon` must show `192.168.100.20/24`, `marker` must show `192.168.100.21/24`, and the last command must print `02:00:00:00:01:21`. `eth0` in both pods keeps its flannel address from `10.244.0.0/16`.

## Step 6: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Without `"capabilities": {"ips": true}` on the `macvlan` plugin, Multus does not pass the annotation's `ips` to the `static` plugin, and the pod gets no address on `net1`. The same goes for `"mac": true` on `tuning`.
>
> A single plugin configuration cannot hold `tuning`. Put both plugins in a `plugins` list, `macvlan` first.
>
> Multus reads the annotation only when it builds the pod's network. To change an address, delete the pod and create it again.
