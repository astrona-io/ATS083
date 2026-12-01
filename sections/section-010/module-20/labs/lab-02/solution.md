# Add The Bandwidth Plugin To The Flannel Chain — Solution

You solve this lab by changing one ConfigMap, restarting one DaemonSet and creating one pod. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

Read the chain that flannel installs, and check that the `bandwidth` binary is on the nodes:

```sh
kubectl -n kube-flannel get configmap kube-flannel-cfg -o jsonpath='{.data.cni-conf\.json}{"\n"}'
kubectl -n kube-flannel get daemonset kube-flannel-ds -o jsonpath='{.spec.template.spec.initContainers[*].args}{"\n"}'
kubectl -n kube-system get daemonset cni-plugins
```

The list has two plugins, `flannel` and `portmap`. The init container `install-cni` runs `cp -f /etc/kube-flannel/cni-conf.json /etc/cni/net.d/10-flannel.conflist`, so the node file is a copy of the ConfigMap key, made each time a flannel pod starts.

## Step 2: add bandwidth to the chain (check `configmap-chain`)

The container runtime calls the plugins of a list in order on ADD. Each plugin after the first gets the result of the plugin before it as `prevResult`. The `bandwidth` plugin needs that result to find the host side of the pod's network interface, so it comes after `flannel`. Its `capabilities` entry tells the runtime to pass the pod's bandwidth limits in `runtimeConfig.bandwidth`.

Save this as `configmap-kube-flannel-cfg.yaml`. It keeps both keys and the labels of the ConfigMap, and adds one plugin:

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

## Step 3: write the new list on both nodes (check `node-conflist`)

The ConfigMap change alone does not reach the nodes: `install-cni` copies the file only when a flannel pod starts. Restart the DaemonSet so each node gets a new flannel pod:

```sh
kubectl -n kube-flannel rollout restart daemonset/kube-flannel-ds
kubectl -n kube-flannel rollout status daemonset/kube-flannel-ds --timeout=300s
```

Then check the file on each node. The `kubectl debug node/...` pod mounts the node's root file system at `/host`:

```sh
for node in $(kubectl get nodes -o jsonpath='{.items[*].metadata.name}'); do
  kubectl debug node/$node -it --image=busybox:1.37.0 -- cat /host/etc/cni/net.d/10-flannel.conflist
done
```

Both files must list `flannel`, `portmap` and `bandwidth`. Running pods keep their network; the new list applies to pods created from now on. `kubectl debug` leaves one finished pod per node behind; you can delete those pods.

## Step 4: run a pod with bandwidth limits (check `limited-pod`)

The kubelet does not apply the annotations itself. containerd reads `kubernetes.io/ingress-bandwidth` and `kubernetes.io/egress-bandwidth` from the pod and passes them to the chain as the `bandwidth` capability. `10M` means 10 megabits per second.

Save this as `pod-tender.yaml`:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: tender
  namespace: starfleet-083-010-02-02
  labels:
    app: tender
  annotations:
    kubernetes.io/ingress-bandwidth: 10M
    kubernetes.io/egress-bandwidth: 10M
spec:
  containers:
  - name: client
    image: curlimages/curl:8.22.0
    command: ["sh", "-c", "while true; do sleep 30; done"]
```

Apply it:

```sh
kubectl apply -f pod-tender.yaml
```

Then check the result:

```sh
kubectl -n starfleet-083-010-02-02 wait --for=condition=Ready pod/tender --timeout=180s
kubectl -n starfleet-083-010-02-02 get pod tender -o wide
```

## Step 5: find the queue on the node (check `traffic-shaped`)

The `bandwidth` plugin puts a token bucket filter (`tbf`) queue discipline on the host side of the pod's interface for traffic into the pod. For traffic out of the pod, it creates an extra intermediate functional block (IFB) device and puts the second `tbf` queue there. A token bucket filter sends packets only as fast as the set rate allows. List the queues on the node that runs `tender`:

```sh
NODE=$(kubectl -n starfleet-083-010-02-02 get pod tender -o jsonpath='{.spec.nodeName}')
kubectl debug node/$NODE -it --image=busybox:1.37.0 -- chroot /host tc qdisc show
```

The output must contain lines with `tbf`. If it has none, `tender` started before the new list reached its node: delete the pod and apply `pod-tender.yaml` again.

## Step 6: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not put `bandwidth` first in the list. It needs `prevResult` from `flannel` to find the pod's interface, and the ADD of the pod fails without it.
>
> Do not forget the restart. The ConfigMap is only the source: `/etc/cni/net.d/10-flannel.conflist` changes only when `install-cni` runs again.
>
> Do not create `tender` before the restart has finished. A pod gets its network from the list that is on the node at the time of ADD, and an existing pod is not changed when the list changes.
