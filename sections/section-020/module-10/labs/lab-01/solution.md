# Pin Pods To Node Pod Ranges — Solution

You solve this lab with two pods and one ConfigMap. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: read the node ranges

The node IPAM controller wrote one range into each Node object. Print the names, the roles and the ranges:

```sh
kubectl get nodes -o custom-columns=NAME:.metadata.name,POD_CIDR:.spec.podCIDR
kubectl get nodes -l node-role.kubernetes.io/control-plane
```

The first command shows one `/24` block per node. The second shows which node is the control plane. The other node is the worker.

## Step 2: run a pod on the worker (check `worker-pod`)

A node affinity rule that requires the control-plane label to be absent places the pod on the worker, whatever its name. Save this as `pod-relay-worker.yaml`:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: relay-worker
  namespace: starfleet-083-020-01-01
  labels:
    app: relay
spec:
  affinity:
    nodeAffinity:
      requiredDuringSchedulingIgnoredDuringExecution:
        nodeSelectorTerms:
        - matchExpressions:
          - key: node-role.kubernetes.io/control-plane
            operator: DoesNotExist
  containers:
  - name: podinfo
    image: ghcr.io/stefanprodan/podinfo:6.15.0
    ports:
    - containerPort: 9898
```

Apply it:

```sh
kubectl apply -f pod-relay-worker.yaml
```

## Step 3: run a pod on the control plane (check `control-plane-pod`)

The control-plane node carries the taint `node-role.kubernetes.io/control-plane:NoSchedule`, so the pod needs a matching toleration as well as a node selector. Save this as `pod-relay-cp.yaml`:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: relay-cp
  namespace: starfleet-083-020-01-01
  labels:
    app: relay
spec:
  nodeSelector:
    node-role.kubernetes.io/control-plane: ""
  tolerations:
  - key: node-role.kubernetes.io/control-plane
    operator: Exists
    effect: NoSchedule
  containers:
  - name: podinfo
    image: ghcr.io/stefanprodan/podinfo:6.15.0
    ports:
    - containerPort: 9898
```

Apply it:

```sh
kubectl apply -f pod-relay-cp.yaml
```

## Step 4: compare the pod addresses with the ranges

Wait until both pods are ready, then show their nodes and addresses:

```sh
kubectl -n starfleet-083-020-01-01 wait --for=condition=Ready pod/relay-worker pod/relay-cp --timeout=180s
kubectl -n starfleet-083-020-01-01 get pods -o wide
```

Each address lies inside the range of the node in its row. If an address were outside, the network plugin would be reading a wrong range.

## Step 5: record the ranges (check `node-ranges`)

Create the ConfigMap with one `--from-literal` per node. Replace the node names and ranges with the values from step 1:

```sh
kubectl -n starfleet-083-020-01-01 create configmap node-ranges \
  --from-literal=<control-plane-node>=<its podCIDR> \
  --from-literal=<worker-node>=<its podCIDR>
```

Check the result with `kubectl -n starfleet-083-020-01-01 get configmap node-ranges -o yaml`.

## Step 6: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not set `hostNetwork: true` on the pods. A host-network pod shows the node address and takes nothing from the pod range.
>
> Do not remove the control-plane taint from the node to place `relay-cp`. Add a toleration to the pod instead; the task forbids changes to Node objects.
>
> Do not copy the range from the internal address of a node. `spec.podCIDR` and `status.addresses` belong to different networks.
