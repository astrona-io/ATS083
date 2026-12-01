# Remove Node Rules That Drop Service Traffic — Solution

You solve this lab from a shell on the worker node, where both rules live. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

Find the node of the pods and the address of the Service, and try the request that fails:

```sh
kubectl -n starfleet-083-030-02-01 get pods -o wide
PROBE_IP=$(kubectl -n starfleet-083-030-02-01 get service probe -o jsonpath='{.spec.clusterIP}')
kubectl -n starfleet-083-030-02-01 exec shuttle -- curl -s --max-time 5 "http://$PROBE_IP:9898/healthz"
```

The request prints nothing and ends after five seconds with curl exit code 28 (time-out). A time-out, not a refused connection, means something drops the packets on the way.

Open a shell on the worker node. `kubectl debug node/...` starts a pod on that node that shares the node's network namespace; the `sysadmin` profile makes it privileged, and `chroot /host` runs the node's own `iptables` and `nft`:

```sh
kubectl debug node/<WORKER_NODE> -it --profile=sysadmin --image=busybox:1.37.0 -- chroot /host bash
```

Replace `<WORKER_NODE>` with the `NODE` column of the pods. Every command up to Step 5 runs in this node shell.

## Step 2: record the iptables backend (check `iptables-backend`)

The `iptables` command has two backends. `iptables-nft` writes the rules into nftables tables in the kernel; `iptables-legacy` uses the older x_tables interface. `iptables -V` names the one this node uses:

```sh
iptables -V
```

The word in brackets at the end, `nf_tables` or `legacy`, is the value for the ConfigMap. You create the ConfigMap in Step 5, from your own shell.

## Step 3: remove the iptables rule (check `raw-rule-removed`)

kube-proxy writes its Service rules into the `nat` and `filter` tables. A rule in the `raw` table runs before all of them, in the `PREROUTING` chain, so it can drop a packet before the Service rules ever see it. List the `raw` table with packet counters:

```sh
iptables -t raw -L PREROUTING -n -v --line-numbers
```

The rule with the target `DROP` and the match `tcp dpt:9898` has a packet count (`pkts`) above zero from your test request. Delete it by giving the same match again with `-D`:

```sh
iptables -t raw -D PREROUTING -p tcp --dport 9898 -j DROP
iptables-save -t raw
```

`iptables-save -t raw` must no longer show a line with `--dport 9898 -j DROP`.

## Step 4: remove the nftables rule (check `nft-rule-removed`)

nftables is the packet filter that replaces iptables in the Linux kernel. Rules added with `nft` do not show up in `iptables-save`, so list the tables with `nft`:

```sh
nft list tables
nft list table inet node-guard
```

The table `inet node-guard` has one base chain, `forward`, hooked into the forward path of the node with `tcp dport 9898 drop`. A request from a pod to a ClusterIP is routed through the node after kube-proxy's DNAT, so it passes this hook. The table belongs to nothing else on the node, so delete it whole:

```sh
nft delete table inet node-guard
nft list tables
```

`inet node-guard` is gone from the list. Leave the node shell with `exit`.

## Step 5: record the backend and test the Service (checks `iptables-backend` and `service-reachable`)

Back in your own shell, create the ConfigMap with the backend you noted in Step 2:

```sh
kubectl -n starfleet-083-030-02-01 create configmap node-firewall --from-literal=iptables-backend=<BACKEND>
```

Then repeat the request that failed in Step 1:

```sh
kubectl -n starfleet-083-030-02-01 exec shuttle -- curl -s -o /dev/null -w '%{http_code}\n' --max-time 5 "http://$PROBE_IP:9898/healthz"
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
> Do not run `iptables -F`, `iptables -t nat -F` or `nft flush ruleset`. They also remove the rules of kube-proxy and flannel, and every check fails while the nat table has no `KUBE-SERVICES` rules.
>
> With the `nf_tables` backend, `nft list ruleset` also shows the iptables rules, inside tables such as `table ip raw`. Remove those with `iptables`, not with `nft`, so the `iptables` tools still understand the table.
>
> Removing only one of the two rules is not enough: the request still times out until both are gone.
