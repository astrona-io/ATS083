# Multi-interface Capstone

Two teams need second networks. The pod `relay` never started, and the backend team has no network yet.

1. The pod `relay` in namespace `starfleet-083-050-cap` must ask for the existing NetworkAttachmentDefinition `uplink-net` and run with an address from `192.168.80.0/24` on its second interface.
2. In namespace `outpost-083-050-cap`, create the NetworkAttachmentDefinition `backend-net` with the `ipvlan` plugin on master `eth0` in mode `l2`, and `host-local` addresses from `192.168.90.0/24`.
3. Create the pod `gateway` in `outpost-083-050-cap` (image `curlimages/curl:8.22.0`, command `sh -c "while true; do sleep 30; done"`) that asks for `backend-net` with the interface name `back0`, and make it run.

Keep `relay` in its namespace and keep `uplink-net` unchanged. `shuttle` must still reach `probe` on port `9898`. Do not change flannel, Multus or the files on the nodes.
