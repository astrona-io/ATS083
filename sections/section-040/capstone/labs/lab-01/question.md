# Repair Pod Connectivity End To End

No client can reach the podinfo pods behind the Service `probe` in `starfleet-083-040-cap`. More than one fault is involved.

1. The Service `probe` selects both probe pods, forwards to the container port 9898, and its EndpointSlice lists both pod addresses as ready.
2. Pod `shuttle` uses `dnsPolicy: ClusterFirst` with no custom `dnsConfig` and gets status 200 from `http://probe:9898/`.
3. Pod `beacon` keeps `hostNetwork: true`, uses `dnsPolicy: ClusterFirstWithHostNet` and gets status 200 from `http://probe.starfleet-083-040-cap.svc.cluster.local:9898/`.
4. Pod `drifter` in `outpost-083-040-cap` gets status 200 from `http://probe.starfleet-083-040-cap.svc.cluster.local:9898/`.

Keep the pod names, namespaces, node placement and the image `curlimages/curl:8.22.0`. Do not change the Deployment `probe` or anything in `kube-system`.
