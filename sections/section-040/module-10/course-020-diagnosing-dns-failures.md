# Diagnosing DNS Failures

A DNS fault looks like a network fault from the outside. The application reports an unknown host or a timeout. To find the real cause, test one step at a time, starting at the pod and moving outwards, and stop at the first step that fails.

On this page, you learn that order, what each result means, and the faults you meet most often. Every step only reads. You change nothing until you know which layer is broken.

## Step 1: decide whether it is a name problem

Take the name out of the test. If a request to the ClusterIP of the Service works but a request to its name fails, the fault is in name resolution. Read the ClusterIP and try both:

```sh
kubectl -n starfleet get service probe -o jsonpath='{.spec.clusterIP}'
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://<CLUSTER_IP>:9898/
kubectl -n starfleet exec shuttle -- curl -sS -m 5 -o /dev/null http://probe:9898/
```

Replace `<CLUSTER_IP>` with the address from the first command. A `200` for the address and `Could not resolve host` for the name prove that the Service and the pod network work. Only the name fails, so the next steps are about DNS.

If the address fails too, DNS is not your first problem. Go to the connectivity checks of the next module.

## Step 2: read the resolver file of the failing pod

```sh
kubectl -n starfleet exec shuttle -- cat /etc/resolv.conf
```

Check three things:

- The `nameserver` is the ClusterIP of `kube-dns`.
- The `search` line starts with `<namespace>.svc.cluster.local` for the namespace of the pod.
- `options ndots:5` is there, unless someone changed it on purpose.

If one of these is wrong, the pod spec is the cause, not CoreDNS.

## Step 3: read the DNS fields of the pod spec

```sh
kubectl -n starfleet get pod shuttle -o jsonpath='{.spec.dnsPolicy}{"\n"}{.spec.hostNetwork}{"\n"}{.spec.dnsConfig}{"\n"}'
```

Match the result to the resolver file:

- `Default` explains a nameserver from the node and a missing cluster search list.
- `ClusterFirst` with `hostNetwork` set to `true` has the same effect. The pod needs `ClusterFirstWithHostNet`.
- `None` means the file holds only what `dnsConfig` lists. Check each nameserver, the first search domain and the options.
- `ClusterFirst` with a `dnsConfig` merges the extra entries into the file. An extra nameserver that does not answer slows down or breaks lookups.

Remember that these fields cannot change on a running pod. The fix is a new pod.

## Step 4: check the cluster DNS Service and its pods

When the resolver file is right and lookups still fail, look at the server side. You only read here:

```sh
kubectl -n kube-system get service kube-dns
kubectl -n kube-system get endpointslices -l kubernetes.io/service-name=kube-dns
kubectl -n kube-system get pods -l k8s-app=kube-dns -o wide
kubectl -n kube-system logs -l k8s-app=kube-dns --tail=20
```

The ClusterIP must match the `nameserver` line. The EndpointSlice must list at least one ready address. The pods must be `Running` and ready, with no restart loop. A pod that is `Pending` points to the scheduler or to a network plugin that is not ready yet. Errors in the logs point to the CoreDNS configuration, which belongs to the Service networking course.

## Step 5: ask for the name with a lookup tool

The client image has `curl` but no lookup command you can rely on. Start a short-lived pod with a lookup tool and ask for the name directly. The busybox image contains `nslookup`:

```sh
kubectl -n starfleet run dnscheck --rm -i --restart=Never --image=busybox:1.37.0 -- nslookup probe.starfleet.svc.cluster.local
```

The new pod uses `ClusterFirst`, so it tests the cluster DNS with healthy settings. The result tells you which part fails:

- **An answer with an address:** DNS works for this name. If the failing pod still cannot resolve it, the cause is the DNS settings of that pod, or the name it uses.
- **`NXDOMAIN`** ("no such name"): CoreDNS answered, and the name does not exist. Check the spelling, the namespace in the name and whether the Service exists.
- **No reply and a timeout:** the question did not reach CoreDNS, or CoreDNS did not answer. Check the nameserver address, the `kube-dns` endpoints and the network between the pods.

The difference between the last two is the most useful fact on this page. A negative answer means the server works. A timeout means it may not.

## Typical faults and where they show

| What you see | Likely cause |
| --- | --- |
| One pod fails, other pods in the namespace work | `dnsPolicy`, `dnsConfig` or `hostNetwork` of that pod |
| Short names fail, full names work | Wrong `searches` or a pod in another namespace than you think |
| A `hostNetwork` pod cannot resolve Service names | `ClusterFirst` instead of `ClusterFirstWithHostNet` |
| Lookups hang for seconds before they work | An extra nameserver in `dnsConfig` that does not answer |
| Every name fails in every pod, `kube-dns` has no endpoints | CoreDNS pods not ready |
| A name from another namespace returns `NXDOMAIN` | The name lacks the namespace, such as `probe` instead of `probe.starfleet` |

## Try it

Break the DNS of one pod and walk through the steps. Create a pod whose only nameserver is an address that nobody answers on:

```sh
kubectl -n starfleet run deadend --image=curlimages/curl:8.22.0 --overrides='{"spec":{"dnsPolicy":"None","dnsConfig":{"nameservers":["192.0.2.53"]}}}' -- sh -c 'while true; do sleep 30; done'
kubectl -n starfleet wait --for=condition=Ready pod/deadend
```

Now run steps 1 to 3 against `deadend` instead of `shuttle`. The ClusterIP answers, the name times out, the resolver file names 192.0.2.53, and the pod spec shows the policy `None`. Step 5 from a fresh pod shows that the cluster DNS is fine. Delete the pod when you are done:

```sh
kubectl -n starfleet delete pod deadend
```

## Common pitfalls

> [!WARNING]
> Do not restart CoreDNS as a first reaction. When only one pod fails, the cause is almost always in that pod's spec, and a restart changes nothing.
>
> A `curl` result of `000` has several causes. Use `curl -sS` to see the error text, and test the name and the address separately before you change anything.
>
> Test from a pod in the same namespace as the failing client. A short name resolves differently in another namespace.
