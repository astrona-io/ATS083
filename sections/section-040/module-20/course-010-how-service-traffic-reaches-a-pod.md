# How Service Traffic Reaches A Pod

A Service is a stable address in front of a changing set of pods. The address is virtual: no network interface owns it. Knowing what is real and what is virtual tells you where to look when a request fails.

On this page, you follow a request from a client pod to a server pod on another node. You see which objects hold the data for each step, and how the pod network carries the packet between the nodes.

## The objects that describe a Service

Three kinds of objects are involved:

- The **Service** holds the ClusterIP, the port that clients use, the `targetPort` on the pods and the **selector**, which is a set of labels.
- The **EndpointSlice** objects hold the addresses of the pods that match the selector and are ready. The control plane creates and updates them. They carry the label `kubernetes.io/service-name` with the name of the Service.
- The **pods** carry the labels and run the containers that listen on a port.

Look at them for the Service `probe`:

```sh
kubectl -n starfleet get service probe -o yaml
kubectl -n starfleet get endpointslices -l kubernetes.io/service-name=probe -o yaml
kubectl -n starfleet get pods --show-labels -o wide
```

## How the selector fills the endpoints

The EndpointSlice controller in the control plane watches Services and pods. For each Service with a selector, it lists the pods in the same namespace whose labels contain every key and value of the selector. Each matching pod becomes an endpoint with its pod address.

An endpoint carries three conditions:

- `ready` is true when the pod is ready. Only ready endpoints get normal traffic.
- `serving` is like `ready`, but it stays true while a ready pod shuts down.
- `terminating` is true while the pod is being deleted.

A Service can have more than one EndpointSlice. One slice holds up to 100 endpoints by default, and a dual-stack Service has separate slices for IPv4 and IPv6 addresses (the `addressType` field). That is why you find the slices of a Service by the label `kubernetes.io/service-name`, not by name.

If no pod matches, the EndpointSlice has no endpoints and the Service has nothing to forward to. A typing error in the selector causes no error message. The Service object looks normal, and the failure shows up only when a client sends a request. Read the endpoints in one line:

```sh
kubectl -n starfleet get endpointslices -l kubernetes.io/service-name=probe -o jsonpath='{range .items[*].endpoints[*]}{.addresses[0]} ready={.conditions.ready}{"\n"}{end}'
```

## The port mapping

The Service has a `port`, which is the port that clients use on the ClusterIP. It also has a `targetPort`, which is the port on the pod. The two may differ. If `targetPort` is a number, traffic goes to that port of the pod. If it is a name, the name must match a `name` in `containerPort` of the pod. If the pod does not listen on that port, the pod answers the connection with a reset.

## From ClusterIP to pod address

The ClusterIP is not assigned to any interface. Kube-proxy on each node watches Services and EndpointSlices and writes rules on the node. In the default mode these are iptables rules, in other modes they are IPVS or nftables rules. The rules match a packet to the ClusterIP and the Service port and rewrite the destination to one of the endpoint addresses, chosen at random. This rewrite is called destination NAT. It happens on the node of the client pod, before the packet leaves the node.

After the rewrite, the packet is an ordinary packet from one pod address to another pod address. If the target pod is on the same node, it goes through the local bridge. If it is on another node, the network plugin carries it.

## Pod-to-pod traffic across nodes

The Kubernetes network model has one rule that matters here: every pod gets its own IP address, and every pod can reach every other pod on any node by that address, without address translation. The network plugin makes this true.

Flannel, the plugin in the playground, gives each node its own slice of the pod network, the pod CIDR of the node. Read them:

```sh
kubectl get nodes -o custom-columns=NAME:.metadata.name,PODCIDR:.spec.podCIDR
```

A pod on the worker gets an address from the worker's slice. To reach it from the control-plane node, flannel wraps the packet in a VXLAN packet and sends it over the node network on UDP port 8472. The device `flannel.1` on each node does the wrapping and unwrapping. Each node has a route that sends the other node's pod CIDR to `flannel.1`.

![Diagram: shuttle on the control-plane node sends to the ClusterIP, kube-proxy rules rewrite it to a probe pod address on the worker, and flannel.1 carries the packet in VXLAN over UDP 8472](images/cross-node-path.svg)

The drawing shows the whole path. The address rewrite happens on the client's node, before flannel sees the packet. So the Service layer and the pod network fail in separate places, and you test them separately.

In the playground, every pod runs on the worker, because the control-plane node carries a taint that keeps ordinary pods away. To test across nodes, start a client on the control-plane node with a matching toleration:

```sh
kubectl -n starfleet run farside --image=curlimages/curl:8.22.0 --overrides='{"spec":{"nodeSelector":{"node-role.kubernetes.io/control-plane":""},"tolerations":[{"key":"node-role.kubernetes.io/control-plane","operator":"Exists","effect":"NoSchedule"}]}}' -- sh -c 'while true; do sleep 30; done'
kubectl -n starfleet get pods -o wide
```

The `NODE` column shows `farside` on the control-plane node and the `probe` pod on the worker.

## What the failure looks like

The same word, "the request failed", covers different results. The result tells you the layer:

- **Connection refused** means a packet reached a host and nothing listens on that port, or the Service has no endpoints and the node answers with a reject. With a Service that has no endpoints, kube-proxy rules reject the connection quickly.
- **Timeout** means that no answer came back. The packet was dropped or the route does not exist. A pod address that does not exist, a node that cannot reach another node and a rule that drops traffic give this result.
- **Reset after connect** means that the connection was made and the other side closed it, for example because the application is not ready or speaks another protocol.
- **HTTP error codes** such as 404 or 503 mean that the connection and the Service work and the application answered. They are not network faults.

## Readiness and rolling changes

The kubelet runs the readiness probe of each container. While the probe fails, the pod condition `Ready` is false and the pod is removed from the usable endpoints. This protects clients from a pod that is starting or overloaded. It also means that a Service can lose all of its endpoints when a probe fails on every pod, even though the pods are running. During a rolling update, old and new pods are endpoints at the same time until the new pods are ready.

The endpoints are updated by the control plane, so a change is not instant. A short delay after a label or selector change is normal. If a pod is deleted, the node rules are updated shortly after the endpoint is removed, and a few requests may still go to the old address in that time.

## Names between namespaces

A Service name is only unique inside a namespace. From another namespace, the short name does not work, and the client uses `probe.starfleet` or the full name. A Service in the namespace `default` is not found by the short name from `starfleet`. This is a resolution fact and not a network fault.

## Try it

Read the three objects of `probe` with the commands above and match the labels of the pods with the selector of the Service. Then read a pod address and send a request straight to the pod from `farside`, across the node boundary, without the Service:

```sh
kubectl -n starfleet get pods -l app=probe -o jsonpath='{.items[0].status.podIP}'
kubectl -n starfleet exec farside -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://<POD_IP>:9898/
kubectl -n starfleet exec farside -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe:9898/
```

Replace `<POD_IP>` with the address from the first command. When both requests print `200`, the Service layer and the pod network between the nodes are healthy. Keep `farside` for the next page.

## Common pitfalls

> [!WARNING]
> Do not change the Deployment to fix a Service whose selector is wrong, unless the labels of the pods are the real error. A Deployment that is edited to match a typing error in a Service rolls all pods and may break other Services that use the same labels. Compare both sides first and change the side that is wrong.
