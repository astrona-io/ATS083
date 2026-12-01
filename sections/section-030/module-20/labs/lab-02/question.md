# Capture A Service Request And Reply With tcpdump

In namespace `starfleet-083-030-02-02`, the pod `shuttle` reaches the Service `probe` on port 9898. The team wants a saved packet capture from the worker node that proves the request reaches the `probe` pod and the reply comes back.

1. Create the pod `netcheck` in `starfleet-083-030-02-02` with the image `nicolaka/netshoot:v0.14` and the host network, on the worker node. It keeps running.
2. In `netcheck`, save a capture to `/tmp/probe.pcap` that holds only TCP port 9898 packets, among them a request from `shuttle` to the address of the `probe` pod on port 9898.
3. The same capture holds a reply from the `probe` pod on port 9898 to `shuttle`.

Do not change the `probe` Deployment, the Service or `shuttle`, and do not change the rules of kube-proxy or flannel.
