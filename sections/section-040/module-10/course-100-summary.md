# Summary

A pod resolves names through `/etc/resolv.conf`, which the kubelet writes when the pod starts. With the usual policy, the file holds the ClusterIP of the Service `kube-dns` as nameserver, a search list that starts with the namespace of the pod, and `ndots:5`. A short name such as `probe` gets each search suffix in turn, so it finds a Service in the same namespace. A Service in another namespace needs at least the namespace in the name, such as `probe.starfleet`.

The field `dnsPolicy` decides what goes into the file. `ClusterFirst` is the default and gives the cluster resolver. `Default` copies the resolver of the node, so Service names fail. A `hostNetwork` pod needs `ClusterFirstWithHostNet`, because with `ClusterFirst` it falls back to the node's resolver. `None` writes only what `dnsConfig` lists, and `dnsConfig` with the other policies adds nameservers, search domains and options to what the policy produces. None of these fields can change on a running pod, so a fix means a new pod.

To diagnose a DNS fault, go from the pod outwards and stop at the first failure. Compare the name with the ClusterIP, read the resolver file, read the DNS fields of the pod spec, check the `kube-dns` Service, its EndpointSlice and the CoreDNS pods, and ask for the name from a fresh pod with `nslookup`. A negative answer (`NXDOMAIN`) means the server works and the name does not exist. A timeout means the question got no answer.

Kubernetes defines which names exist. A normal Service has an `A` or `AAAA` record with its ClusterIP and an SRV record for each named port. A headless Service resolves to its ready pod addresses. A pod has a record built from its IP address, and a stable name `<hostname>.<subdomain>.<namespace>.svc.cluster.local` when it sets `hostname` and `subdomain` and a headless Service with the subdomain's name selects it.

Key facts to remember:

- `Default` is not the default DNS policy; `ClusterFirst` is.
- `hostNetwork: true` needs `dnsPolicy: ClusterFirstWithHostNet` to resolve Service names.
- `dnsPolicy: "None"` needs at least one nameserver in `dnsConfig`.
- Names with fewer dots than `ndots` go through the search list first.
- SRV records exist only for named ports: `_<port>._<protocol>.<service>.<namespace>.svc.cluster.local`.
- Per-pod names need a headless Service whose name equals the pods' `subdomain`, and ready pods.

<!-- astrona:playground:destroy -->
