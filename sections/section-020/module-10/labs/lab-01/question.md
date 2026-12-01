# Pin Pods To Node Pod Ranges

The platform team wants proof that the node IPAM controller gave each node its own pod range, and that pods take their address from the range of the node they run on. Work in namespace `starfleet-083-020-01-01`.

1. Create pod `relay-worker` with image `ghcr.io/stefanprodan/podinfo:6.15.0` that runs on the worker node (the node without the control-plane role).
2. Create pod `relay-cp` with the same image that runs on the control-plane node.
3. Create ConfigMap `node-ranges` with one key per node: the key is the node name, the value is the pod range from the Node object, for example `10.244.0.0/24`.

Both pods must use the pod network, not the host network. Do not change any Node object.
