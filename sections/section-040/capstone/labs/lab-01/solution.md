# Repair Pod Connectivity End To End — Solution

You solve this lab with the ordered checks from both modules: first the Service and its endpoints, then the DNS settings of each client. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

```sh
kubectl -n starfleet-083-040-cap get pods -o wide --show-labels
kubectl -n starfleet-083-040-cap get service probe -o yaml
kubectl -n starfleet-083-040-cap get endpointslices -l kubernetes.io/service-name=probe
kubectl -n starfleet-083-040-cap get pods -o custom-columns=NAME:.metadata.name,POLICY:.spec.dnsPolicy,HOSTNET:.spec.hostNetwork
kubectl -n starfleet-083-040-cap exec shuttle -- cat /etc/resolv.conf
```

You find three faults. The Service selects `app: probe-v2`, so it has no endpoints. `shuttle` uses `dnsPolicy: "None"` with the nameserver 192.0.2.53, which nobody answers on. `beacon` uses the host network with `ClusterFirst`, which falls back to the resolver of the node.

## Step 2: fix the Service (check `probe-endpoints`)

```sh
kubectl -n starfleet-083-040-cap patch service probe --type merge -p '{"spec":{"selector":{"app":"probe"}}}'
kubectl -n starfleet-083-040-cap get endpointslices -l kubernetes.io/service-name=probe -o wide
```

Both pod addresses appear. The `targetPort` is already `http`, so leave it.

## Step 3: give shuttle the cluster DNS (check `shuttle-dns`)

The DNS fields cannot change on a running pod, so you delete it and create it again. Save this as `pod-shuttle.yaml`. It keeps the node placement and drops the custom `dnsConfig`:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: shuttle
  namespace: starfleet-083-040-cap
  labels:
    app: shuttle
spec:
  nodeSelector:
    node-role.kubernetes.io/control-plane: ""
  tolerations:
  - key: node-role.kubernetes.io/control-plane
    operator: Exists
    effect: NoSchedule
  dnsPolicy: ClusterFirst
  containers:
  - name: client
    image: curlimages/curl:8.22.0
    command: ["sh", "-c", "while true; do sleep 30; done"]
```

```sh
kubectl -n starfleet-083-040-cap delete pod shuttle
kubectl apply -f pod-shuttle.yaml
```

## Step 4: give beacon the cluster DNS on the host network (check `beacon-dns`)

Save this as `pod-beacon.yaml`:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: beacon
  namespace: starfleet-083-040-cap
  labels:
    app: beacon
spec:
  hostNetwork: true
  dnsPolicy: ClusterFirstWithHostNet
  containers:
  - name: client
    image: curlimages/curl:8.22.0
    command: ["sh", "-c", "while true; do sleep 30; done"]
```

```sh
kubectl -n starfleet-083-040-cap delete pod beacon
kubectl apply -f pod-beacon.yaml
```

## Step 5: test from every client (checks `shuttle-dns`, `beacon-dns` and `drifter-reaches-probe`)

```sh
kubectl -n starfleet-083-040-cap wait --for=condition=Ready pod/shuttle pod/beacon
kubectl -n starfleet-083-040-cap exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe:9898/
kubectl -n starfleet-083-040-cap exec beacon -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-083-040-cap.svc.cluster.local:9898/
kubectl -n outpost-083-040-cap exec drifter -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-083-040-cap.svc.cluster.local:9898/
```

Each prints `200`. `drifter` needed no change: it failed only because the Service had no endpoints.

## Step 6: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Fix the Service before you judge DNS. A name that resolves to a Service without endpoints still fails, and that looks like a DNS fault from the client.
>
> If you start from `kubectl get pod -o yaml`, remove `status`, `metadata.uid`, `metadata.resourceVersion` and `metadata.creationTimestamp` before you apply it. A create with a `resourceVersion` is rejected.
>
> Setting `dnsPolicy: ClusterFirst` but keeping `dnsConfig` merges the bad nameserver 192.0.2.53 into the resolver file. Remove the block.
>
> Do not drop `hostNetwork: true` from `beacon` to make DNS work. Use `ClusterFirstWithHostNet`.
