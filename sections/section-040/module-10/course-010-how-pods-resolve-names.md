# How Pods Resolve Names

When an application in a pod opens a connection to `probe`, it does not talk to CoreDNS by itself. It calls a resolver library. The library reads a small file, `/etc/resolv.conf`, and the file says which server to ask and which names to try. The kubelet writes that file when it starts the pod, and the pod spec decides what goes in it.

On this page, you follow one lookup from start to finish. Then you see the fields of the pod spec that change the file: `dnsPolicy`, `dnsConfig` and `hostNetwork`.

## The resolver file of a pod

Print the file from the client pod:

```sh
kubectl -n starfleet exec shuttle -- cat /etc/resolv.conf
```

You see three kinds of lines:

- `nameserver` is the address of the DNS server. In a cluster, it is the ClusterIP of the Service `kube-dns` in `kube-system`, not the address of a CoreDNS pod.
- `search` is a list of domain suffixes. The resolver tries them in order when a name is short.
- `options ndots:5` says how many dots a name needs before the resolver tries it as a complete name first.

For a pod in `starfleet`, the search list starts with `starfleet.svc.cluster.local`, then `svc.cluster.local`, then `cluster.local`. Any search domains of the node follow. The first entry holds the namespace of the pod, so the same short name can mean different Services in different namespaces.

Compare the nameserver with the Service:

```sh
kubectl -n kube-system get service kube-dns
```

The ClusterIP in the output is the address in the `nameserver` line. The kubelet takes it, and the cluster domain `cluster.local`, from its own configuration.

## How a short name becomes a full name

The name `probe` has no dots, which is fewer than 5. So the resolver adds each search suffix in turn and sends one question per try:

1. `probe.starfleet.svc.cluster.local`
2. `probe.svc.cluster.local`
3. `probe.cluster.local`
4. `probe` on its own

The first try succeeds for a Service in the same namespace.

A pod in `outpost` that asks for `probe` tries `probe.outpost.svc.cluster.local` first. That name does not exist, and none of the other tries leads to `starfleet`. So the pod must ask for `probe.starfleet`. That name has one dot, still fewer than 5, so the resolver adds the suffixes again. The first try, `probe.starfleet.outpost.svc.cluster.local`, fails, and the second, `probe.starfleet.svc.cluster.local`, finds the Service.

![Diagram: shuttle in starfleet finds probe at the first try of its search list, drifter in outpost finds probe.starfleet at the second try](images/search-path-lookup.svg)

The drawing shows both lookups. The search list of the asking pod decides which tries it makes, and the first answer wins.

A name with a trailing dot, such as `probe.starfleet.svc.cluster.local.`, is complete. The resolver sends it as it is and adds no suffixes.

## The cost of ndots

With `ndots:5`, an outside name such as `example.com` has only one dot. The resolver tries `example.com.starfleet.svc.cluster.local` and the other suffixes first, and CoreDNS answers each of them with "no such name". Only then does the resolver try `example.com` itself.

This is normal, and the lookup still works. It explains why DNS logs show many failed lookups for names that finally resolve. A pod that calls many outside names can lower `ndots` with `dnsConfig`, or use full names with a trailing dot.

## The DNS server behind the Service

The Service `kube-dns` has that name for historical reasons. It selects the CoreDNS pods through the label `k8s-app=kube-dns`. The pods belong to the Deployment `coredns`:

```sh
kubectl -n kube-system get deployment coredns
kubectl -n kube-system get pods -l k8s-app=kube-dns -o wide
kubectl -n kube-system get endpointslices -l kubernetes.io/service-name=kube-dns
```

CoreDNS answers names in the cluster domain from the Kubernetes API, and sends every other name to the upstream servers of the node. If the EndpointSlice of `kube-dns` lists no ready address, every lookup in every pod fails. You only read these objects in this module. Changing the CoreDNS configuration is the topic of the Service networking course.

## DNS policies

The field `dnsPolicy` of a pod decides what the kubelet writes into `/etc/resolv.conf`. It has four values:

- `ClusterFirst` is what a pod gets when the field is empty. The kubelet writes the `kube-dns` ClusterIP, the cluster search list and `ndots:5`. Names inside the cluster domain are answered by CoreDNS, and other names go to the upstream servers.
- `Default` copies the resolver settings of the node the pod runs on. The pod asks the DNS server of the node and cannot resolve Service names. Watch out: despite its name, `Default` is not the default.
- `ClusterFirstWithHostNet` is for pods with `hostNetwork: true`. It gives them the same cluster resolver as `ClusterFirst`.
- `None` ignores both the cluster and the node. The kubelet writes only what the `dnsConfig` field of the pod lists.

![Diagram: what each of the four DNS policies writes into resolv.conf, and that a hostNetwork pod with ClusterFirst falls back to Default](images/dns-policy-choices.svg)

The drawing sums up the four values. Note the red line at the bottom: it is the trap that the next section explains.

### Host network pods

A pod with `hostNetwork: true` uses the network of its node: the node's addresses, ports and interfaces. Network plugins and node agents often run like this. For such a pod, `ClusterFirst` does not give the cluster resolver. The kubelet falls back to `Default`, and the pod gets the resolver settings of the node.

So a host network pod that needs Service names must set `dnsPolicy: ClusterFirstWithHostNet` by hand:

```yaml
spec:
  hostNetwork: true
  dnsPolicy: ClusterFirstWithHostNet
```

## Custom resolver settings with dnsConfig

The field `dnsConfig` adds settings to the resolver file. It works with every policy, and with `None` it is the only source:

- `nameservers` lists up to three server addresses. With `None`, you must list at least one.
- `searches` lists extra search domains. Kubernetes allows up to 32 domains.
- `options` lists objects with a `name` and an optional `value`, such as `ndots` with the value `"2"`.

With the other policies, Kubernetes merges these lists into the ones the policy produces and removes duplicates. That means a leftover `dnsConfig` with a wrong nameserver still lands in the file after you switch back to `ClusterFirst`.

This pod asks the cluster DNS, searches the `starfleet` namespace first although it runs in `outpost`, and tries names with two or more dots as complete names first. Replace `10.96.0.10` with the ClusterIP of `kube-dns` in your cluster:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: lookout
  namespace: outpost
spec:
  dnsPolicy: "None"
  dnsConfig:
    nameservers:
    - 10.96.0.10
    searches:
    - starfleet.svc.cluster.local
    - svc.cluster.local
    - cluster.local
    options:
    - name: ndots
      value: "2"
  containers:
  - name: client
    image: curlimages/curl:8.22.0
    command: ["sh", "-c", "while true; do sleep 30; done"]
```

## Changing the DNS settings of a pod

`dnsPolicy`, `dnsConfig` and `hostNetwork` cannot change on a running pod. The API server rejects the update. To fix them, delete the pod and create it again from a corrected manifest. For a pod that a Deployment owns, change the pod template instead, and the Deployment replaces its pods.

## Try it

Compare the resolver file of a `ClusterFirst` pod with a `Default` pod. Start a second client with `dnsPolicy: Default`, then print both files:

```sh
kubectl -n starfleet run nodedns --image=curlimages/curl:8.22.0 --overrides='{"spec":{"dnsPolicy":"Default"}}' -- sh -c 'while true; do sleep 30; done'
kubectl -n starfleet wait --for=condition=Ready pod/nodedns
kubectl -n starfleet exec shuttle -- cat /etc/resolv.conf
kubectl -n starfleet exec nodedns -- cat /etc/resolv.conf
```

The second file has another nameserver and no `svc.cluster.local` domains. Now send the same request from both pods:

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe:9898/
kubectl -n starfleet exec nodedns -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe:9898/
```

`shuttle` prints `200`. `nodedns` prints `000`, the code `curl` prints when it could not connect at all, here because the name did not resolve. Delete the extra pod when you are done:

```sh
kubectl -n starfleet delete pod nodedns
```

## Common pitfalls

> [!WARNING]
> `dnsPolicy: Default` is not the default policy. A pod without the field gets `ClusterFirst`.
>
> A `hostNetwork` pod with `ClusterFirst` silently gets the resolver of the node. Use `ClusterFirstWithHostNet`.
>
> With `dnsPolicy: "None"`, the pod has no nameserver unless `dnsConfig.nameservers` lists one. Use the ClusterIP of `kube-dns`, not the address of a CoreDNS pod, which changes when the pod restarts.
>
> `kubectl edit` cannot change the DNS fields of a running pod. Delete the pod and create it again.
