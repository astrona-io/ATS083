# Multi-interface Capstone — Solution

This capstone joins a repair and a new build. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

```sh
kubectl -n starfleet-083-050-cap get pods,network-attachment-definitions
kubectl -n starfleet-083-050-cap describe pod relay
kubectl -n starfleet-083-050-cap get pod relay -o jsonpath="{.metadata.annotations['k8s\.v1\.cni\.cncf\.io/networks']}{'\n'}"
kubectl -n outpost-083-050-cap get all
```

The events of `relay` show that Multus cannot find a network called `uplink`. The annotation asks for `uplink`, but the definition is called `uplink-net`.

## Step 2: recreate relay with the right name (check `relay-attached`)

Multus reads the annotation only when it builds the pod's network, so create `relay` again. Save this as `pod-relay.yaml`:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: relay
  namespace: starfleet-083-050-cap
  annotations:
    k8s.v1.cni.cncf.io/networks: uplink-net
spec:
  containers:
  - name: client
    image: curlimages/curl:8.22.0
    command: ["sh", "-c", "while true; do sleep 30; done"]
```

```sh
kubectl -n starfleet-083-050-cap delete pod relay
kubectl apply -f pod-relay.yaml
```

## Step 3: create the ipvlan network (check `backend-net-defined`)

The `ipvlan` plugin creates an interface on top of the node's `eth0`, like `macvlan`, but every ipvlan interface shares the MAC address of `eth0`. Mode `l2` is the default and switches frames between the interfaces on the same master.

Save this as `networkattachmentdefinition-backend-net.yaml`:

```yaml
apiVersion: k8s.cni.cncf.io/v1
kind: NetworkAttachmentDefinition
metadata:
  name: backend-net
  namespace: outpost-083-050-cap
spec:
  config: '{"cniVersion": "1.0.0", "name": "backend-net", "type": "ipvlan", "master": "eth0", "mode": "l2", "ipam": {"type": "host-local", "subnet": "192.168.90.0/24"}}'
```

```sh
kubectl apply -f networkattachmentdefinition-backend-net.yaml
```

## Step 4: create gateway (check `gateway-attached`)

Save this as `pod-gateway.yaml`:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: gateway
  namespace: outpost-083-050-cap
  annotations:
    k8s.v1.cni.cncf.io/networks: backend-net@back0
spec:
  containers:
  - name: client
    image: curlimages/curl:8.22.0
    command: ["sh", "-c", "while true; do sleep 30; done"]
```

```sh
kubectl apply -f pod-gateway.yaml
```

## Step 5: test the result

```sh
kubectl -n starfleet-083-050-cap wait --for=condition=Ready pod/relay --timeout=180s
kubectl -n outpost-083-050-cap wait --for=condition=Ready pod/gateway --timeout=180s
kubectl -n starfleet-083-050-cap exec relay -- ip -4 addr show dev net1
kubectl -n outpost-083-050-cap exec gateway -- ip -4 addr show dev back0
kubectl -n starfleet-083-050-cap exec shuttle -- curl -s -o /dev/null -w '%{http_code}\n' http://probe:9898/healthz
```

`net1` of `relay` holds an address from `192.168.80.0/24`, `back0` of `gateway` an address from `192.168.90.0/24`, and the last command prints `200`.

## Step 6: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Renaming `uplink-net` to `uplink` would start `relay`, but the task keeps `uplink-net` unchanged. Fix the pod, not the network.
>
> An ipvlan interface cannot talk to its own master interface, so a pod on `back0` cannot reach the node through `eth0` of that node. That is not a fault in this lab.
>
> `backend-net` must live in `outpost-083-050-cap`, the namespace of `gateway`. A definition in another namespace is found only with the `namespace/name` form.
