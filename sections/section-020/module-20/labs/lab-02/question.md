# Give A Service A Static Cluster IP

Clients outside the cluster's DNS were configured with the address `10.96.0.20` for Service `lantern` in namespace `starfleet-083-020-02-02`. That address is still held by the retired Service `old-lantern`.

1. Free `10.96.0.20`: delete Service `old-lantern`.
2. Give Service `lantern` the cluster IP `10.96.0.20`. It keeps selector `app: lantern` and maps port 80 to target port 9898.
3. Create ConfigMap `service-network` with key `service-cidr` (the range of ServiceCIDR `kubernetes`) and key `static-band-end` (the last address of the static band of that range).

Do not change Deployment `lantern` or any other Service.
