# Release Leaked Pod Addresses

The worker node ran out of pod addresses after a container runtime crash, and the pods of Deployment `crew` in namespace `starfleet-083-020-02-01` stay in `ContainerCreating`. The `host-local` files in `/var/lib/cni/networks/cbr0` on the worker are the cause.

1. Get all 3 `crew` pods running on the worker node with addresses from its pod range.
2. Remove every allocation file on the worker whose address no pod holds.
3. Keep the allocation file of every pod that still runs on the worker.

Do not change Deployment `crew`, the Node objects or the flannel configuration.
