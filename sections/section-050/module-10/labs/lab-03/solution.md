# Attach A Pod To An ipvlan Network — Solution

You solve this lab with one NetworkAttachmentDefinition, one pod and one ConfigMap. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

Check that Multus runs on both nodes, that its custom resource exists, and that the namespace is empty:

```sh
kubectl -n kube-system get daemonset kube-multus-ds
kubectl get crd network-attachment-definitions.k8s.cni.cncf.io
kubectl -n starfleet-083-050-01-03 get network-attachment-definitions,pods,configmaps
```

The DaemonSet has one ready pod on each node. The namespace holds only the ConfigMap `kube-root-ca.crt`, which Kubernetes creates in every namespace.

## Step 2: describe the ipvlan network (check `backend-net-defined`)

The `ipvlan` plugin creates a child interface on top of a master interface of the node and moves it into the pod. Every ipvlan interface uses the MAC address of its master, so the network behind `eth0` learns no new MAC address. In mode `l2` the child interfaces work at layer 2, like hosts on the same switch. The `host-local` IPAM plugin hands out the addresses.

Save this as `networkattachmentdefinition-backend-net.yaml`:

```yaml
apiVersion: k8s.cni.cncf.io/v1
kind: NetworkAttachmentDefinition
metadata:
  name: backend-net
  namespace: starfleet-083-050-01-03
spec:
  config: '{"cniVersion": "1.0.0", "name": "backend-net", "type": "ipvlan", "master": "eth0", "mode": "l2", "ipam": {"type": "host-local", "subnet": "192.168.90.0/24"}}'
```

Apply it:

```sh
kubectl apply -f networkattachmentdefinition-backend-net.yaml
```

## Step 3: create the pod (check `gateway-attached`)

The annotation `k8s.v1.cni.cncf.io/networks: backend-net@back0` asks Multus for the definition `backend-net` in the pod's own namespace, with the interface name `back0`. Multus calls flannel for `eth0` first and then the `ipvlan` plugin for `back0`.

Save this as `pod-gateway.yaml`:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: gateway
  namespace: starfleet-083-050-01-03
  annotations:
    k8s.v1.cni.cncf.io/networks: backend-net@back0
spec:
  containers:
  - name: client
    image: curlimages/curl:8.22.0
    command: ["sh", "-c", "while true; do sleep 30; done"]
```

Apply it:

```sh
kubectl apply -f pod-gateway.yaml
```

Then check the result:

```sh
kubectl -n starfleet-083-050-01-03 wait --for=condition=Ready pod/gateway --timeout=180s
kubectl -n starfleet-083-050-01-03 exec gateway -- ip -4 addr show dev eth0
kubectl -n starfleet-083-050-01-03 exec gateway -- ip -4 addr show dev back0
```

`eth0` shows an address from `10.244.0.0/16`, and `back0` an address from `192.168.90.0/24`.

## Step 4: record both MAC addresses (check `mac-recorded`)

Read the MAC address of `back0` inside the pod, and the node that runs the pod:

```sh
kubectl -n starfleet-083-050-01-03 exec gateway -- cat /sys/class/net/back0/address
kubectl -n starfleet-083-050-01-03 get pod gateway -o jsonpath='{.spec.nodeName}{"\n"}'
```

A node debug pod runs in the network namespace of the node, so it sees the node's `eth0`. Start one on that node, with `<NODE_NAME>` set to the node name from the last command:

```sh
kubectl debug node/<NODE_NAME> -it --image=curlimages/curl:8.22.0 -- sh
```

In the debug shell, print the MAC address of `eth0`, then leave with `exit`:

```sh
cat /sys/class/net/eth0/address
```

The two MAC addresses are the same, because ipvlan gives every child interface the MAC address of its master. Create the ConfigMap with both values:

```sh
kubectl -n starfleet-083-050-01-03 create configmap ipvlan-check --from-literal=back0-mac=<BACK0_MAC> --from-literal=node-mac=<NODE_MAC>
```

Remove the debug pod that `kubectl debug` left in the `default` namespace:

```sh
kubectl get pods -n default
kubectl delete pod -n default <NODE_DEBUGGER_POD>
```

## Step 5: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Multus reads the annotation only when it builds the pod's network. If you create `gateway` before `backend-net`, or with a wrong annotation, the pod stays in `ContainerCreating` or gets no `back0`: delete the pod and create it again.
>
> `macvlan` gives each child interface its own MAC address. With `"type": "macvlan"` the pod may run, but the definition fails the check, and the two MAC addresses differ.
>
> The MAC address of `eth0` inside the pod belongs to the flannel `veth` pair, not to the node. Read `node-mac` on the node, from a node debug pod.
