# The Network Namespace Of A Pod

A pod does not see the network of its node. It sees its own copy of the network stack, with its own interfaces and routes. The Linux kernel provides this copy with a network namespace. Before you can read the network state of a pod, you must know what that namespace holds, who builds it, and how you get into it.

## What a network namespace holds

A network namespace is an isolated set of network resources inside one Linux kernel. Each namespace has its own:

- network interfaces, such as `lo` and `eth0`;
- IP addresses on those interfaces;
- routing tables;
- neighbour tables, which map IP addresses to MAC addresses (the Address Resolution Protocol, ARP, fills them);
- packet filter rules for iptables and nftables;
- port numbers, so two namespaces can both listen on port 80.

A process in a namespace sees only these resources. The node has a namespace of its own, called the host namespace or root namespace. All containers of one pod share one network namespace, so they share the pod address and reach each other on `127.0.0.1`.

## How a pod gets its namespace

The namespace exists before any container of the pod starts. The kubelet, the container runtime and the Container Network Interface (CNI) plugin build it in a fixed order each time a pod starts:

1. The kubelet asks the container runtime (containerd in `kind`) to create the pod sandbox.
2. The runtime creates a new network namespace for the sandbox. The pause container of the sandbox holds the namespace open.
3. The runtime calls the CNI plugin with the command `ADD`, the path of the namespace and the interface name `eth0`.
4. The plugin creates the interface, gives it an address and sets the routes inside the namespace.
5. The runtime starts the containers of the pod in the same namespace.

When the pod is deleted, the runtime calls the plugin with `DEL`, and the namespace is removed. So a new pod always gets a fresh namespace, built from the plugin configuration. A change you make by hand in a running namespace lives only as long as that pod.

## The veth pair

An interface in the pod namespace must be connected to something outside it. Flannel, like most plugins, uses a veth pair for this. A veth pair is two virtual interfaces that are joined: a packet sent into one end comes out of the other end.

The `bridge` plugin, which flannel calls on each node, puts one end in the pod namespace and names it `eth0`. It leaves the other end in the host namespace, with a name such as `veth` followed by eight hexadecimal characters, and attaches it to a Linux bridge named `cni0`. The bridge joins all pods of the node and carries the gateway address of the node's pod range.

![Diagram: the path of a packet from eth0 in a pod through the veth pair and cni0 to another pod or to flannel.1](images/pod-packet-path.svg)

The drawing shows where each piece lives: `eth0` in the pod namespace, and the host end of the veth pair, `cni0` and `flannel.1` in the node namespace. A packet for a pod on another node leaves through `flannel.1`, the VXLAN device of flannel, which wraps it in a UDP packet for the other node.

Each veth end knows its peer by an interface index, a number the kernel gives every interface in a namespace. `ip link` in the pod prints the index of the peer after the name, as `eth0@if` followed by a number. The node interface with that index is the host end of the same pair. That is the fastest way to find which `veth` interface on the node belongs to a pod.

## Entering the namespace of a pod

There are several ways to run `ip` in the namespace of a pod. Which one works depends on what the container image contains and on what rights you need.

The first way is `kubectl exec`. It runs a command inside a container of the pod, so it works only when the image has the command. The `shuttle` image has the busybox tools, which include a small `ip`:

```sh
kubectl -n starfleet exec shuttle -- ip addr show
```

You see two interfaces: `lo` and `eth0@if` with a number, which holds the pod address.

The second way is an ephemeral debug container. `kubectl debug` adds a new container with a tool image to the running pod. The new container shares the network namespace of the pod, so `ip` shows the same interfaces. This works for images without a shell, such as the image of the `probe` pods:

```sh
PROBE_POD=$(kubectl -n starfleet get pods -l app=probe -o jsonpath='{.items[0].metadata.name}')
kubectl -n starfleet debug -it "pod/$PROBE_POD" --image=busybox:1.37.0 --target=probe -- ip addr show
```

The option `--target` names the container whose process namespace the debug container joins. An ephemeral container stays in the pod spec until the pod is deleted, but it stops when its command ends.

The third way is a debug pod on the node. `kubectl debug node/<node>` starts a pod on that node in the host network namespace and mounts the root file system of the node under `/host`:

```sh
kubectl get nodes
kubectl debug node/<NODE_NAME> -it --image=busybox:1.37.0 -- ip addr show
```

Replace `<NODE_NAME>` with a name from `kubectl get nodes`. This time `ip` shows the node: its own `eth0`, the bridge `cni0`, `flannel.1` and one `veth` interface for each pod on the node.

## Which namespace am I in

The same command gives different results depending on where it runs. In the pod, `ip -4 addr show` lists `lo` and `eth0`. On the node, it lists many more interfaces. If an answer looks wrong, first check where you ran the command. A common mistake is to run `ip route` on a node and read the result as if it described the pod.

You now know what the namespace of a pod holds, that the CNI plugin builds it, and three ways to look inside it. What each line of `ip` output means is the next question.

## Common pitfalls

> [!WARNING]
> A command that works in one image can be missing in another. Images without a shell or without `ip` fail with a message such as "executable file not found". Do not install tools into a running application pod; use an ephemeral debug container or a node debug pod.
>
> `kubectl debug node/...` leaves a pod named `node-debugger-...` behind in the current namespace. Delete it when you are done, because it holds a view of the whole node.
>
> All containers of a pod share one network namespace. Two containers in the same pod cannot both listen on the same port.
