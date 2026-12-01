# Summary

A Service address is virtual, so the node rewrites the destination of each request before it leaves. In iptables mode kube-proxy writes these rules into the `nat` table: `KUBE-SERVICES` matches the ClusterIP and port, a `KUBE-SVC-` chain picks an endpoint, and a `KUBE-SEP-` chain does the `DNAT` to the pod address. Every node has the same rules, and a request is rewritten on the node where it starts. `iptables-save` and `iptables -L -n -v` read the rules and their counters, and the comment with the namespace and Service name finds the right chain.

Other rules can stop the same request. A `DROP` in `raw PREROUTING` stops it before the `DNAT`, and a `DROP` on the forward hook stops it after. A single rule is removed with `-D` and its exact match; flushing a chain removes the Service rules of the whole node.

`tcpdump` shows what really crosses an interface. The `kind` node has no `tcpdump`, so it comes from a tool image, in an ephemeral debug container for a pod, or in a node debug pod or a pod with `hostNetwork: true` for the node. A host-network pod of your own keeps its capture file until you delete it. The host `veth` of a pod, found by its interface index, holds only that pod's traffic. A filter keeps the capture readable, `-w` and `-r` save and read it, and the TCP flags show where a connection stops.

`iptables` has two backends. `iptables -V` shows `nf_tables` or `legacy`, and each set of tools shows only its own rules. `nft list tables`, `nft list table` and `nft list ruleset` show everything in the nftables framework, including tables that `iptables-save` never prints. Every base chain on a hook sees the packet, so a `drop` in any table ends it. In nftables mode kube-proxy keeps its rules in its own `kube-proxy` table instead of the `KUBE-` chains.

Key facts to remember:

- `iptables` explains what should happen; `tcpdump` proves what happened.
- Never run `iptables -F` or `nft flush ruleset` on a cluster node.
- `nft -a` prints rule handles; `nft delete rule` needs one, and `nft delete table` removes a whole table.
- kube-proxy uses iptables mode when no mode is set; nftables mode needs kernel 5.13 or later.
- Delete debug pods when you are done.

<!-- astrona:playground:destroy -->
