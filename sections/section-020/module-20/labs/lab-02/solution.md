# Give A Service A Static Cluster IP — Solution

You solve this lab by moving one address from one Service to another and recording the Service range. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: find who holds the address

Every allocated cluster IP has an IPAddress object that names its Service:

```sh
kubectl get ipaddress 10.96.0.20
kubectl -n starfleet-083-020-02-02 get services
```

The `PARENTREF` column shows `services/starfleet-083-020-02-02/old-lantern`, and `lantern` has an address the API server picked.

## Step 2: free the address (check `address-freed`)

Delete the retired Service. Its IPAddress object goes away with it:

```sh
kubectl -n starfleet-083-020-02-02 delete service old-lantern
kubectl get ipaddress 10.96.0.20
```

The second command now reports that the IPAddress is not found. Repeat it after a few seconds if the object is still listed.

## Step 3: move lantern to the static address (check `lantern-static-ip`)

`spec.clusterIP` cannot change on an existing Service, so delete `lantern` and create it again with the address. Save this as `service-lantern.yaml`:

```yaml
apiVersion: v1
kind: Service
metadata:
  name: lantern
  namespace: starfleet-083-020-02-02
spec:
  clusterIP: 10.96.0.20
  selector:
    app: lantern
  ports:
  - port: 80
    targetPort: 9898
```

Replace the Service:

```sh
kubectl -n starfleet-083-020-02-02 delete service lantern
kubectl apply -f service-lantern.yaml
kubectl get ipaddress 10.96.0.20
kubectl -n starfleet-083-020-02-02 get endpointslices -l kubernetes.io/service-name=lantern
```

The IPAddress now names `services/starfleet-083-020-02-02/lantern`, and the EndpointSlice lists both `lantern` pods.

## Step 4: record the Service range (check `service-network-report`)

Read the range from the ServiceCIDR object:

```sh
kubectl get servicecidr kubernetes -o jsonpath='{.spec.cidrs[0]}{"\n"}'
```

The static band has `min(max(16, range size / 16), 256)` addresses, counted from the network address. For `10.96.0.0/16` the range size is 65,536, so the band has 256 addresses and ends at `10.96.1.0`. Use the values of your cluster:

```sh
kubectl -n starfleet-083-020-02-02 create configmap service-network \
  --from-literal=service-cidr=<range> \
  --from-literal=static-band-end=<last address of the static band>
```

## Step 5: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not create the new `lantern` before `old-lantern` is gone. The API server rejects an address that another Service holds.
>
> Do not try to edit `spec.clusterIP` of `lantern` in place. The field cannot change; delete the Service and create it again.
>
> Do not count the static band from `.1`. The band size is added to the network address, so a `/16` band ends at `.1.0`, not `.1.1`.
