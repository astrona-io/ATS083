# Trace And Repair A Broken Pod Path

In namespace `starfleet-083-030-cap`, the pod `shuttle` cannot reach the Service `probe` on port 9898. Two faults on the worker node break the path.

1. Give `shuttle` one IPv4 default route via the `cni0` address of its node, on `eth0`.
2. Remove the nftables rule on the worker node that drops TCP port 9898.
3. Make `shuttle` get HTTP 200 from `http://<probe ClusterIP>:9898/healthz`.
4. Create the pod `netcheck` in `starfleet-083-030-cap` with the image `nicolaka/netshoot:v0.14` and the host network, on the worker node. In it, save a capture to `/tmp/probe.pcap` that holds a reply from the `probe` pod on port 9898 to `shuttle`.

Repair the running `shuttle` pod: do not recreate it. Do not flush the rules of kube-proxy or flannel, and do not change the `probe` Deployment or Service.
