# DNS Records For Services And Pods

A pod with the right resolver settings can ask for a name. But which names exist? Kubernetes defines a fixed set of DNS records for Services and pods, and CoreDNS serves them from the objects in the API. If a client asks for a name outside that set, the answer is always "no such name", however healthy DNS is.

On this page, you learn the names of a normal Service, a headless Service and its pods, the SRV records of named ports, and how a pod gets a stable name of its own.

## Records of a normal Service

A Service with a ClusterIP gets an address record:

```text
<service>.<namespace>.svc.cluster.local
```

The answer is the ClusterIP, not the pod addresses. An IPv4 Service gets an `A` record. An IPv6 Service gets an `AAAA` record. A dual-stack Service gets both.

Each named port of the Service also gets an SRV record. An SRV record names a port and a host:

```text
_<port-name>._<protocol>.<service>.<namespace>.svc.cluster.local
```

For the `probe` Service in the playground, with a port named `http`, the name is `_http._tcp.probe.starfleet.svc.cluster.local`. The answer holds the port number 9898 and the host name `probe.starfleet.svc.cluster.local`. A port without a name gets no SRV record.

## Records of a headless Service

A headless Service has `clusterIP: None`. It has no virtual address, so its name resolves straight to the addresses of the ready pods it selects. A client gets several `A` records and picks one itself. Stateful applications use this to find all their members.

The SRV record of a headless Service has one answer per ready pod. Each answer names that pod's own DNS name and the port.

## Records of a pod

A pod gets an address record built from its IP address, with dashes in place of the dots:

```text
<pod-ip-with-dashes>.<namespace>.pod.cluster.local
```

A pod with the address 10.244.1.5 in `starfleet` has the name `10-244-1-5.starfleet.pod.cluster.local`. This name contains the address, so it is no more stable than the address. Whether CoreDNS answers these names depends on its configuration. The default configuration of a `kubeadm` cluster, which `kind` uses, answers them.

The pod name itself, such as `shuttle`, does not become a DNS name.

## A stable name for one pod: hostname and subdomain

A pod can get a stable name through two fields of its spec:

- `hostname` sets the host name of the pod. Without it, the host name is the pod name.
- `subdomain` names a headless Service in the same namespace.

A pod with `hostname: nav` and `subdomain: crew` in `starfleet` gets this name:

```text
nav.crew.starfleet.svc.cluster.local
```

The record exists only when three things are true. A headless Service named `crew`, the same as the subdomain, exists in the namespace. That Service selects the pod. And the pod is ready, unless the Service sets `publishNotReadyAddresses: true`.

![Diagram: the headless Service crew selects pods nav and helm; CoreDNS answers crew with both addresses, nav.crew and helm.crew with one address each, and the SRV record of the http port lists both pod names](images/headless-pod-records.svg)

The drawing shows all the records of the headless Service `crew` and its two pods.

You can see where CoreDNS gets the host names. The EndpointSlice controller copies `hostname` into each endpoint, but only when the subdomain of the pod matches the Service name:

```sh
kubectl -n starfleet get endpointslices -l kubernetes.io/service-name=crew -o jsonpath='{range .items[*].endpoints[*]}{.hostname} {.addresses[0]}{"\n"}{end}'
```

`hostname` and `subdomain` cannot change on a running pod. Delete the pod and create it again, or set them in the pod template of a Deployment or StatefulSet. A StatefulSet sets both for you: each pod's host name is its pod name, and the subdomain is the Service named in `serviceName`.

### setHostnameAsFQDN

By default, the `hostname` command inside the pod prints the short name, such as `nav`. With `setHostnameAsFQDN: true` in the pod spec, the host name becomes the full name, such as `nav.crew.starfleet.svc.cluster.local`. Linux limits a host name to 64 characters. If the full name is longer, the pod does not start.

## Try it

Give one pod a stable name in the playground. Create a headless Service `crew` for the `probe` pods, then a pod that uses it as subdomain:

```sh
kubectl -n starfleet create service clusterip crew --clusterip=None --tcp=9898:9898
kubectl -n starfleet set selector service crew app=probe
kubectl -n starfleet run nav --image=ghcr.io/stefanprodan/podinfo:6.15.0 --labels=app=probe --overrides='{"spec":{"hostname":"nav","subdomain":"crew"}}'
kubectl -n starfleet wait --for=condition=Ready pod/nav
kubectl -n starfleet exec shuttle -- curl -s -m 5 http://nav.crew.starfleet.svc.cluster.local:9898/
```

The JSON answer has the field `"hostname": "nav"`. Now ask for the headless Service name with a lookup tool. It returns the addresses of all `probe` pods and of `nav`:

```sh
kubectl -n starfleet run dnscheck --rm -i --restart=Never --image=busybox:1.37.0 -- nslookup crew.starfleet.svc.cluster.local
```

Clean up:

```sh
kubectl -n starfleet delete pod nav
kubectl -n starfleet delete service crew
```

## Common pitfalls

> [!WARNING]
> A normal Service with a ClusterIP gives no per-pod names. Only a headless Service does.
>
> The Service name must equal the `subdomain` of the pods. With a subdomain `crew` and a Service `crews`, the pods get no records, and nothing reports an error.
>
> A pod that is not ready has no record. When a pod name does not resolve, check its readiness before you suspect DNS.
>
> SRV records exist only for named ports. Give the port a `name` if a client looks up `_http._tcp`.
