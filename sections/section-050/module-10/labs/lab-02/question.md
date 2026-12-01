# Give Pods Static Addresses On A macvlan Network

The cluster runs flannel as its default network and Multus. In namespace `starfleet-083-050-01-02`, two pods need fixed addresses on a second network that sits on the node interface `eth0`.

1. Create the NetworkAttachmentDefinition `static-net` as a configuration list: the `macvlan` plugin on master `eth0` in mode `bridge` with `static` IPAM and the `ips` capability, followed by the `tuning` plugin with the `mac` capability.
2. Create the pod `beacon` that asks for `static-net` with the address `192.168.100.20/24` in the networks annotation.
3. Create the pod `marker` that asks for `static-net` with the address `192.168.100.21/24` and the MAC address `02:00:00:00:01:21`.

Both pods use image `curlimages/curl:8.22.0` and command `sh -c "while true; do sleep 30; done"`. Do not change flannel, Multus or the files on the nodes.
