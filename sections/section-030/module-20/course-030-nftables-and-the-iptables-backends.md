# nftables And The iptables Backends

A Service request can be dropped by a rule that `iptables-save` never prints. Modern Linux has two packet filter frameworks: the older iptables framework (`x_tables` in the kernel) and its replacement, nftables. Both can be active on one node at the same time, and each tool shows only its own rules. To find every rule that touches a packet, you must know which framework each tool writes to and how to list the rest.

## Two backends for one iptables command

Today the `iptables` command comes in two builds. `iptables-legacy` writes rules to the old `x_tables` framework. `iptables-nft` accepts the same syntax but writes the rules into nftables tables. `iptables -V` tells you which build the plain `iptables` command is:

```sh
iptables -V
```

The backend is shown in parentheses at the end of the line: `(nf_tables)` for `iptables-nft`, or `(legacy)` for `iptables-legacy`. On the `kind` node image the command prints `iptables v1.8.9 (nf_tables)`; the `kind` node start script can switch the command to the legacy build when the host uses legacy rules, so always check on the node in front of you.

The backend matters because the two sets of rules are separate. `iptables-legacy-save` shows only legacy rules and `iptables-nft-save` shows only nftables rules written in iptables syntax. kube-proxy, flannel and the administrator must all use the same backend; otherwise a rule in one framework can drop a packet that the other framework's tools never show.

## Listing nftables rules with nft

`nft` is the command-line tool of nftables. It shows everything in the nftables framework: tables written by `nft` itself and tables written by `iptables-nft`. Start with the list of tables:

```sh
nft list tables
```

Each line names a family and a table, such as `table ip nat` or `table inet node-guard`. The family says which packets the table sees:

- `ip` for IPv4 packets only;
- `ip6` for IPv6 packets only;
- `inet` for both IPv4 and IPv6;
- `arp`, `bridge` and `netdev` for other layers.

The tables that `iptables-nft` creates use the old names in the `ip` family: `table ip nat`, `table ip filter`, `table ip raw`. Their chains have the old names too, so the kube-proxy rules of iptables mode appear in `table ip nat` as the chains `KUBE-SERVICES`, `KUBE-SVC-` and `KUBE-SEP-`.

To print one table with all its chains and rules, name the family and the table. `nft list ruleset` prints every table at once, which is long but leaves nothing out:

```sh
nft list table inet node-guard
nft list ruleset
```

## Chains, hooks and priorities

nftables has no built-in chains. A table is empty until someone adds a chain. A base chain is a chain that is attached to a hook, the same points in the packet path that iptables uses: `prerouting`, `input`, `forward`, `output` and `postrouting`. A base chain is declared with a type, a hook and a priority:

```text
chain forward {
    type filter hook forward priority filter; policy accept;
    tcp dport 9898 drop
}
```

The priority orders base chains on the same hook. A lower number runs first, and the names `raw`, `mangle`, `dstnat`, `filter`, `security` and `srcnat` stand for fixed numbers. Every base chain on a hook sees the packet, so a `drop` in any one of them ends the packet, even if another table accepts it. That is why a table added by an administrator can break Services while kube-proxy's own rules are correct.

A regular chain has no hook. Packets reach it only by a `jump` or `goto` from another chain, like the `KUBE-` chains of iptables.

## Deleting a rule or a table

Every rule has a handle, a number that `nft` prints when you add `-a`:

```sh
nft -a list chain inet node-guard forward
```

Each rule line ends in `# handle` and a number. Delete one rule by its handle, or delete a whole table that nothing else needs:

```sh
nft delete rule inet node-guard forward handle <HANDLE>
nft delete table inet node-guard
```

Deleting a table removes its chains and rules with it. Never delete a table you did not create or cannot name the owner of: `table ip nat` holds the Service rules of kube-proxy when it runs in iptables mode with the `nf_tables` backend.

## kube-proxy in nftables mode

kube-proxy has three modes on Linux: `iptables`, `ipvs` and `nftables`. You choose the mode with the flag `--proxy-mode` or the `mode` field of its configuration file. When neither is set, kube-proxy uses `iptables`; the Kubernetes documentation says a future version will change the default to `nftables`, so set the mode explicitly. nftables mode needs Linux kernel 5.13 or later, and the Kubernetes documentation recommends it as the replacement for `ipvs` mode.

In nftables mode kube-proxy writes no `KUBE-` chains. It creates its own table named `kube-proxy`, in the `ip` family for IPv4 and the `ip6` family for IPv6. You read it with `nft list table ip kube-proxy`. Inside it:

- the chain `services` looks up the destination in a verdict map named `service-ips`, which jumps to the chain of the matching Service;
- the map `service-nodeports` does the same for NodePorts;
- per-Service chains start with `service-`, `external-` or `firewall-`, and per-endpoint chains with `endpoint-`; their names contain a hash plus the namespace, Service name, protocol and port, so you find one Service with `grep`;
- the set `cluster-ips` holds every ClusterIP, so kube-proxy can reject a packet to a ClusterIP on a port that no Service rule matched.

nftables mode also behaves a little differently. NodePorts listen only on the node's primary addresses by default (`--nodeport-addresses primary`), and NodePorts on `127.0.0.1` need a feature gate. If you meet a cluster in this mode, `iptables-save -t nat` shows no Service rules at all; that is normal, and `nft list table ip kube-proxy` is where they are.

The playground runs kube-proxy in the default iptables mode, so you find its rules in `table ip nat`, not in a `kube-proxy` table. In both modes, every other table on the node can still drop the traffic.

You can now name the backend of `iptables`, list every rule in the nftables framework with `nft`, read a base chain's hook and priority, and remove one rule or one table safely. With these tools no rule on a node stays hidden from you.

## Common pitfalls

> [!WARNING]
> `nft flush ruleset` removes every table, including the Service rules of kube-proxy and the rules of flannel. Delete only the rule or table you can name.
>
> `iptables-save` shows only the rules of its own backend and never shows tables created with `nft`. When `iptables-save` shows nothing wrong, run `nft list ruleset`.
>
> A rule's handle is printed only with `-a`. Without it, `nft delete rule ... handle` has no number to use.
>
> Rules added by hand with `iptables` or `nft` are lost when the node restarts, and an agent that owns a table can write it back. Find the owner before you remove a rule for good.
