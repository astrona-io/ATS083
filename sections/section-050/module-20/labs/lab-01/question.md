# Repair Pods With Failed Attachments

Three pods that ask Multus for a second network never start, while the default network works. Find why each attachment fails and repair it.

1. The pod `ferry` in namespace `outpost-083-050-02-01` must run with a second interface on `side-net` (bridge `side0`, `192.168.60.0/24`), which today exists only in `starfleet-083-050-02-01`.
2. The NetworkAttachmentDefinition `dock-net` in `starfleet-083-050-02-01` must use the `bridge` plugin with bridge `dock0` and `host-local` addresses from `192.168.70.0/24`.
3. The pod `cutter` in `starfleet-083-050-02-01` must run with a `dock-net` address.
4. The NetworkAttachmentDefinition `wharf-net` must describe bridge `wharf0` with `192.168.75.0/24`, and the pod `skiff` must run with an address from it.

Keep the pod names, namespaces and network names. `shuttle` must still reach `probe` on port `9898`. Do not change flannel, Multus or the files on the nodes.
