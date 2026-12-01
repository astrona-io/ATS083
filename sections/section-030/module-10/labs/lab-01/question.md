# Repair A Pod Interface From The Node

In namespace `starfleet-083-030-01-01`, the pod `shuttle` on the worker node can no longer reach the Service `probe`. Its network namespace was changed from the node.

1. Give `shuttle` one IPv4 default route via the `cni0` address of its node, on `eth0`.
2. Set the MTU of `eth0` in `shuttle` to the `FLANNEL_MTU` value of its node.
3. Make `shuttle` get HTTP 200 from `http://<probe ClusterIP>:9898/healthz`.
4. Create the ConfigMap `shuttle-path` in `starfleet-083-030-01-01` with the key `host-interface`: the name of the host end of the veth pair of `shuttle` on the node.

Repair the running pod: do not delete, recreate or restart `shuttle`, and do not change the `probe` Deployment or Service.
