# Summary

The CNI plugin hands out single pod addresses from the range of its node. With flannel, the main plugin is `bridge` and the IPAM plugin is `host-local`. The range comes from `subnet.env`, which flannel writes from `spec.podCIDR` of the node. `host-local` keeps one file per allocated address in `/var/lib/cni/networks/cbr0`. The file name is the address, and the file holds the container ID and the interface name. The plugin picks addresses loosely round-robin, starting after the address in `last_reserved_ip.0`, so state lives on the node and no other node is asked.

A `/24` node range has 254 usable addresses. One goes to the gateway, so 253 remain for pods, which is above the kubelet default of 110 pods per node. A smaller node mask can run out of addresses before the kubelet limit applies. When a range is full, the pod stays in `ContainerCreating`, and the event `FailedCreatePodSandBox` shows `no IP addresses available in range set`. Only that node is affected. Stale files, left behind when `DEL` never ran, hold addresses as well. Delete only the files whose address no pod on the node holds.

The pod network, the node network and the Service network must not overlap. The Service network is set with `--service-cluster-ip-range` on the API server, which allocates cluster IPs itself. Dynamic allocation uses the upper band of the range first, and you choose static addresses from the lower band, whose size is `min(max(16, range size / 16), 256)`. The ServiceCIDR `kubernetes` shows the range, and an IPAddress object names the Service that holds each address.

Key facts to remember:

- `host-local` records each address in a file named after the address.
- Capacity is the block size minus network, broadcast and gateway addresses.
- Exhaustion shows as `FailedCreatePodSandBox` on one node only.
- `spec.podCIDR` and `spec.clusterIP` cannot be changed in place.
- Pick static cluster IPs from the static band, and check them with `kubectl get ipaddress`.

<!-- astrona:playground:destroy -->
