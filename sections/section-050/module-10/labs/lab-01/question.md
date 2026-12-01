# Attach A Second Interface To A Pod

The cluster runs flannel as its default network and Multus. In namespace `starfleet-083-050-01-01`, a new pod needs a second interface on a node-local bridge network.

1. Create the NetworkAttachmentDefinition `side-net` with the `bridge` plugin, bridge name `side0`, and `host-local` IPAM with subnet `192.168.50.0/24`, `rangeStart` `192.168.50.10` and `rangeEnd` `192.168.50.50`.
2. Create the pod `tender` (image `curlimages/curl:8.22.0`, command `sh -c "while true; do sleep 30; done"`) that asks for `side-net` with the interface name `data0`.
3. `tender` must run with `data0` holding an address from that range, while `eth0` keeps its pod network address.

Do not change flannel, Multus or the files on the nodes.
