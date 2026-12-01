# Playground Guide: Troubleshooting Pod-to-Pod Connectivity

This playground is a `kind` cluster with two nodes, Kubernetes v1.37 and the flannel network plugin. Everything works at the start. There is no task and no grading. Each lesson page tells you which commands to run.

Connect to it first:

```sh
export KUBECONFIG="$(astrona kubeconfig ats-083-playground-040-02)"
```

The `starfleet` namespace runs a `probe` Deployment and a `probe` Service (podinfo on port 9898) and a `shuttle` client pod with `curl`. The `outpost` namespace runs a `drifter` client pod. All these pods run on the worker node. The control-plane node has a taint that keeps ordinary pods away.

Useful commands while you work:

- `kubectl -n starfleet get pods -o wide` shows the address and the node of each pod.
- `kubectl -n starfleet get endpointslices -l kubernetes.io/service-name=probe` lists the endpoints of the Service.
- `kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe:9898/` sends a request with a five second limit.
- `kubectl get nodes -o custom-columns=NAME:.metadata.name,PODCIDR:.spec.podCIDR` shows the pod CIDR of each node.

A refused connection means a host answered and nothing listens on that port, or the Service has no endpoints. A timeout means no answer came back.

> [!WARNING]
> Two pods on the same node do not test the path between nodes. Check the `NODE` column before you trust a cross-node result.
