# Summary

A Service sends traffic to pods through three objects: the Service with its selector and `targetPort`, the EndpointSlices that the control plane fills with the addresses of matching pods, and the rules that kube-proxy writes on each node. The ClusterIP is virtual. The node of the client rewrites it to a pod address before the packet leaves the node.

A selector that matches no pod gives a Service with no endpoints and no error message. A wrong `targetPort` gives endpoints that refuse the connection. A pod that is not ready has the endpoint condition `ready: false` and gets no traffic.

After the rewrite, the packet goes from one pod address to another. Flannel gives each node its own pod CIDR and carries packets between nodes in VXLAN over UDP port 8472, through the device `flannel.1`. The Service layer and the pod network fail in separate places, and a request by pod address separates them.

The order of checks is: test the name and the address separately, read the endpoints, compare the target port, send the request to a pod address, compare a client on the same node with a client on another node, ask the server pod on localhost, and check network policies. Change one thing at a time and test again.

Key facts to remember:

- Find the slices of a Service with the label `kubernetes.io/service-name=<service>`.
- Empty endpoints mean the selector, the readiness or the namespace is wrong.
- A named `targetPort` must match a named container port.
- A refused connection points to the Service or the port, a timeout to the network or a drop rule, an HTTP error code to the application.
- A cross-node test needs a client on another node. Use a `nodeSelector`, plus a toleration for a control-plane node.

<!-- astrona:playground:destroy -->
