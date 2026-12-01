# Remove A Stale CNI Configuration From A Node

In namespace `starfleet-083-010-01-01`, the pod `shuttle` on the worker node stays in `ContainerCreating`. A leftover file in the worker node's CNI configuration directory makes the container runtime call a plugin that is not installed.

1. Make `10-flannel.conflist` the first CNI configuration file in `/etc/cni/net.d` on the worker node. It must still call `flannel` and then `portmap`.
2. Keep the stale file: move `05-old-net.conflist` unchanged to `/root/cni-backup/` on the worker node.
3. Get `shuttle` running on the worker node with an address from that node's pod range.
4. `shuttle` must get HTTP 200 from the Service `probe` on port 9898.

Do not change the flannel ConfigMap, the flannel DaemonSet or the `probe` Deployment, and do not move `shuttle` to another node.
