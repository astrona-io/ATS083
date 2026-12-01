# Remove Node Rules That Drop Service Traffic

In namespace `starfleet-083-030-02-01`, requests from the pod `shuttle` to the Service `probe` on port 9898 time out. Two rules added by hand on the worker node drop the traffic.

1. Create the ConfigMap `node-firewall` in `starfleet-083-030-02-01` with the key `iptables-backend`: the backend that `iptables -V` reports on the worker node (`nf_tables` or `legacy`).
2. Remove the iptables rule that drops TCP port 9898 from the worker node.
3. Remove the nftables rule that drops TCP port 9898 from the worker node.
4. Make `shuttle` get HTTP 200 from `http://<probe ClusterIP>:9898/healthz`.

Do not flush or delete the rules of kube-proxy or flannel, and do not change the `probe` Deployment, the Service or `shuttle`.
