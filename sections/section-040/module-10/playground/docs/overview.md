# Playground Guide: Troubleshooting Pod DNS

This playground is a `kind` cluster with two nodes, Kubernetes v1.35 and the flannel network plugin. CoreDNS runs normally. There is no task and no grading. Each lesson page tells you which commands to run.

Connect to it first:

```sh
export KUBECONFIG="$(astrona kubeconfig ats-083-playground-040-01)"
```

The `starfleet` namespace runs a `probe` Deployment and a `probe` Service (podinfo on port 9898) and a `shuttle` client pod with `curl`. The `outpost` namespace runs a `drifter` client pod. CoreDNS runs in `kube-system` behind the `kube-dns` Service.

Useful commands while you work:

- `kubectl -n starfleet exec shuttle -- cat /etc/resolv.conf` prints the resolver settings of a pod.
- `kubectl -n kube-system get service kube-dns` shows the address that pods use as nameserver.
- `kubectl -n starfleet run dnscheck --rm -i --restart=Never --image=busybox:1.37.0 -- nslookup probe.starfleet.svc.cluster.local` asks for one name from a fresh pod.
- `kubectl -n starfleet get pod <name> -o jsonpath='{.spec.dnsPolicy}'` shows the DNS policy of a pod.

DNS fields cannot change on a running pod. Delete the pod and create it again.

> [!WARNING]
> Do not edit CoreDNS or the `kube-dns` Service. This module fixes DNS on the pod side, and a change to the cluster DNS breaks every pod at once.
