# Install And Configure The CNI Chain On A New Cluster — Solution

You solve this lab with the flannel release manifest, one ConfigMap change, one file removed from the worker node and one pod. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

Check the nodes and the pods that wait for a network:

```sh
kubectl get nodes -o wide
kubectl -n kube-system get pods -o wide
```

The control-plane node is `NotReady`. The worker node is `Ready`, because the container runtime (containerd) found a valid configuration file there, but the CoreDNS pods on it stay in `ContainerCreating`. Open a shell on the worker node to see why. `kubectl debug node/...` mounts the node's root file system at `/host`:

```sh
WORKER=$(kubectl get nodes -l '!node-role.kubernetes.io/control-plane' -o jsonpath='{.items[0].metadata.name}')
kubectl debug node/$WORKER -it --image=busybox:1.37.0 -- chroot /host
```

Inside the node shell, run `ls -1 /etc/cni/net.d` and `cat /etc/cni/net.d/05-old-net.conflist`. The file calls the plugin `calico`, and `/opt/cni/bin` has no such binary. Leave the shell open for Step 3.

## Step 2: install flannel (check `nodes-ready`, first half)

In a second terminal, apply the release manifest:

```sh
kubectl apply -f https://github.com/flannel-io/flannel/releases/download/v0.28.11/kube-flannel.yml
kubectl -n kube-flannel rollout status daemonset/kube-flannel-ds --timeout=300s
```

The init container `install-cni` of each flannel pod writes `/etc/cni/net.d/10-flannel.conflist` from the ConfigMap `kube-flannel-cfg`. The control-plane node turns `Ready` once that file exists.

## Step 3: remove the stale file on the worker node (check `worker-config`)

containerd sorts the configuration files by name and uses the first one, so `05-old-net.conflist` still wins over `10-flannel.conflist` on the worker node. In the node shell from Step 1, move it out of the directory and check what is left:

```sh
mkdir -p /root/cni-backup
mv /etc/cni/net.d/05-old-net.conflist /root/cni-backup/
ls -1 /etc/cni/net.d
```

The directory must list only `10-flannel.conflist`. Leave the node shell with `exit`.

## Step 4: add bandwidth to the chain (check `bandwidth-chain`)

The `bandwidth` plugin needs the result of `flannel` as `prevResult` to find the host side of the pod's interface, so it goes after `portmap`. Its `capabilities` entry tells containerd to pass the pod's bandwidth annotations to it in `runtimeConfig.bandwidth`.

Save this as `configmap-kube-flannel-cfg.yaml`:

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: kube-flannel-cfg
  namespace: kube-flannel
  labels:
    app: flannel
    k8s-app: flannel
    tier: node
data:
  cni-conf.json: |
    {
      "name": "cbr0",
      "cniVersion": "1.0.0",
      "plugins": [
        {
          "type": "flannel",
          "delegate": {
            "hairpinMode": true,
            "isDefaultGateway": true
          }
        },
        {
          "type": "portmap",
          "capabilities": {
            "portMappings": true
          }
        },
        {
          "type": "bandwidth",
          "capabilities": {
            "bandwidth": true
          }
        }
      ]
    }
  net-conf.json: |
    {
      "Network": "10.244.0.0/16",
      "EnableNFTables": false,
      "Backend": {
        "Type": "vxlan"
      }
    }
```

Apply it:

```sh
kubectl apply -f configmap-kube-flannel-cfg.yaml
```

`install-cni` copies the list only when a flannel pod starts, so restart the DaemonSet:

```sh
kubectl -n kube-flannel rollout restart daemonset/kube-flannel-ds
kubectl -n kube-flannel rollout status daemonset/kube-flannel-ds --timeout=300s
```

## Step 5: wait for both nodes (check `nodes-ready`)

```sh
kubectl wait --for=condition=Ready nodes --all --timeout=180s
kubectl -n kube-system rollout status deployment/coredns --timeout=300s
```

## Step 6: run probe with a bandwidth limit (check `probe-ready`)

`spec.nodeName` binds the pod to the worker node. Save this as `pod-probe.yaml`, with the worker node's name (`echo $WORKER`) in place of `<WORKER_NODE>`:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: probe
  namespace: starfleet-083-010-cap
  labels:
    app: probe
  annotations:
    kubernetes.io/ingress-bandwidth: 10M
spec:
  nodeName: <WORKER_NODE>
  containers:
  - name: probe
    image: ghcr.io/stefanprodan/podinfo:6.15.0
    ports:
    - containerPort: 9898
    readinessProbe:
      httpGet:
        path: /readyz
        port: 9898
```

Apply it:

```sh
kubectl apply -f pod-probe.yaml
```

Then check the result:

```sh
kubectl -n starfleet-083-010-cap wait --for=condition=Ready pod/probe --timeout=240s
kubectl -n starfleet-083-010-cap get pod probe -o wide
kubectl get node $WORKER -o jsonpath='{.spec.podCIDR}{"\n"}'
```

The pod address must be inside the worker node's `podCIDR`.

## Step 7: find the queue on the worker node

The `bandwidth` plugin puts a token bucket filter (`tbf`) queue on the host side of the pod's interface. A token bucket filter sends packets only as fast as the set rate allows:

```sh
kubectl debug node/$WORKER -it --image=busybox:1.37.0 -- chroot /host tc qdisc show
```

The output must contain a line with `tbf`. If it has none, `probe` started before the new list reached the worker node: delete the pod and apply `pod-probe.yaml` again.

## Step 8: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not stop after installing flannel. The worker node is `Ready` even with the stale file, because containerd only checks that it can load a configuration, not that the plugin binary exists.
>
> Do not skip the DaemonSet restart after the ConfigMap change. The nodes keep the old list until `install-cni` runs again.
>
> Do not create `probe` before the new list is on the worker node. A pod's network comes from the list on the node at the time of ADD.
