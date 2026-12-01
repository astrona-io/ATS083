# Troubleshooting Pod DNS

Most pods find each other by name, not by address. A client asks for `probe` or `probe.starfleet.svc.cluster.local`, and something must turn that name into an IP address. In a cluster, CoreDNS answers these questions, behind a Service called `kube-dns`.

But CoreDNS is only half of the story. Each pod has its own resolver settings, written by the kubelet into `/etc/resolv.conf` when the pod starts. These settings decide which server the pod asks and which names it tries. One wrong field in the pod spec, and the pod never asks CoreDNS at all, while every other pod in the cluster works fine.

This module is about that pod side of DNS. CoreDNS runs normally the whole time.

## What you will learn

After this module, you can:

- read the `/etc/resolv.conf` of a pod and explain the nameserver, the search list and `ndots`;
- explain what the `ClusterFirst`, `Default`, `ClusterFirstWithHostNet` and `None` DNS policies write, and which one a `hostNetwork` pod needs;
- write a `dnsConfig` with nameservers, search domains and options;
- check the `kube-dns` Service, its EndpointSlice, the CoreDNS pods and their logs without changing them;
- tell a negative answer (`NXDOMAIN`) from a timeout;
- name the DNS records of a normal Service, a headless Service and a pod, including SRV records and names built from `hostname` and `subdomain`.

## How the module is laid out

You start with **How Pods Resolve Names**, which follows one lookup from the application to CoreDNS and explains every DNS policy and `dnsConfig`. **Diagnosing DNS Failures** then gives an ordered set of checks for a pod whose names do not resolve. **DNS Records For Services And Pods** closes the module with the names that exist in the cluster, from a Service name to a stable name for one pod.

A lab follows **Diagnosing DNS Failures** and another follows **DNS Records For Services And Pods**, so you practise each skill right away.

## Before you start

You should know the Kubernetes basics: pods, namespaces, labels and Services. You should also be able to use `kubectl get`, `kubectl apply` and `kubectl exec`.

## Your playground

Your playground is a `kind` cluster with two nodes that runs Kubernetes v1.35 with the flannel network plugin. CoreDNS runs normally. The cluster already runs these workloads:

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | `probe` Deployment and `probe` Service | A small web server (podinfo) on port 9898 |
| `starfleet` | `shuttle` pod | A client pod with `curl` |
| `outpost` | `drifter` pod | A client pod with `curl`, in another namespace |
| `kube-system` | `coredns` Deployment and `kube-dns` Service | The cluster DNS |

`kubectl` already points at the playground cluster. Start your playground now and keep it running while you read:

<!-- astrona:playground -->
