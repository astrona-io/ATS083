# Capture A Service Request And Reply With tcpdump — Solution

You solve this lab with one host-network pod and one capture to a file. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

Find the node and the addresses of the pods, and the ClusterIP of the Service:

```sh
kubectl -n starfleet-083-030-02-02 get pods -o wide
kubectl -n starfleet-083-030-02-02 get service probe
```

`shuttle` and the `probe` pod both run on the worker node. Note the pod address of `probe` from the `IP` column; the capture filter uses it. A request to the Service already works:

```sh
PROBE_IP=$(kubectl -n starfleet-083-030-02-02 get service probe -o jsonpath='{.spec.clusterIP}')
kubectl -n starfleet-083-030-02-02 exec shuttle -- curl -s -o /dev/null -w '%{http_code}\n' --max-time 5 "http://$PROBE_IP:9898/healthz"
```

It prints `200`.

## Step 2: start the capture pod (check `netcheck-running`)

`tcpdump` sees only the interfaces of the network namespace it runs in. A pod with `hostNetwork: true` runs in the network namespace of its node, so it sees the node interfaces, the host end of every pod `veth` pair and `cni0`. The image `nicolaka/netshoot:v0.14` brings `tcpdump`, and the capabilities `NET_ADMIN` and `NET_RAW` let it open the interfaces. Unlike a `kubectl debug node` pod, this pod has a name you choose and keeps its files until you delete it.

The pod has no `nodeName`: the control-plane node has a `NoSchedule` taint, so the scheduler places the pod on the worker node.

Save this as `pod-netcheck.yaml`:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: netcheck
  namespace: starfleet-083-030-02-02
spec:
  hostNetwork: true
  containers:
  - name: netshoot
    image: nicolaka/netshoot:v0.14
    command: ["sleep", "infinity"]
    securityContext:
      capabilities:
        add: ["NET_ADMIN", "NET_RAW"]
```

Apply it:

```sh
kubectl apply -f pod-netcheck.yaml
```

Then check that it runs on the worker node:

```sh
kubectl -n starfleet-083-030-02-02 wait --for=condition=Ready pod/netcheck --timeout=180s
kubectl -n starfleet-083-030-02-02 get pod netcheck -o wide
```

The `IP` column shows the address of the worker node, not a pod address, because the pod uses the host network.

## Step 3: capture the request (check `capture-request`)

kube-proxy changes the destination of the request from the ClusterIP to the pod address of `probe` (destination NAT, DNAT) on the node. On the host `veth` of the `probe` pod, the request therefore has the pod address as its destination. The filter `tcp port 9898 and host <PROBE_POD_IP>` keeps only those packets and the replies. `-i any` captures on every interface of the node, `-w` writes the raw packets to the file, `-U` writes each packet at once, and `-c 10` stops after ten packets.

Start the capture in `netcheck`, with `<PROBE_POD_IP>` set to the pod address from Step 1:

```sh
kubectl -n starfleet-083-030-02-02 exec netcheck -- timeout 20 tcpdump -i any -nn -U -c 10 -w /tmp/probe.pcap "tcp port 9898 and host <PROBE_POD_IP>"
```

While it waits, send one request from `shuttle` in a third terminal:

```sh
PROBE_IP=$(kubectl -n starfleet-083-030-02-02 get service probe -o jsonpath='{.spec.clusterIP}')
kubectl -n starfleet-083-030-02-02 exec shuttle -- curl -s -o /dev/null --max-time 5 "http://$PROBE_IP:9898/healthz"
```

The capture stops after ten packets or after 20 seconds. Read the file back:

```sh
kubectl -n starfleet-083-030-02-02 exec netcheck -- tcpdump -nn -r /tmp/probe.pcap
```

Each line names the interface, the direction and `IP <source> > <destination>`. The request is a line from the address of `shuttle` with a random port to `<PROBE_POD_IP>.9898`, and the first one has the flag `[S]` (SYN).

## Step 4: find the reply (check `capture-reply`)

The same file holds the answer of the server. Look for lines from `<PROBE_POD_IP>.9898` to the address of `shuttle`. The first has the flags `[S.]` (SYN-ACK), and the HTTP response follows with `[P.]`. A request with no reply would show the `[S]` line again and again and no `[S.]` line.

If the file holds no request or no reply, run the capture of Step 3 again; each run writes a new file.

## Step 5: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> A filter with the ClusterIP instead of the pod address misses the request on the `probe` side, because the destination there is already the pod address after DNAT.
>
> A capture without a filter also holds DNS, kubelet and API server traffic. The check accepts only TCP port 9898 packets in `/tmp/probe.pcap`.
>
> `kubectl debug node/...` creates a pod with a generated name, and its files go away with it. The capture must be in the pod `netcheck`.
>
> Start the capture before you send the request. A capture started afterwards holds nothing, and `tcpdump` waits until `timeout` ends it.
