# Diagnosing Connection Failures

A failed request says little by itself. This page gives a fixed order of checks for a request to a Service or a pod that fails. Each check either clears one layer or finds the fault. Run the checks in order and stop at the first one that fails.

![Diagram: the ordered checks, from name versus address, through endpoints, target port, pod address on the same and on another node, localhost in the server pod, to network policies](images/ordered-connectivity-checks.svg)

The commands use the playground objects. Replace the names with your own. The cross-node checks use the pod `farside` from the previous page. If you did not keep it, create it again with the command there.

## Step 1: Test the name and the address separately

First check whether the name is the problem. Send the request to the ClusterIP of the Service:

```sh
kubectl -n starfleet get service probe -o jsonpath='{.spec.clusterIP}'
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://<CLUSTER_IP>:9898/
```

If the request works with the address and fails with the name, the fault is DNS. Go to the module **Troubleshooting Pod DNS**. If it fails with both, continue with step 2.

## Step 2: Check the endpoints

```sh
kubectl -n starfleet describe service probe
kubectl -n starfleet get endpointslices -l kubernetes.io/service-name=probe
```

The output of `describe` lists `Selector`, `Port`, `TargetPort` and `Endpoints`. If the endpoints are empty, the Service has no pod to send traffic to. There are three causes:

- The selector matches no pod. Read the pod labels with `kubectl -n starfleet get pods --show-labels` and compare each key and value with the selector.
- The pods match but are not ready. Read the `READY` column with `kubectl -n starfleet get pods` and the events with `kubectl -n starfleet describe pod <name>`.
- The pods are in another namespace. A Service selects only pods in its own namespace.

## Step 3: Check the target port

If the endpoints exist, compare the `targetPort` of the Service with the port the container listens on:

```sh
kubectl -n starfleet get service probe -o jsonpath='{.spec.ports}'
kubectl -n starfleet get pods -l app=probe -o jsonpath='{.items[0].spec.containers[0].ports}'
```

The `containerPort` field in the pod is documentation only. The real port is the one the process listens on. If `targetPort` is a name, such as `http`, the pod must have a container port with that name. A wrong `targetPort` gives a refused connection, because the packet reaches the pod and nothing listens on that port.

## Step 4: Bypass the Service and test the pod

Send the request straight to a pod address, without the Service:

```sh
kubectl -n starfleet get pods -o wide
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://<POD_IP>:9898/
```

If this works and the request through the Service does not, the fault is in the Service objects or in the node rules of kube-proxy. If this also fails, the fault is in the pod or in the pod network, and the Service is not the cause.

## Step 5: Compare same node and other node

The `NODE` column of `kubectl get pods -o wide` shows where each pod runs. Send the same request from a client on the same node as the server and from a client on another node:

```sh
kubectl -n starfleet exec farside -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://<POD_IP>:9898/
```

If the request works on the same node and times out across nodes, the fault is the path between the nodes: the overlay of the network plugin, a firewall that drops UDP 8472, or a missing route. If it fails in both cases, the fault is in the pod itself.

To place a client on a chosen node, give the pod a `nodeSelector` on the label `kubernetes.io/hostname` with the node name from `kubectl get nodes`. A control-plane node also needs a toleration for its taint, as `farside` has.

## Step 6: Ask the server pod itself

Check whether the application answers inside its own pod:

```sh
kubectl -n starfleet logs deployment/probe
kubectl -n starfleet exec deployment/probe -- wget -q -O- -T 5 http://127.0.0.1:9898/readyz
```

The second command needs `wget` in the image. If the image has no such tool, read the logs or use a debug container with `kubectl debug`. If the application answers on localhost but not from another pod, the problem lies between the pods. If it does not answer on localhost either, the application is the problem.

## Step 7: Check for rules that drop traffic

NetworkPolicy objects can drop traffic:

```sh
kubectl get networkpolicy -A
```

The flannel plugin in the playground does not enforce NetworkPolicy, so a policy there has no effect. With a plugin that enforces policies, a policy that selects the client or the server pod can drop the traffic and cause a timeout.

## Step 8: Change one thing and test again

Change one field and repeat the failing request. For a Service with a wrong selector, set the right one:

```sh
kubectl -n starfleet set selector service probe app=probe
```

For a wrong port, change `targetPort` with `kubectl -n starfleet edit service probe`. The control plane updates the EndpointSlice within a short time. Read it again before you test the request.

## Reading the result

| Result | Where to look |
| --- | --- |
| Name fails, address works | The pod DNS settings and the cluster DNS |
| Refused at once, no endpoints | The selector and the readiness of the pods |
| Refused at once, endpoints exist | The `targetPort` and the port the process listens on |
| Timeout through the Service and by pod address | The pod network or a drop rule |
| Timeout only across nodes | The path between the nodes |
| HTTP 404 or 503 | The application |

## Try it

Break the Service in the playground, then find the fault with the steps above. Set the selector to a label that no pod has:

```sh
kubectl -n starfleet set selector service probe app=nobody
```

Run steps 1 to 3, and note how the endpoints and the result of the request change. Then set the selector back to `app=probe`. When you are done, delete `farside`:

```sh
kubectl -n starfleet delete pod farside
```

## Common pitfalls

> [!WARNING]
> One working request does not prove that the Service works for every client. The node rules pick one endpoint per connection, so one broken endpoint fails only some requests. When failures come and go, repeat the request several times and test each endpoint address.
>
> Do not change the Deployment labels to match a wrong Service selector. That rolls every pod and can break other Services that use the same labels. Compare both sides and change the side that is wrong.
>
> Two pods on the same node do not test the path between nodes. Check the `NODE` column before you trust a cross-node result.
