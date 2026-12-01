# Repair A Pod Interface From The Node — Solution

You solve this lab from a shell on the worker node, because the `shuttle` container has no right to change its own routes. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

Find the node of `shuttle` and the address of the Service, and try the request that fails:

```sh
kubectl -n starfleet-083-030-01-01 get pods -o wide
PROBE_IP=$(kubectl -n starfleet-083-030-01-01 get service probe -o jsonpath='{.spec.clusterIP}')
kubectl -n starfleet-083-030-01-01 exec shuttle -- ip route
kubectl -n starfleet-083-030-01-01 exec shuttle -- curl -s --max-time 5 "http://$PROBE_IP:9898/healthz"
```

`ip route` in the pod shows only the routes to the pod network, and no line that starts with `default`. The ClusterIP is not in the pod network, so the request fails at once with "Network is unreachable" (curl exit code 7).

Open a shell on the worker node. `kubectl debug node/...` starts a pod on that node that shares the node's process and network namespaces; the `sysadmin` profile makes it privileged, and `chroot /host` runs the node's own tools:

```sh
kubectl debug node/<WORKER_NODE> -it --profile=sysadmin --image=busybox:1.37.0 -- chroot /host bash
```

Replace `<WORKER_NODE>` with the `NODE` column of `shuttle`. Every command up to Step 5 runs in this node shell.

Inside the node shell, find the process of the `shuttle` container. `crictl` talks to the container runtime (containerd): `crictl pods` finds the pod sandbox, `crictl ps` the container in it, and `crictl inspect` prints the process ID (PID) of the container's first process:

```sh
POD_ID=$(crictl pods --name '^shuttle$' --namespace '^starfleet-083-030-01-01$' --state ready -q)
CONTAINER_ID=$(crictl ps --pod "$POD_ID" --name '^client$' -q)
PID=$(crictl inspect "$CONTAINER_ID" | jq -r .info.pid)
nsenter -t "$PID" -n ip route
nsenter -t "$PID" -n ip -o link show dev eth0
```

`nsenter -t "$PID" -n` runs the command in the network namespace of that process, with the full rights of the node. The second command shows `eth0@ifN` and the wrong `mtu 1280`.

## Step 2: add the default route (check `default-route`)

The pod's gateway is the address of the bridge `cni0` on the same node. Read it and add the route in the pod's namespace:

```sh
ip -4 addr show dev cni0
GATEWAY=$(ip -4 -o addr show dev cni0 | awk '{print $4}' | cut -d/ -f1)
nsenter -t "$PID" -n ip route replace default via "$GATEWAY" dev eth0
nsenter -t "$PID" -n ip route show default
```

The last command must print one line, `default via <GATEWAY> dev eth0`. `ip route replace` adds the route or replaces an existing default route, so you never end up with two.

## Step 3: set the MTU (check `pod-mtu`)

Flannel writes the MTU for pods on this node to `/run/flannel/subnet.env`. With the VXLAN backend it is the MTU of the node interface minus 50 bytes of VXLAN headers. Set `eth0` in the pod to that value:

```sh
grep FLANNEL_MTU /run/flannel/subnet.env
. /run/flannel/subnet.env
nsenter -t "$PID" -n ip link set dev eth0 mtu "$FLANNEL_MTU"
nsenter -t "$PID" -n ip -o link show dev eth0
```

The output must now show `mtu` followed by the `FLANNEL_MTU` value.

## Step 4: find the host end of the veth pair (check `host-interface`)

`eth0` in the pod is one end of a veth pair. The number after `@if` in `eth0@ifN` is the interface index of the other end, in the node's network namespace. Find the node interface with that index:

```sh
PEER_INDEX=$(nsenter -t "$PID" -n ip -o link show dev eth0 | sed -n 's/^[0-9]*: eth0@if\([0-9]*\):.*/\1/p')
ip -o link | awk -F': ' -v index_number="$PEER_INDEX" '$1 == index_number {split($2, name, "@"); print name[1]}'
```

The last command prints one name that starts with `veth`. Note it, then leave the node shell with `exit`.

## Step 5: record the interface and test the Service (checks `host-interface` and `reaches-probe`)

Back in your own shell, create the ConfigMap with the interface name you noted:

```sh
kubectl -n starfleet-083-030-01-01 create configmap shuttle-path --from-literal=host-interface=<HOST_VETH>
```

Then repeat the request that failed in Step 1:

```sh
kubectl -n starfleet-083-030-01-01 exec shuttle -- curl -s -o /dev/null -w '%{http_code}\n' --max-time 5 "http://$PROBE_IP:9898/healthz"
```

It must print `200`. Remove the debug pod that `kubectl debug` left in the `default` namespace:

```sh
kubectl get pods -n default
kubectl delete pod -n default <NODE_DEBUGGER_POD>
```

## Step 6: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not delete or restart `shuttle` to get a fresh network namespace. The checks compare the pod's UID with the one from the start of the lab, so a new pod fails every check.
>
> `kubectl exec shuttle -- ip route add ...` fails with "Operation not permitted": the container has no `NET_ADMIN` capability. Make every change with `nsenter` from the node.
>
> The gateway is the `cni0` address of the node that runs `shuttle`, not the address of `flannel.1` and not the first address of `10.244.0.0/16`.
>
> Record the host interface name without the `@ifN` part. `veth1234abcd@if2` is how `ip` prints it; the interface is called `veth1234abcd`.
