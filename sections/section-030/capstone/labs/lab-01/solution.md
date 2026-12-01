# Trace And Repair A Broken Pod Path — Solution

You solve this lab in two places: in a shell on the worker node for the two faults, and in a pod on the host network for the capture. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

Find the node of the pods, note the addresses, and try the request that fails:

```sh
kubectl -n starfleet-083-030-cap get pods -o wide
PROBE_IP=$(kubectl -n starfleet-083-030-cap get service probe -o jsonpath='{.spec.clusterIP}')
kubectl -n starfleet-083-030-cap exec shuttle -- ip route
kubectl -n starfleet-083-030-cap exec shuttle -- curl -s --max-time 5 "http://$PROBE_IP:9898/healthz"
```

`ip route` in the pod shows no `default` line, so the request fails at once with "Network is unreachable". That is the first fault. The second fault stays hidden until the first one is fixed: then the request times out instead.

## Step 2: create the capture pod (check `capture-saved`)

The kind node has no `tcpdump`. A pod with `hostNetwork: true` uses the network namespace of its node, so `tcpdump` in that pod sees every interface of the node: `cni0`, `flannel.1` and the host end of each pod's veth pair. The control-plane node is tainted, so the pod runs on the worker node like the other pods.

Save this as `pod-netcheck.yaml`:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: netcheck
  namespace: starfleet-083-030-cap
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

Then check the result:

```sh
kubectl -n starfleet-083-030-cap wait --for=condition=Ready pod/netcheck --timeout=180s
kubectl -n starfleet-083-030-cap get pod netcheck -o wide
```

The `NODE` column must match the node of `shuttle`.

## Step 3: repair the default route of shuttle (check `shuttle-route`)

The `shuttle` container has no `NET_ADMIN` capability, so you change its route from the node. Open a node shell:

```sh
kubectl debug node/<WORKER_NODE> -it --profile=sysadmin --image=busybox:1.37.0 -- chroot /host bash
```

In the node shell, find the process ID of the `shuttle` container with `crictl`, read the gateway (the `cni0` address), and add the route in the pod's network namespace with `nsenter`:

```sh
POD_ID=$(crictl pods --name '^shuttle$' --namespace '^starfleet-083-030-cap$' --state ready -q)
CONTAINER_ID=$(crictl ps --pod "$POD_ID" --name '^client$' -q)
PID=$(crictl inspect "$CONTAINER_ID" | jq -r .info.pid)
GATEWAY=$(ip -4 -o addr show dev cni0 | awk '{print $4}' | cut -d/ -f1)
nsenter -t "$PID" -n ip route replace default via "$GATEWAY" dev eth0
nsenter -t "$PID" -n ip route show default
```

The last command must print one line, `default via <GATEWAY> dev eth0`.

## Step 4: remove the nftables rule (check `node-rule-removed`)

Stay in the node shell. `iptables-save` does not show rules that were added with `nft`, so list the nftables tables:

```sh
nft list tables
nft list table inet node-guard
```

The table `inet node-guard` has a base chain on the `forward` hook with `tcp dport 9898 drop`. After kube-proxy's DNAT, the request from `shuttle` is routed through the node to the `probe` pod, so this hook drops it. The table belongs to nothing else, so delete it whole:

```sh
nft delete table inet node-guard
```

Leave the node shell with `exit`.

## Step 5: test the Service and capture the reply (checks `service-reachable` and `capture-saved`)

Start the capture in the background. `-i any` listens on every interface of the node, the filter keeps only packets to or from the `probe` pod on port 9898, `-U` writes each packet to the file at once, and `timeout 20` stops `tcpdump` if fewer than ten packets arrive:

```sh
PROBE_POD_IP=$(kubectl -n starfleet-083-030-cap get pods -l app=probe -o jsonpath='{.items[0].status.podIP}')
kubectl -n starfleet-083-030-cap exec netcheck -- timeout 20 tcpdump -i any -nn -U -c 10 -w /tmp/probe.pcap "tcp port 9898 and host $PROBE_POD_IP" &
sleep 3
kubectl -n starfleet-083-030-cap exec shuttle -- curl -s -o /dev/null -w '%{http_code}\n' --max-time 5 "http://$PROBE_IP:9898/healthz"
wait
```

The `curl` command must print `200`. Now read the capture:

```sh
kubectl -n starfleet-083-030-cap exec netcheck -- tcpdump -nn -r /tmp/probe.pcap
```

Look for lines in the form `<PROBE_POD_IP>.9898 > <SHUTTLE_IP>.<port>`: those are the replies of the `probe` pod. The request from `shuttle` appears with the ClusterIP as destination where it enters the node, and with the pod IP of `probe` after DNAT. Remove the debug pod that `kubectl debug` left in the `default` namespace with `kubectl delete pod -n default <NODE_DEBUGGER_POD>`.

## Step 6: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not delete or restart `shuttle`. A new pod gets a fresh default route, but the checks compare the pod's UID with the one from the start of the lab, so a new pod fails the route, Service and capture checks.
>
> Do not run `nft flush ruleset` or `iptables -F`. With the `nf_tables` backend, kube-proxy's rules live in nftables tables too, and the checks fail while the nat table has no `KUBE-SERVICES` rules.
>
> Capture after both faults are fixed. A capture taken while the route is missing holds no packet at all, and one taken while the nftables rule still drops the request holds no reply from `probe`.
>
> Without `hostNetwork: true`, `tcpdump` in `netcheck` sees only the pod's own `eth0`, never the traffic between `shuttle` and `probe`.
