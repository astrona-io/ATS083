# Service ClusterIP Allocation

Pods are not the only objects that need cluster addresses. Every Service of type `ClusterIP` gets a virtual address, its cluster IP, from a third range: the Service range. No node and no CNI plugin manages this range. The API server hands out the addresses itself. This part explains how it picks an address, how you choose a fixed address yourself, and which objects show the range and the addresses in use.

## The Service range

The Service range is set with the flag `--service-cluster-ip-range` of the API server. kubeadm writes it as `networking.serviceSubnet` in its `ClusterConfiguration`, and kind uses `10.96.0.0/16` unless you change it. The range must not overlap the pod network or the node network, as the previous part explained.

The first address of the range always goes to the Service `kubernetes` in the namespace `default`. That Service points at the API server itself. Read its address:

```sh
kubectl -n default get service kubernetes -o jsonpath='{.spec.clusterIP}{"\n"}'
```

In the playground the address is `10.96.0.1`, the first address after the network address of `10.96.0.0/16`.

## Dynamic and static allocation

A Service gets its cluster IP in one of two ways:

- **Dynamic allocation.** You leave `spec.clusterIP` empty, and the API server picks a free address from the range.
- **Static allocation.** You set `spec.clusterIP` to an address of your choice inside the range. The API server checks that no other Service holds it.

Every cluster IP is unique across the whole cluster. If you ask for an address that another Service already holds, the API server rejects the new Service with an error.

Static addresses are useful when other components must know an address before the Service exists. The best known example is the DNS Service. Many installers give the Service `kube-dns` the tenth address of the range, `10.96.0.10`, and write that address into the configuration of every kubelet. This is only a convention: the address is not reserved, and another Service could take it first.

## The two bands

To lower the risk that a dynamic Service takes an address that someone wants to set by hand, the API server splits the range into two bands.

![Diagram: the static band at the start of the Service range and the larger dynamic band after it](images/clusterip-bands.svg)

The drawing shows the split for `10.96.0.0/16`. The lower band at the start of the range is the static band. Dynamic allocation uses the upper band first and only moves into the static band when the upper band is full. You can pick static addresses from the lower band with little risk of a conflict.

The size of the static band follows the formula `min(max(16, range size / 16), 256)`, where the range size is the number of addresses in the block. The band is never smaller than 16 or larger than 256 addresses:

| Service range | Range size | Static band |
| --- | --- | --- |
| `10.96.0.0/24` | 256 | `10.96.0.1` to `10.96.0.16` |
| `10.96.0.0/20` | 4,096 | `10.96.0.1` to `10.96.1.0` |
| `10.96.0.0/16` | 65,536 | `10.96.0.1` to `10.96.1.0` |

For a `/24` range, 256 / 16 is 16, so the band has 16 addresses. For a `/20` range, 4,096 / 16 is 256, so the band reaches the upper limit of 256 addresses. Every larger range also has a band of 256 addresses.

## A cluster IP does not change

`spec.clusterIP` cannot be changed on an existing Service. To move a Service to another address, delete it and create it again with the new address. Clients that use the DNS name of the Service follow the change. Clients that stored the old address do not.

When you delete a Service, its address becomes free again, and another Service may take it. A static address is therefore only safe if no other Service holds it at the moment you create yours.

## ServiceCIDR and IPAddress objects

Since Kubernetes v1.33, the API server shows the Service range and every address in use as objects in the API group `networking.k8s.io/v1`:

- A **ServiceCIDR** holds one or two ranges in `spec.cidrs`. The API server creates a ServiceCIDR named `kubernetes` from its `--service-cluster-ip-range` flag.
- An **IPAddress** exists for every allocated cluster IP. Its name is the address, and `spec.parentRef` names the Service that holds it, with `group`, `resource`, `namespace` and `name`.

List the ranges of the cluster:

```sh
kubectl get servicecidr
```

The output has one row per ServiceCIDR with its name, its ranges and its age. On a cluster with the range `10.96.0.0/28`, the Kubernetes documentation shows this output:

```
NAME         CIDRS          AGE
kubernetes   10.96.0.0/28   17d
```

Your playground shows `10.96.0.0/16` in the `CIDRS` column. Now look up who holds the first address:

```sh
kubectl get ipaddress 10.96.0.1
```

The documentation shows this output for the same cluster:

```
NAME        PARENTREF
10.96.0.1   services/default/kubernetes
```

The `PARENTREF` column reads resource, namespace and name. Use the same command to find the Service that holds an address you want to use. If the API server reports that an address is already allocated, `kubectl get ipaddress <address>` tells you which Service holds it.

A cluster administrator can add more ranges by creating another ServiceCIDR object. When every range is full, a new Service fails with the error `failed to allocate a serviceIP: range is full`. A ServiceCIDR carries the finalizer `networking.k8s.io/service-cidr-finalizer`, so it cannot be deleted while Services still hold addresses from it.

## Give a Service a fixed address

Pick an address in the static band and check that it is free. Save this as `service-beacon.yaml`:

```yaml
apiVersion: v1
kind: Service
metadata:
  name: beacon
  namespace: starfleet
spec:
  clusterIP: 10.96.0.25
  selector:
    app: probe
  ports:
  - port: 80
    targetPort: 9898
```

Apply it and read the IPAddress object that the API server created:

```sh
kubectl apply -f service-beacon.yaml
kubectl get ipaddress 10.96.0.25
```

The `PARENTREF` column shows `services/starfleet/beacon`. Apply the same file a second time with another name in `metadata.name`, and the API server rejects it, because the address is taken.

You now know the third address range of the cluster: the API server hands out Service addresses from two bands, and the ServiceCIDR and IPAddress objects show the range and every address in use.

## Common pitfalls

> [!WARNING]
> Do not pick a static address from the upper band. A dynamic Service may already hold it, or take it before you create yours. Use the static band at the start of the range.
>
> You cannot edit `spec.clusterIP` of an existing Service. Delete the Service and create it again with the new address.
>
> An address outside the Service range is rejected. Read the range from the ServiceCIDR `kubernetes` before you choose one.
