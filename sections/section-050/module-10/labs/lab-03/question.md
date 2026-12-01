# Attach A Pod To An ipvlan Network

The cluster runs flannel as its default network and Multus. In namespace `starfleet-083-050-01-03`, the backend team needs a second network on the node interface `eth0` that adds no new MAC addresses to it.

1. Create the NetworkAttachmentDefinition `backend-net` with the `ipvlan` plugin on master `eth0` in mode `l2`, and `host-local` addresses from `192.168.90.0/24`.
2. Create the pod `gateway` (image `curlimages/curl:8.22.0`, command `sh -c "while true; do sleep 30; done"`) that asks for `backend-net` with the interface name `back0`. It runs with `back0` in `192.168.90.0/24` and `eth0` on the pod network.
3. Create the ConfigMap `ipvlan-check` with the key `back0-mac` (the MAC address of `back0` in `gateway`) and the key `node-mac` (the MAC address of `eth0` on the node that runs `gateway`).

Do not change flannel, Multus or the files on the nodes.
