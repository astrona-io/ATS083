# IPAM Capstone — Solution

You solve this lab by combining the pod range, file cleanup and Service address skills of this section. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: place the pod (check `latecomer-placed`)

The worker is the node without the `node-role.kubernetes.io/control-plane` label. Save this as `pod-latecomer.yaml`:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: latecomer
  namespace: starfleet-083-020-cap
  labels:
    app: latecomer
spec:
  affinity:
    nodeAffinity:
      requiredDuringSchedulingIgnoredDuringExecution:
        nodeSelectorTerms:
        - matchExpressions:
          - key: node-role.kubernetes.io/control-plane
            operator: DoesNotExist
  containers:
  - name: podinfo
    image: ghcr.io/stefanprodan/podinfo:6.15.0
    ports:
    - containerPort: 9898
    readinessProbe:
      httpGet:
        path: /readyz
        port: 9898
```

Apply it and check the node and address:

```sh
kubectl apply -f pod-latecomer.yaml
kubectl -n starfleet-083-020-cap wait --for=condition=Ready pod/latecomer --timeout=180s
kubectl -n starfleet-083-020-cap get pod latecomer -o wide
kubectl get nodes -o custom-columns=NAME:.metadata.name,POD_CIDR:.spec.podCIDR
```

The pod address falls inside the `POD_CIDR` of the worker.

## Step 2: give the pod a fixed Service address (check `relay-service`)

Check that `10.96.0.30` is free. The command reports that the IPAddress is not found:

```sh
kubectl get ipaddress 10.96.0.30
```

Save this as `service-relay.yaml`:

```yaml
apiVersion: v1
kind: Service
metadata:
  name: relay
  namespace: starfleet-083-020-cap
spec:
  ipFamilyPolicy: PreferDualStack
  clusterIP: 10.96.0.30
  selector:
    app: latecomer
  ports:
  - port: 80
    targetPort: 9898
```

Apply it and check the result:

```sh
kubectl apply -f service-relay.yaml
kubectl -n starfleet-083-020-cap get service relay -o jsonpath='{.spec.ipFamilyPolicy} {.spec.clusterIPs}{"\n"}'
kubectl -n starfleet-083-020-cap get endpointslices -l kubernetes.io/service-name=relay
```

The cluster has only IPv4, so `clusterIPs` holds the one address `10.96.0.30`, and the EndpointSlice lists the address of `latecomer`.

## Step 3: remove the leaked reservation (check `stale-reservation-removed`)

List the addresses that pods on the worker really hold. Skip the pods with host networking, which show the node address:

```sh
worker=$(kubectl get nodes -l '!node-role.kubernetes.io/control-plane' -o jsonpath='{.items[0].metadata.name}')
kubectl get pods -A --field-selector spec.nodeName="$worker" -o custom-columns=NAME:.metadata.name,HOSTNET:.spec.hostNetwork,IP:.status.podIP
```

Open a debug pod on the worker and compare the file names with that list:

```sh
kubectl debug node/"$worker" -it --image=busybox:1.37.0 -- sh
cd /host/var/lib/cni/networks/cbr0
ls
```

One file names an address that no pod in the list holds. Delete it, then leave the debug pod:

```sh
rm <stale address>
exit
```

Delete the debug pod with `kubectl delete pod` and its name from `kubectl get pods`.

## Step 4: record the ranges (check `ipam-report`)

Read the ranges:

```sh
kubectl get nodes -o custom-columns=NAME:.metadata.name,POD_CIDR:.spec.podCIDR
kubectl get servicecidr kubernetes -o jsonpath='{.spec.cidrs[0]}{"\n"}'
```

Create the ConfigMap with your values:

```sh
kubectl -n starfleet-083-020-cap create configmap ipam-report \
  --from-literal=control-plane-cidr=<control plane range> \
  --from-literal=worker-cidr=<worker range> \
  --from-literal=service-cidr=<service range>
```

## Step 5: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not use `RequireDualStack` for `relay`. The cluster has only IPv4, and the API server rejects the Service.
>
> Do not delete the file of `latecomer` or of `probe`. The file name is the address, so compare names with the pod list before you remove anything.
>
> Do not create `relay` without `clusterIP`. A dynamic address is valid, but the task asks for `10.96.0.30`, and the field cannot be changed afterwards.
