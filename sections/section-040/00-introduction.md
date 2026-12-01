# Troubleshooting Pod Connectivity (DNS, pod-to-pod)

A pod sends a request to `probe` and gets nothing back. The cause can sit in many places. The name may not resolve, because the pod uses the wrong DNS settings. The Service may select no pods, or it may send traffic to a port where nothing listens. Or the packets may get lost between two nodes. From inside the pod, all of these look the same: the request fails.

This section teaches you to find the layer that fails, one check at a time. You start inside the pod, with the resolver file that the kubelet writes and the DNS policy that decides its content. Then you follow the request through the Service and its EndpointSlices to a pod on another node.

The cluster DNS server itself, CoreDNS, runs normally in this section. How to change its configuration is the topic of the Service networking course. Here you work on what each pod does with it.

## What you will learn

- **Troubleshooting Pod DNS.** How a pod turns a short name into a full name, what the four DNS policies write into `/etc/resolv.conf`, how to build a custom resolver with `dnsConfig`, why a `hostNetwork` pod needs its own policy, and which DNS records exist for Services and pods.
- **Troubleshooting Pod-to-Pod Connectivity.** How a Service finds its pods through EndpointSlices, how a request crosses from one node to another, and an ordered set of checks that names the broken layer.

## How this section works

Each module has its own playground: a private `kind` cluster with two nodes that runs Kubernetes v1.37 with the flannel network plugin. Start it from the first page of the module and keep it running while you read, because every page has commands to try.

When a page teaches a skill you can be graded on, a lab comes right after it. A lab gives you a short task in a fresh cluster and checks your result. Each module ends with a summary. The section ends with a capstone lab that mixes faults from both modules, and a short knowledge check.

## By the end of this section

You will be able to:

- read the `/etc/resolv.conf` of a pod and explain its nameserver, search list and `ndots` option;
- choose between the `ClusterFirst`, `Default`, `ClusterFirstWithHostNet` and `None` DNS policies, and write a `dnsConfig`;
- give pods stable DNS names with a headless Service, `hostname` and `subdomain`;
- find why a Service has no endpoints or sends traffic to the wrong port;
- test pod-to-pod traffic by pod address, also across nodes, and tell a DNS fault from a network fault.
