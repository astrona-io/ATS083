# IPAM Capstone

The platform team needs a new pod on the worker node, a fixed Service address for it, and a record of the cluster's address ranges. One leaked `host-local` reservation is still on the worker. Work in namespace `starfleet-083-020-cap`.

1. Create pod `latecomer` with label `app: latecomer` and image `ghcr.io/stefanprodan/podinfo:6.15.0` (port 9898). It runs on the worker node.
2. Create Service `relay` with `ipFamilyPolicy: PreferDualStack` and cluster IP `10.96.0.30`. It sends port 80 to `latecomer` on port 9898.
3. Remove every allocation file in `/var/lib/cni/networks/cbr0` on the worker whose address no pod holds. Keep the files of running pods.
4. Create ConfigMap `ipam-report` with keys `control-plane-cidr`, `worker-cidr` (the pod range of each node) and `service-cidr` (the range of ServiceCIDR `kubernetes`).

Do not change the Node objects, Deployment `probe` or the flannel configuration.
