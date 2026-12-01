# Request Dual-Stack Services On A Single-Stack Cluster

The cluster has only IPv4 today, but the team wants Services that take an IPv6 address on their own once the cluster becomes dual-stack. Work in namespace `starfleet-083-020-01-02`.

1. Create ClusterIP Service `beacon` that selects `app: beacon`, maps port 80 to target port 9898 and asks for dual-stack where available, so it is created on this cluster.
2. Change the existing Service `lantern` to the same IP family policy. Keep the Service and its cluster IP.
3. Create ConfigMap `family-report` with key `worker-pod-cidrs` (every pod range of the worker node, comma-separated) and key `shuttle-pod-ips` (every address of pod `shuttle`, comma-separated), read from the list fields of the objects.

Do not delete or create any other object.
