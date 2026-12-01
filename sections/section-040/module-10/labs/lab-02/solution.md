# Give Pods DNS Names With A Headless Service — Solution

You solve this lab by creating one headless Service and giving both crew pods a hostname and a subdomain. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

```sh
kubectl -n starfleet-083-040-01-02 get pods -o wide --show-labels
kubectl -n starfleet-083-040-01-02 get services
kubectl -n starfleet-083-040-01-02 exec shuttle -- curl -sS -m 5 http://nav.crew.starfleet-083-040-01-02.svc.cluster.local:9898/
```

There is no Service, so the name has no record and `curl` reports `Could not resolve host`. A pod name alone never gets a DNS record under the Service domain.

## Step 2: create the headless Service (check `crew-service`)

A Service with `clusterIP: None` gets no virtual address. Its name resolves straight to the addresses of the ready pods it selects. Save this as `service-crew.yaml`:

```yaml
apiVersion: v1
kind: Service
metadata:
  name: crew
  namespace: starfleet-083-040-01-02
spec:
  clusterIP: None
  selector:
    app: crew
  ports:
  - name: http
    protocol: TCP
    port: 9898
    targetPort: http
```

```sh
kubectl apply -f service-crew.yaml
kubectl -n starfleet-083-040-01-02 run dnscheck --rm -i --restart=Never --image=busybox:1.37.0 -- nslookup crew.starfleet-083-040-01-02.svc.cluster.local
```

The second command starts a short-lived pod with `nslookup` and prints two addresses, one per crew pod.

## Step 3: give each pod a hostname and the subdomain crew (check `pod-hostnames`)

A pod gets the record `<hostname>.<subdomain>.<namespace>.svc.cluster.local` when it sets `hostname` and `subdomain`, and a headless Service with the same name as the subdomain exists in its namespace. Both fields cannot change on a running pod, so save the current pods, delete them and create them again.

Save this as `pod-nav.yaml`:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: nav
  namespace: starfleet-083-040-01-02
  labels:
    app: crew
spec:
  hostname: nav
  subdomain: crew
  containers:
  - name: podinfo
    image: ghcr.io/stefanprodan/podinfo:6.15.0
    ports:
    - name: http
      containerPort: 9898
    readinessProbe:
      httpGet:
        path: /readyz
        port: 9898
```

Save the same file as `pod-helm.yaml` with `nav` replaced by `helm` in `name` and `hostname`. Then replace the pods:

```sh
kubectl -n starfleet-083-040-01-02 delete pod nav helm
kubectl apply -f pod-nav.yaml -f pod-helm.yaml
kubectl -n starfleet-083-040-01-02 wait --for=condition=Ready pod/nav pod/helm
kubectl -n starfleet-083-040-01-02 get endpointslices -l kubernetes.io/service-name=crew -o jsonpath='{range .items[*].endpoints[*]}{.hostname} {.addresses[0]}{"\n"}{end}'
```

The last command prints `nav` and `helm`, each with its pod address. The EndpointSlice controller copies the `hostname` of a pod into its endpoint only when the subdomain matches the Service name. CoreDNS builds the per-pod records from that field.

## Step 4: test the names (check `pod-names-resolve`)

```sh
kubectl -n starfleet-083-040-01-02 exec shuttle -- curl -s -m 5 http://nav.crew.starfleet-083-040-01-02.svc.cluster.local:9898/
kubectl -n starfleet-083-040-01-02 exec shuttle -- curl -s -m 5 http://helm.crew.starfleet-083-040-01-02.svc.cluster.local:9898/
```

The JSON answer has a `hostname` field. It must say `nav` for the first request and `helm` for the second. Records for a pod appear only while the pod is ready, so wait for readiness if a name does not resolve yet.

## Step 5: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> A normal Service with a ClusterIP gives no per-pod names. Only a headless Service (`clusterIP: None`) does.
>
> The Service name must equal the `subdomain` of the pods. With a subdomain `crew` and a Service `crews`, the pods get no records.
>
> `kubectl edit` cannot add `hostname` or `subdomain` to a running pod. Delete the pod and create it again.
>
> A pod that is not ready has no record. Check the readiness probe before you blame DNS.
