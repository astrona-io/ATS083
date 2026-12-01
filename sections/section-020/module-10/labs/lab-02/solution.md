# Request Dual-Stack Services On A Single-Stack Cluster — Solution

You solve this lab with one new Service, one change to an existing Service and one ConfigMap. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

Read the family settings of the existing Service:

```sh
kubectl -n starfleet-083-020-01-02 get service lantern -o jsonpath='{.spec.ipFamilyPolicy} {.spec.ipFamilies} {.spec.clusterIPs}{"\n"}'
```

`lantern` uses `SingleStack` with one IPv4 address.

## Step 2: create the beacon Service (check `beacon-service`)

`RequireDualStack` would be rejected on this single-stack cluster. `PreferDualStack` is created with one family now and can take the second family later. Save this as `service-beacon.yaml`:

```yaml
apiVersion: v1
kind: Service
metadata:
  name: beacon
  namespace: starfleet-083-020-01-02
spec:
  ipFamilyPolicy: PreferDualStack
  selector:
    app: beacon
  ports:
  - port: 80
    targetPort: 9898
```

Apply it and read the result:

```sh
kubectl apply -f service-beacon.yaml
kubectl -n starfleet-083-020-01-02 get service beacon -o jsonpath='{.spec.ipFamilyPolicy} {.spec.ipFamilies} {.spec.clusterIPs}{"\n"}'
kubectl -n starfleet-083-020-01-02 get endpointslices -l kubernetes.io/service-name=beacon
```

The policy is `PreferDualStack`, `ipFamilies` lists only `IPv4`, and the EndpointSlice lists the two `beacon` pods.

## Step 3: switch lantern in place (check `lantern-policy`)

`ipFamilyPolicy` can change on an existing Service. Patch it instead of deleting the Service, so it keeps its identity and its cluster IP:

```sh
kubectl -n starfleet-083-020-01-02 patch service lantern --type merge -p '{"spec":{"ipFamilyPolicy":"PreferDualStack"}}'
kubectl -n starfleet-083-020-01-02 get service lantern -o jsonpath='{.spec.ipFamilyPolicy} {.spec.clusterIP}{"\n"}'
```

The cluster IP is the same as in step 1.

## Step 4: record the list fields (check `family-report`)

Read the plural fields, which hold one entry per address family, and join the entries with commas:

```sh
worker=$(kubectl get nodes -l '!node-role.kubernetes.io/control-plane' -o jsonpath='{.items[0].metadata.name}')
worker_cidrs=$(kubectl get node "$worker" -o jsonpath='{.spec.podCIDRs[*]}' | tr ' ' ',')
shuttle_ips=$(kubectl -n starfleet-083-020-01-02 get pod shuttle -o jsonpath='{.status.podIPs[*].ip}' | tr ' ' ',')
kubectl -n starfleet-083-020-01-02 create configmap family-report \
  --from-literal=worker-pod-cidrs="$worker_cidrs" \
  --from-literal=shuttle-pod-ips="$shuttle_ips"
```

On this single-stack cluster each value has one entry. On a dual-stack cluster the same commands would print an IPv4 and an IPv6 entry.

## Step 5: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not use `RequireDualStack`. The API server rejects it on a cluster without an IPv6 Service range.
>
> Do not delete and re-create `lantern`. The check compares its identity and its cluster IP with the starting state.
>
> Do not set `ipFamilies: [IPv4, IPv6]` on this cluster. Only the families the cluster has can be listed.
