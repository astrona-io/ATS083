# Adding A Plugin To The Flannel Chain

Installing a network plugin is the first half of the job. The second half is configuring it: a cluster often needs one more step for each pod, such as a bandwidth limit, and that step is another plugin in the chain. This part adds the reference plugin `bandwidth` to the chain that flannel installs, rolls the change out to every node and proves that a pod gets the limit. The same steps work for any plugin you add to a chain that an installer owns.

## Where the chain lives

On a flannel cluster, the file `/etc/cni/net.d/10-flannel.conflist` on each node is a copy. The source is the key `cni-conf.json` in the ConfigMap `kube-flannel-cfg`, and the init container `install-cni` of the DaemonSet `kube-flannel-ds` makes the copy each time a flannel pod starts. Read the source first:

```sh
kubectl -n kube-flannel get configmap kube-flannel-cfg -o jsonpath='{.data.cni-conf\.json}'
```

The chain has two plugins, `flannel` and `portmap`. An edit of the node file by hand lasts only until the next flannel pod starts, and it reaches only one node. The ConfigMap is the only place to change the chain.

![Diagram: a ConfigMap change reaches the nodes only through install-cni when flannel restarts](images/chain-change-rollout.svg)

The drawing shows the path of a change. You edit the ConfigMap, a restart of the DaemonSet starts new flannel pods, `install-cni` in each pod writes the file on its node, and containerd uses the new file for the next pod it creates.

## What the bandwidth plugin needs

The `bandwidth` plugin limits the traffic rate of a pod with the Linux traffic control system (`tc`). It is a chained plugin: it does not create an interface, but reads the interfaces in `prevResult` to find the host side of the pod's virtual Ethernet (veth) pair. A veth pair is two connected virtual interfaces, one in the pod and one on the node. So `bandwidth` must come after `flannel` in the list.

The limits come from the pod. containerd reads two pod annotations, `kubernetes.io/ingress-bandwidth` and `kubernetes.io/egress-bandwidth`, and passes them as `runtimeConfig.bandwidth` to every plugin whose entry has the capability `{"bandwidth": true}`. Without that capability, the plugin gets no limits and does nothing.

## Change the ConfigMap

Write the whole ConfigMap to a file, with both keys and the labels from the flannel manifest. The flannel manifest was applied with `kubectl apply`, and a later `kubectl apply` removes the fields that the earlier one set and the new file leaves out. A file with only `cni-conf.json` would therefore drop `net-conf.json`.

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

Keep the network name `cbr0`. The `host-local` address manager stores the addresses it gave out under a directory with the network name, so a new name would make it start again with an empty record while old pods still hold their addresses.

## Roll the change out to the nodes

The kubelet updates a mounted ConfigMap inside a running pod after a short delay, but `install-cni` has already finished and does not run again. Restart the DaemonSet so that every node gets a new flannel pod:

```sh
kubectl -n kube-flannel rollout restart daemonset/kube-flannel-ds
kubectl -n kube-flannel rollout status daemonset/kube-flannel-ds --timeout=300s
```

The restart replaces one flannel pod at a time. Pods that already run keep their network, because the runtime calls the chain only on `ADD` and `DEL`. Now check the file on every node:

```sh
for node in $(kubectl get nodes -o jsonpath='{.items[*].metadata.name}'); do
  kubectl debug node/$node -it --image=busybox:1.37.0 -- cat /host/etc/cni/net.d/10-flannel.conflist
done
```

Each file must list `flannel`, `portmap` and `bandwidth`. Delete the `node-debugger` pods when you finish.

## Start a pod with limits

A pod asks for limits with the two annotations. The value uses the same units as Kubernetes resource quantities, so `10M` means 10 megabits per second. Save this as `pod-tender.yaml`:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: tender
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

Then look at the queues on the node that runs it. A queuing discipline (qdisc) is the rule set that the kernel uses to send the packets of one interface. The `bandwidth` plugin adds a token bucket filter (`tbf`) qdisc, which sends packets only as fast as the set rate. For ingress it sits on the host side of the veth pair. For egress, the plugin redirects the pod's traffic to an extra intermediate functional block (IFB) device and puts the second `tbf` there:

```sh
NODE=$(kubectl get pod tender -o jsonpath='{.spec.nodeName}')
kubectl debug node/$NODE -it --image=busybox:1.37.0 -- chroot /host tc qdisc show
```

The output lists the qdiscs of every interface on the node. Look for the lines with `tbf` and the rate you set. A pod without the annotations gets no `tbf` qdisc, even though the plugin is in its chain, because the plugin gets no limits for it.

You now know how to change a chain that an installer owns: edit the source, restart the installer, check every node, then start new pods. What you have not seen is a failure. If `bandwidth` were missing from `/opt/cni/bin`, every new pod would stay in `ContainerCreating` with an event that names the plugin, and the fix would be the binary, not the list.

## Common pitfalls

> [!WARNING]
> Do not edit `10-flannel.conflist` on a node by hand; the next flannel pod overwrites it, and the other node keeps the old list. Do not forget the restart after a ConfigMap change, and do not expect existing pods to get limits: only pods created after the new list is on their node do. Do not put `bandwidth` before `flannel`; it needs the interfaces in `prevResult`. Do not apply a ConfigMap file without `net-conf.json`, because flannel then fails to start on the restart.
