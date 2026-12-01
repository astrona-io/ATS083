# iptables And The Service Rules

A Service address is virtual. No interface in the cluster holds the ClusterIP, so no process answers on it. A request to a Service works because the node rewrites the destination to the address of a real pod before the packet leaves. In a default cluster, kube-proxy writes the rules that do the rewriting, and in its iptables mode it writes them with `iptables`. When a Service fails while its objects look right, these rules are the next place to look.

## Tables, chains and rules

iptables keeps rules in tables, and each table has chains. A chain is an ordered list of rules. A rule has a match, such as a destination address and port, and a target, such as `ACCEPT`, `DROP`, `DNAT` (destination network address translation) or a jump to another chain.

Each table serves one purpose, and the kernel calls its built-in chains at fixed points, called hooks, on the path of a packet:

- `raw` runs first, in `PREROUTING` and `OUTPUT`, before connection tracking. A `DROP` here stops a packet before any other rule sees it.
- `nat` changes addresses. `PREROUTING` runs for packets that arrive from an interface, `OUTPUT` for packets a local process creates, and `POSTROUTING` just before a packet leaves.
- `filter` decides whether a packet may pass. `INPUT` runs for packets to the node itself, `FORWARD` for packets the node routes through, and `OUTPUT` for packets the node sends.

A request from a pod to a ClusterIP arrives at the node from `cni0`, so it passes `raw PREROUTING`, then `nat PREROUTING`, then the routing decision, then `filter FORWARD` and `nat POSTROUTING`.

![Diagram: a pod request passes raw PREROUTING, nat PREROUTING with KUBE-SERVICES DNAT, routing, the forward hook and POSTROUTING; drops in raw or forward stop it](images/service-packet-hooks.svg)

The drawing shows the order of the hooks and the two places where a `DROP` stops a Service request: in `raw PREROUTING` before the DNAT, and in the forward hook after it.

## What kube-proxy creates for a Service

kube-proxy watches the Service and EndpointSlice objects through the API server and rewrites the rules on its node when they change. In iptables mode it creates three kinds of chains in the `nat` table:

1. `KUBE-SERVICES` has one rule for each Service port. It matches the ClusterIP and port, and jumps to the chain of that Service. `PREROUTING` and `OUTPUT` both jump to `KUBE-SERVICES`, so traffic from pods and from the node itself is covered.
2. `KUBE-SVC-` followed by a hash exists for each Service port. It picks one endpoint. With several endpoints it has one rule per endpoint, and each rule uses the `statistic` match in random mode with a probability, so the requests spread out.
3. `KUBE-SEP-` followed by a hash exists for each endpoint. It performs the `DNAT` to the pod address and port.

Each rule carries a comment with the namespace, the Service name and the port name, such as `starfleet/probe`. The comment is the easiest way to find the right chain.

After the `DNAT`, the kernel routes the packet by its new destination. If the pod is on another node, the packet leaves through `flannel.1`. The connection tracking table (conntrack) remembers the rewrite, so the kernel translates the replies back without another rule.

## Reading the rules on a node

The rules live in the network namespace of the node. Start a privileged debug pod on a node and run the node's own `iptables-save` through `chroot /host`:

```sh
kubectl get nodes
kubectl debug node/<NODE_NAME> -it --profile=sysadmin --image=busybox:1.37.0 -- chroot /host bash
```

In the node shell, print the `nat` table and keep only the lines of one Service:

```sh
iptables-save -t nat | grep starfleet/probe
```

You find a line in `KUBE-SERVICES` with the ClusterIP of `probe`, a line in a `KUBE-SVC-` chain, and a line in a `KUBE-SEP-` chain that ends in `--to-destination` with a pod address and port 9898. In a second terminal, compare the three addresses with `kubectl -n starfleet get service,endpointslices,pods -o wide`. They must agree. If the ClusterIP in the rule differs from the Service, kube-proxy on this node did not update its rules.

For a table view with counters, use `iptables -L`:

```sh
iptables -t nat -L KUBE-SERVICES -n -v
```

`-n` prints numbers instead of names, and `-v` adds the interface columns and the packet (`pkts`) and byte (`bytes`) counters.

## Counters

The counters tell you whether traffic reaches a rule. Read the counter of the rule for the Service, send a request from `shuttle`, and read it again. If the counter grows, the packet reached the rule on this node. If it does not, the packet never arrived here, or an earlier rule took it. Counters count from the moment the rule was created, so compare two readings and never read one value alone.

Each node has the same Service rules, and a packet is rewritten on the node where it is created. That is why a Service works from every pod on every node, and why a fault in kube-proxy on one node hurts only the pods of that node.

## Masquerading

A second set of rules deals with source addresses. In a flannel cluster pod addresses are routable inside the cluster, so traffic from one pod to another keeps its pod source address. For traffic that comes from outside the pod network, kube-proxy marks the packet in `KUBE-MARK-MASQ`, and `KUBE-POSTROUTING` rewrites its source to the node address. This makes the reply return through the same node. If a server log shows the node address as the client, this rule is the reason.

## Rules that are not kube-proxy's

kube-proxy and flannel are not the only writers. flannel adds the chains `FLANNEL-POSTRTG` and `FLANNEL-FWD`, and an administrator or another agent can add rules of their own. A rule added by hand does not carry a `starfleet/probe` comment, so look at every table, not only `nat`:

```sh
iptables-save -t raw
iptables-save -t filter | grep -v '^-A KUBE-'
```

A `DROP` for the Service's port in `raw PREROUTING` or in `FORWARD` stops the request even though the kube-proxy rules are correct. You remove one rule by repeating its exact match with `-D` instead of `-A` or `-I`, for example `iptables -t raw -D PREROUTING -p tcp --dport 9898 -j DROP`. That deletes only the matching rule and leaves the rest of the chain alone.

## A checklist for a Service that does not answer

1. Does the Service select the right pods? `kubectl -n starfleet get endpointslices` must list ready addresses.
2. Is kube-proxy running on the client's node? Check its pod (label `k8s-app=kube-proxy`) and its log.
3. Does the `nat` table on that node have a rule for the ClusterIP and port, ending in a `DNAT` to a live pod address?
4. Does the counter of that rule grow when you send a request?
5. Is there a `DROP` for the port in `raw` or `filter`, or in a table that `iptables-save` does not show?
6. If the rules look right, capture packets to see where they stop.

You can now follow a Service request through the rules of a node and spot a rule that does not belong. What the rules cannot show is whether a packet actually crossed an interface; that needs a capture.

## Common pitfalls

> [!WARNING]
> Never run `iptables -F` or `iptables -t nat -F` to "clean up". They remove the rules every Service on the node needs, and Service traffic breaks until kube-proxy writes them again. Delete one rule with `-D` and its exact match.
>
> `iptables-save` without `-t` prints every table, but only the tables of one backend. Rules written with `nft`, or with the other `iptables` backend, do not appear in it.
>
> A rule's counter counts packets, not connections, and a dropped SYN is resent several times. A count of a few packets can come from one failed request.
