# Entering A Pod Network Namespace From The Node

`kubectl exec` and an ephemeral debug container both run inside the pod, with the rights of the pod. Most application containers run as a normal user without the `NET_ADMIN` capability, the Linux right to change interfaces and routes. So from inside the pod you can read a broken route, but you cannot repair it. And some images have no tools at all.

The node has no such limits. The network namespace of every pod is a kernel object on its node, and a privileged shell on that node can enter it with the node's own tools. This page shows how to get from a pod name to its namespace with `crictl` and `nsenter`, how to find the host end of its veth pair, and when a change by hand is the right tool.

## A shell on the node

Start with a privileged shell on the node that runs the pod. `kubectl debug node/...` with the `sysadmin` profile starts a privileged pod that shares the node's network and process namespaces, and `chroot /host` switches to the node's own file system and tools:

```sh
kubectl -n starfleet get pod shuttle -o wide
kubectl debug node/<NODE_NAME> -it --profile=sysadmin --image=busybox:1.37.0 -- chroot /host bash
```

Replace `<NODE_NAME>` with the `NODE` column of `shuttle`. Every command up to the end of the next section runs in this node shell. The `kind` node image has `ip`, `iptables`, `nft`, `crictl`, `nsenter` and `jq`, but no `tcpdump`.

## From the pod name to a process ID

`nsenter` enters the namespaces of a process, so you need the process ID (PID) of a container in the pod. `crictl` is the command-line client of the Container Runtime Interface (CRI): it talks to containerd directly, below the kubelet. Three calls get you from a pod name to a PID:

```sh
POD_ID=$(crictl pods --name '^shuttle$' --namespace '^starfleet$' --state ready -q)
CONTAINER_ID=$(crictl ps --pod "$POD_ID" -q)
PID=$(crictl inspect "$CONTAINER_ID" | jq -r .info.pid)
echo "$POD_ID $CONTAINER_ID $PID"
```

`crictl pods` lists pod sandboxes; `--name` and `--namespace` take regular expressions, so `^` and `$` stop `shuttle` from also matching `shuttle-2`. `crictl ps --pod` lists the containers of that sandbox. `crictl inspect` prints the container as JSON, and `.info.pid` is the PID of its first process as the node sees it.

![Diagram: crictl pods, crictl ps and crictl inspect lead to a PID, and nsenter uses it to run ip in the pod namespace](images/enter-pod-namespace.svg)

The drawing shows the chain: pod sandbox ID, container ID, PID, then `nsenter`. Each step runs on the node that runs the pod.

## Running ip in the pod namespace

`nsenter -t <PID> -n` runs a command in the network namespace of that process. The command itself comes from the node, and it keeps the full rights of the node shell:

```sh
nsenter -t "$PID" -n ip addr show
nsenter -t "$PID" -n ip route show
```

The output is the same as `kubectl exec shuttle -- ip ...`, because it is the same namespace. The difference is the rights. A change with `ip` from inside the container fails with "Operation not permitted"; the same change through `nsenter` works. `-n` enters only the network namespace, so the command still sees the node's file system. `cat /etc/resolv.conf` through `nsenter -n` prints the node's file, not the pod's.

## Finding the host end of the veth pair

The interface index links the two ends of a veth pair. Read `eth0@ifN` in the pod, then look for index `N` on the node:

```sh
nsenter -t "$PID" -n ip -o link show dev eth0
PEER_INDEX=$(nsenter -t "$PID" -n ip -o link show dev eth0 | sed -n 's/^[0-9]*: eth0@if\([0-9]*\):.*/\1/p')
ip -o link | awk -F': ' -v index_number="$PEER_INDEX" '$1 == index_number {split($2, name, "@"); print name[1]}'
```

The last command prints one `veth` name. `ip` prints that interface as `vethXXXXXXXX@if` followed by the index of `eth0` inside the pod, but the interface name ends before the `@`. This name is what you give `tcpdump -i` to capture only the traffic of this pod, or `ip link show master cni0` to check that it is attached to the bridge.

## Repairing a route or an MTU by hand

Sometimes a namespace was changed by hand, by a script or by a failed plugin call, and you must bring the pod back without restarting it. With the PID, you repair it from the node. The gateway of a flannel pod is the address of `cni0`, and the pod MTU is `FLANNEL_MTU` in `/run/flannel/subnet.env`:

```sh
ip -4 addr show dev cni0
grep FLANNEL_MTU /run/flannel/subnet.env
nsenter -t "$PID" -n ip route replace default via <CNI0_ADDRESS> dev eth0
nsenter -t "$PID" -n ip link set dev eth0 mtu <FLANNEL_MTU>
```

`ip route replace` adds the route, or replaces an existing default route, so the pod never ends up with two. In the playground these commands set the values that are already there, so nothing changes. They show the form you use when a value is wrong.

A change by hand lasts only as long as the pod. A new pod gets a fresh namespace from the CNI configuration. If many pods come up with the same wrong value, the fault is in the plugin or the node, and you fix it there. When you are done, leave the node shell with `exit` and delete the `node-debugger-...` pod.

You can now reach any pod's network namespace from its node, read it, repair it, and name the veth that carries its traffic. Together with reading links, addresses, routes and neighbours, that covers every value of the pod side of the packet path.

## Common pitfalls

> [!WARNING]
> Run `crictl` and `nsenter` on the node that runs the pod. On another node, `crictl pods` finds nothing, and a PID from one node means nothing on another.
>
> `crictl pods --name shuttle` without `^` and `$` also matches pods whose names contain `shuttle`. With two matches, `crictl ps --pod` gets two IDs and fails.
>
> Without `--profile=sysadmin`, the debug pod is not privileged, and `nsenter` fails with "Operation not permitted".
>
> Do not delete the pod to get a clean namespace when the task is to repair it. A new pod has a new UID, a new IP address and often a new veth name.
