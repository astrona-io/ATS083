# Repair Pod DNS Policies

Two client pods in `starfleet-083-040-01-01` cannot resolve the Service `probe`, and a new client in `outpost-083-040-01-01` needs a custom resolver.

1. Pod `shuttle` uses the cluster DNS (`dnsPolicy: ClusterFirst`) and gets status 200 from `http://probe:9898/`.
2. Pod `beacon` keeps `hostNetwork: true`, uses `dnsPolicy: ClusterFirstWithHostNet` and gets status 200 from `http://probe.starfleet-083-040-01-01.svc.cluster.local:9898/`.
3. Create pod `lookout` in `outpost-083-040-01-01` (image `curlimages/curl:8.22.0`, kept running) with `dnsPolicy: "None"` and a `dnsConfig` whose only nameserver is the ClusterIP of the Service `kube-dns`, whose first search domain is `starfleet-083-040-01-01.svc.cluster.local` and which sets the option `ndots` to `2`. It gets status 200 from `http://probe:9898/`.

Keep the pod names, namespaces and the image `curlimages/curl:8.22.0`. Do not change the Deployment `probe`, the Service `probe` or anything in `kube-system`.
