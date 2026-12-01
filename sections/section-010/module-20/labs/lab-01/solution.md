# Install Flannel On A Cluster Without A Network Plugin — Solution

You solve this lab with one manifest from the flannel release and two pods. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

Check the nodes, the pods that wait for a network and the CNI files on the nodes:

```sh
kubectl get nodes -o wide
kubectl -n kube-system get pods -o wide
kubectl describe node | grep -i -A3 'Ready'
```

Both nodes are `NotReady`. The kubelet reports that the container runtime network is not ready, because the container runtime (containerd) found no network configuration in `/etc/cni/net.d`. The CoreDNS pods stay `Pending`, because the scheduler places no ordinary pod on a node that is not ready.

## Step 2: install flannel (check `flannel-running`)

The release manifest creates the namespace `kube-flannel`, the ServiceAccount and RBAC rules, the ConfigMap `kube-flannel-cfg` and the DaemonSet `kube-flannel-ds`. The DaemonSet uses `hostNetwork: true` and tolerates every `NoSchedule` taint, so its pods start on nodes that have no pod network yet.

```sh
kubectl apply -f https://github.com/flannel-io/flannel/releases/download/v0.28.10/kube-flannel.yml
kubectl -n kube-flannel rollout status daemonset/kube-flannel-ds --timeout=300s
```

On each node, the init container `install-cni-plugin` copies the `flannel` binary to `/opt/cni/bin`, and the init container `install-cni` writes `/etc/cni/net.d/10-flannel.conflist` from the ConfigMap. The main container `kube-flannel` reads the pod range of its node and writes `/run/flannel/subnet.env`.

Check that flannel uses the pod network of the cluster:

```sh
kubectl -n kube-flannel get configmap kube-flannel-cfg -o jsonpath='{.data.net-conf\.json}{"\n"}'
kubectl get nodes -o custom-columns=NAME:.metadata.name,POD_CIDR:.spec.podCIDR
```

The `Network` value must be `10.244.0.0/16`, and each node's pod range must sit inside it.

## Step 3: wait for the nodes (check `nodes-ready`)

containerd watches `/etc/cni/net.d`. When `10-flannel.conflist` appears, it reports the network as ready, and the kubelet sets the node condition `Ready`:

```sh
kubectl wait --for=condition=Ready nodes --all --timeout=180s
```

## Step 4: wait for CoreDNS (check `coredns-available`)

Now the scheduler places the CoreDNS pods, and the flannel plugin gives each one an address:

```sh
kubectl -n kube-system rollout status deployment/coredns --timeout=300s
```

## Step 5: run a pod on each node (check `cross-node-traffic`)

`spec.nodeName` binds a pod to one node without the scheduler, so you can put one pod on each side of the VXLAN (Virtual Extensible LAN) tunnel that flannel builds between the nodes. Get the node names first:

```sh
kubectl get nodes -l node-role.kubernetes.io/control-plane -o jsonpath='{.items[0].metadata.name}{"\n"}'
kubectl get nodes -l '!node-role.kubernetes.io/control-plane' -o jsonpath='{.items[0].metadata.name}{"\n"}'
```

Save this as `pods-probe-shuttle.yaml`, with the first name in place of `<CONTROL_PLANE_NODE>` and the second in place of `<WORKER_NODE>`:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: probe
  namespace: starfleet-083-010-02-01
  labels:
    app: probe
spec:
  nodeName: <CONTROL_PLANE_NODE>
  containers:
  - name: probe
    image: ghcr.io/stefanprodan/podinfo:6.15.0
    ports:
    - containerPort: 9898
---
apiVersion: v1
kind: Pod
metadata:
  name: shuttle
  namespace: starfleet-083-010-02-01
  labels:
    app: shuttle
spec:
  nodeName: <WORKER_NODE>
  containers:
  - name: client
    image: curlimages/curl:8.22.0
    command: ["sh", "-c", "while true; do sleep 30; done"]
```

Apply it:

```sh
kubectl apply -f pods-probe-shuttle.yaml
```

Then check the result:

```sh
kubectl -n starfleet-083-010-02-01 wait --for=condition=Ready pod/probe pod/shuttle --timeout=180s
kubectl -n starfleet-083-010-02-01 get pods -o wide
```

Each pod must show an address from `10.244.0.0/16`, and the two addresses come from the two different node ranges.

## Step 6: test pod-to-pod traffic across the nodes

Send a request from `shuttle` to the address of `probe`. The packet leaves the worker node through the `flannel.1` VXLAN interface and arrives at the control-plane node:

```sh
PROBE_IP=$(kubectl -n starfleet-083-010-02-01 get pod probe -o jsonpath='{.status.podIP}')
kubectl -n starfleet-083-010-02-01 exec shuttle -- curl -s -o /dev/null -w '%{http_code}\n' --max-time 5 http://$PROBE_IP:9898/healthz
```

The command must print `200`.

## Step 7: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not change `Network` in `net-conf.json`. It must match the pod network of the cluster (`10.244.0.0/16`); a different value gives pods addresses that the nodes' pod ranges do not contain.
>
> Do not install a second network plugin or remove the reference plugins from `/opt/cni/bin`. The flannel configuration calls `bridge`, `host-local` and `portmap` from there.
>
> Do not create `shuttle` without a long-running command. The curl image exits at once, and the pod would never stay `Running`.
