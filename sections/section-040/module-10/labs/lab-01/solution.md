# Repair Pod DNS Policies — Solution

You solve this lab by creating three pods with the right DNS settings. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

Read the DNS policy of both pods and the resolver file that the kubelet wrote for each of them:

```sh
kubectl -n starfleet-083-040-01-01 get pods -o custom-columns=NAME:.metadata.name,POLICY:.spec.dnsPolicy,HOSTNET:.spec.hostNetwork
kubectl -n starfleet-083-040-01-01 exec shuttle -- cat /etc/resolv.conf
kubectl -n starfleet-083-040-01-01 exec beacon -- cat /etc/resolv.conf
kubectl -n kube-system get service kube-dns
```

Neither resolver file names the ClusterIP of `kube-dns`, and neither has the `starfleet-083-040-01-01.svc.cluster.local` search domain. Both pods use the resolver settings of their node, so a Service name cannot resolve.

The fields `dnsPolicy`, `dnsConfig` and `hostNetwork` cannot change on a running pod. You fix each pod by deleting it and creating it again.

## Step 2: give shuttle the cluster DNS (check `shuttle-cluster-dns`)

`dnsPolicy: Default` copies the resolver settings of the node. `ClusterFirst` is the policy a pod gets when the field is empty: the kubelet writes the `kube-dns` ClusterIP, the search domains of the pod's namespace and `ndots:5`.

Save this as `pod-shuttle.yaml`:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: shuttle
  namespace: starfleet-083-040-01-01
  labels:
    app: shuttle
spec:
  dnsPolicy: ClusterFirst
  containers:
  - name: client
    image: curlimages/curl:8.22.0
    command: ["sh", "-c", "while true; do sleep 30; done"]
```

Delete the old pod and apply the new one:

```sh
kubectl -n starfleet-083-040-01-01 delete pod shuttle
kubectl apply -f pod-shuttle.yaml
```

## Step 3: give beacon the cluster DNS on the host network (check `beacon-host-network-dns`)

A pod with `hostNetwork: true` and `ClusterFirst` falls back to the `Default` policy. Only `ClusterFirstWithHostNet` gives such a pod the cluster resolver.

Save this as `pod-beacon.yaml`:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: beacon
  namespace: starfleet-083-040-01-01
  labels:
    app: beacon
spec:
  hostNetwork: true
  dnsPolicy: ClusterFirstWithHostNet
  containers:
  - name: client
    image: curlimages/curl:8.22.0
    command: ["sh", "-c", "while true; do sleep 30; done"]
```

Delete the old pod and apply the new one:

```sh
kubectl -n starfleet-083-040-01-01 delete pod beacon
kubectl apply -f pod-beacon.yaml
```

## Step 4: build a custom resolver for lookout (check `lookout-dns-config`)

With `dnsPolicy: "None"` the kubelet writes only what `dnsConfig` lists. Read the ClusterIP of the cluster DNS first:

```sh
kubectl -n kube-system get service kube-dns -o jsonpath='{.spec.clusterIP}'
```

Save this as `pod-lookout.yaml` and replace `<KUBE_DNS_IP>` with that address:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: lookout
  namespace: outpost-083-040-01-01
  labels:
    app: lookout
spec:
  dnsPolicy: "None"
  dnsConfig:
    nameservers:
    - <KUBE_DNS_IP>
    searches:
    - starfleet-083-040-01-01.svc.cluster.local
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

Apply it:

```sh
kubectl apply -f pod-lookout.yaml
```

The first search domain is the namespace of `probe`, not the namespace of `lookout`. That is why the short name `probe` finds the Service in another namespace.

## Step 5: test the names

Wait for the pods, then send the three requests. Each must print `200`:

```sh
kubectl -n starfleet-083-040-01-01 wait --for=condition=Ready pod/shuttle pod/beacon
kubectl -n outpost-083-040-01-01 wait --for=condition=Ready pod/lookout
kubectl -n starfleet-083-040-01-01 exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe:9898/
kubectl -n starfleet-083-040-01-01 exec beacon -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-083-040-01-01.svc.cluster.local:9898/
kubectl -n outpost-083-040-01-01 exec lookout -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe:9898/
```

`kubectl -n outpost-083-040-01-01 exec lookout -- cat /etc/resolv.conf` shows the file the kubelet built from your `dnsConfig`.

## Step 6: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> `kubectl edit` and `kubectl patch` cannot change `dnsPolicy`, `dnsConfig` or `hostNetwork` on a running pod. The API server rejects the change, so delete the pod and create it again.
>
> Do not remove `hostNetwork: true` from `beacon` to make DNS work. The task needs a host-network pod with the cluster resolver, which only `ClusterFirstWithHostNet` gives.
>
> `dnsPolicy: Default` is not the default policy. A pod without the field gets `ClusterFirst`.
>
> With `dnsPolicy: "None"` the pod gets no nameserver at all unless `dnsConfig.nameservers` lists one. Use the ClusterIP of `kube-dns`, not the address of one CoreDNS pod, which changes when the pod restarts.
