# IPv4/IPv6 Dual-Stack

Many networks now run IPv4 and IPv6 side by side, and some workloads must be reachable on both. Kubernetes supports this with IPv4/IPv6 dual-stack networking: every pod and every Service can hold one address from each family. Dual-stack is stable since Kubernetes v1.23 and turned on by default since v1.21, but a cluster only becomes dual-stack when its address ranges are set for both families. This part explains which fields change, which component flags you set, and how a Service chooses its address families, also on a cluster that has only IPv4.

## One range for each family

An address family is the IP version of an address: IPv4 (for example `10.244.1.5`) or IPv6 (for example `fd00:10:244:1::5`). A dual-stack cluster has two ranges where a single-stack cluster has one. Each range is written as a CIDR block, one block for IPv4 and one for IPv6, separated by a comma.

Four components need the pair of ranges:

- **kube-apiserver**, the API server: `--service-cluster-ip-range=<IPv4 CIDR>,<IPv6 CIDR>` sets the two Service ranges.
- **kube-controller-manager**: `--cluster-cidr=<IPv4 CIDR>,<IPv6 CIDR>` sets the two pod networks, and `--service-cluster-ip-range` repeats the Service ranges. The node IPAM controller cuts a node range from each pod network. `--node-cidr-mask-size-ipv4` sets the size of the IPv4 node range (default `/24`) and `--node-cidr-mask-size-ipv6` the IPv6 node range (default `/64`).
- **kube-proxy**: `--cluster-cidr=<IPv4 CIDR>,<IPv6 CIDR>` tells it which addresses belong to pods.
- **kubelet**: `--node-ip=<IPv4 address>,<IPv6 address>` gives the node one address of each family. A node without a cloud provider needs this flag to be dual-stack.

The network plugin must support dual-stack too, and the nodes must have routable IPv4 and IPv6 interfaces. The Kubernetes flags alone do not create IPv6 routes.

## Plural fields in Node and Pod

The API keeps one field for each family in a list, next to the older single field. The single field always repeats the first entry of the list, so old tools keep working.

| Object | Single field | List field | Who writes it |
| --- | --- | --- | --- |
| Node | `spec.podCIDR` | `spec.podCIDRs` | The node IPAM controller, one block per family |
| Pod | `status.podIP` | `status.podIPs` | The kubelet, from the result of the CNI plugin |
| Service | `spec.clusterIP` | `spec.clusterIPs` | The API server, one address per family |

On a dual-stack node, `spec.podCIDRs` holds two blocks, for example `10.244.1.0/24` and an IPv6 `/64`. The CNI plugin then gives each pod one address from each block. For the reference `host-local` IPAM plugin this means two inner lists in its `ranges` setting, one per family, and the result has one entry per family in `ips`.

On a single-stack cluster such as your playground, every list has exactly one entry. Read both forms of the node range to see this:

```sh
kubectl get nodes -o custom-columns=NAME:.metadata.name,POD_CIDR:.spec.podCIDR,POD_CIDRS:.spec.podCIDRs
```

The `POD_CIDRS` column shows a list with one IPv4 block, equal to `POD_CIDR`. Do the same for the pods of the `starfleet` namespace:

```sh
kubectl -n starfleet get pods -o custom-columns=NAME:.metadata.name,POD_IP:.status.podIP,POD_IPS:.status.podIPs
```

Each pod has one entry in `podIPs`, because flannel in this cluster has only an IPv4 network. The lists matter when you write scripts or graders: read `podCIDRs` and `podIPs`, and your code works on both kinds of cluster.

## How a Service picks its families

A Service gets its address families from two fields. `spec.ipFamilyPolicy` says how many families the Service wants, and `spec.ipFamilies` says which ones and in which order.

![Diagram: how ipFamilyPolicy decides the cluster IPs of a Service on a single-stack and a dual-stack cluster](images/ip-family-policy.svg)

The drawing shows the three policies and what the API server does with each one on the two kinds of cluster. Only `RequireDualStack` on a single-stack cluster is rejected.

`spec.ipFamilyPolicy` has three values:

- `SingleStack`: the API server gives the Service one cluster IP from the first configured Service range. A Service without the field gets this value.
- `PreferDualStack`: the API server gives the Service a cluster IP from each family when the cluster is dual-stack. On a single-stack cluster it falls back to one address.
- `RequireDualStack`: the API server gives the Service a cluster IP from each family. If the cluster is not dual-stack, the API server rejects the Service and does not create it.

`spec.ipFamilies` may be `["IPv4"]`, `["IPv6"]`, `["IPv4","IPv6"]` or `["IPv6","IPv4"]`. The first family in the list is the primary family, and `spec.clusterIP` holds the address of that family. If you leave the field out, the API server fills it in from the first Service range of the cluster. The field is only partly mutable: you can add or remove the secondary family later, but you cannot change the primary family of an existing Service.

## Try the policies on a single-stack cluster

A Service that should work today and take an IPv6 address later uses `PreferDualStack`. Save this as `service-probe-dual.yaml`:

```yaml
apiVersion: v1
kind: Service
metadata:
  name: probe-dual
  namespace: starfleet
spec:
  ipFamilyPolicy: PreferDualStack
  selector:
    app: probe
  ports:
  - port: 80
    targetPort: 9898
```

Apply it:

```sh
kubectl apply -f service-probe-dual.yaml
```

Then check the result:

```sh
kubectl -n starfleet get service probe-dual -o jsonpath='{.spec.ipFamilyPolicy} {.spec.ipFamilies} {.spec.clusterIPs}{"\n"}'
```

The policy stays `PreferDualStack`, but `ipFamilies` lists only `IPv4` and `clusterIPs` holds one address. The API server fell back to one family because the cluster has only one Service range. If an IPv6 range is added later, the Service can receive its second address without being created again.

Now change the policy of the same Service to `RequireDualStack` and apply it again. The API server refuses the change, and the Service keeps its old settings. This is the difference that matters in practice: `PreferDualStack` adapts to the cluster, while `RequireDualStack` fails loudly when IPv6 is missing.

## Switching an existing Service

You can switch a Service between single-stack and dual-stack without deleting it. To make a Service dual-stack, change `spec.ipFamilyPolicy` from `SingleStack` to `PreferDualStack` or `RequireDualStack`. On a dual-stack cluster the API server then adds the missing family to `spec.clusterIPs`. The existing cluster IP stays, so clients that use it keep working.

To go back, set `spec.ipFamilyPolicy` to `SingleStack`. The API server keeps only the first entry of `spec.clusterIPs`, sets `spec.clusterIP` to it and sets `spec.ipFamilies` to its family.

Two special cases follow the same rules. A headless Service (one with `clusterIP: None`) that has a selector defaults to `SingleStack` and takes its family from the first Service range. A headless Service without a selector, and without the policy set, defaults to `RequireDualStack`.

You now know which flags make a cluster dual-stack, which list fields carry the second family, and how a Service asks for one or two families. The open question is how a range is used address by address, which the IPAM plugin on each node decides.

## Common pitfalls

> [!WARNING]
> Do not use `RequireDualStack` on a cluster that may be single-stack: the API server rejects the Service. Use `PreferDualStack` when the Service must work on both kinds of cluster.
>
> Do not read only `spec.podCIDR`, `status.podIP` or `spec.clusterIP` in scripts. They show the first family only; the plural fields show all of them.
>
> You cannot change the primary family of an existing Service. To move a Service from IPv4-first to IPv6-first, create it again.
