# Remove A Stale CNI Configuration From A Node — Solution

You solve this lab with two commands on the worker node and one wait. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

Find out why `shuttle` has no network. The events of the pod show the error that the kubelet got back from the container runtime:

```sh
kubectl -n starfleet-083-010-01-01 get pods -o wide
kubectl -n starfleet-083-010-01-01 describe pod shuttle
kubectl get nodes -o wide
```

`shuttle` stays in `ContainerCreating` on the worker node, and the newest event says the runtime could not set up the pod network because it did not find the plugin `calico`. Flannel never calls a plugin named `calico`, so the runtime must be reading another configuration file.

Open a shell on the worker node to look at the directory. `kubectl debug node/...` starts a pod on that node with the node's root file system mounted at `/host`, and `chroot /host` makes that file system the root of your shell:

```sh
WORKER=$(kubectl get nodes -l '!node-role.kubernetes.io/control-plane' -o jsonpath='{.items[0].metadata.name}')
kubectl debug node/$WORKER -it --image=busybox:1.37.0 -- chroot /host
```

Inside the node shell, list the directory and read both files:

```sh
ls -1 /etc/cni/net.d
cat /etc/cni/net.d/05-old-net.conflist
cat /etc/cni/net.d/10-flannel.conflist
```

The container runtime (containerd) reads the files that end in `.conf`, `.conflist` or `.json`, sorts them by name and uses the first one. `05-old-net.conflist` sorts before `10-flannel.conflist`, so every new pod on this node goes to the plugin `calico`.

## Step 2: move the stale file out of the directory (checks `worker-config` and `stale-config-kept`)

Do not delete the file: another administrator may need to know what was there. Moving it out of `/etc/cni/net.d` makes `10-flannel.conflist` the first file, and the copy in `/root/cni-backup` keeps the old content unchanged. Still in the node shell, run:

```sh
mkdir -p /root/cni-backup
mv /etc/cni/net.d/05-old-net.conflist /root/cni-backup/
ls -1 /etc/cni/net.d /root/cni-backup
```

`/etc/cni/net.d` must now list `10-flannel.conflist` first, and `/root/cni-backup` must list `05-old-net.conflist`. Leave the node shell with `exit`.

containerd watches the configuration directory, so it loads the flannel configuration again without a restart. Do not edit `10-flannel.conflist` by hand: the `install-cni` init container of the flannel DaemonSet writes it from the ConfigMap `kube-flannel-cfg`.

## Step 3: wait for shuttle (check `shuttle-running`)

The kubelet keeps trying to create the pod sandbox. Its next try uses `10-flannel.conflist`, so flannel gives `shuttle` an address from the worker node's pod range:

```sh
kubectl -n starfleet-083-010-01-01 wait --for=condition=Ready pod/shuttle --timeout=240s
kubectl -n starfleet-083-010-01-01 get pod shuttle -o wide
kubectl get node $WORKER -o jsonpath='{.spec.podCIDR}{"\n"}'
```

The pod address in the `IP` column must be inside the `podCIDR` printed by the last command.

## Step 4: test the path to the probe Service (check `probe-reached`)

The `probe` pod runs on the control-plane node, so this request leaves the worker node through the flannel VXLAN (Virtual Extensible LAN) tunnel. VXLAN wraps each pod packet in a UDP packet between the two nodes:

```sh
PROBE_IP=$(kubectl -n starfleet-083-010-01-01 get service probe -o jsonpath='{.spec.clusterIP}')
kubectl -n starfleet-083-010-01-01 exec shuttle -- curl -s -o /dev/null -w '%{http_code}\n' --max-time 5 http://$PROBE_IP:9898/readyz
```

The command must print `200`.

## Step 5: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not delete `05-old-net.conflist`. The task asks for an unchanged copy in `/root/cni-backup`, and the check compares the content.
>
> Do not rename the stale file to a name that still ends in `.conf`, `.conflist` or `.json` inside `/etc/cni/net.d`, for example `99-old-net.conflist`. The runtime would still read it, and the next wrong prefix would break the node again.
>
> Do not fix the node by editing `10-flannel.conflist` or the ConfigMap `kube-flannel-cfg`. The problem is the order of the files, not the flannel configuration.
