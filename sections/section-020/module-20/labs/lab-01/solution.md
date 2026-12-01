# Release Leaked Pod Addresses — Solution

You solve this lab by deleting the stale allocation files on the worker. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: confirm the cause

Read the events of one `crew` pod:

```sh
kubectl -n starfleet-083-020-02-01 get pods -l app=crew -o wide
kubectl -n starfleet-083-020-02-01 describe pod -l app=crew | grep -m1 -A2 FailedCreatePodSandBox
```

The message ends with `no IP addresses available in range set`, so the IPAM plugin of the worker has no free address.

## Step 2: list the addresses that pods really hold

List the pods on the worker with their addresses. Pods that use the host network show the node address and own no file:

```sh
worker=$(kubectl get nodes -l '!node-role.kubernetes.io/control-plane' -o jsonpath='{.items[0].metadata.name}')
kubectl get pods -A --field-selector spec.nodeName="$worker" -o custom-columns=NAME:.metadata.name,HOSTNET:.spec.hostNetwork,IP:.status.podIP
```

Keep the addresses in the `IP` column of the rows where `HOSTNET` is `<none>`.

## Step 3: remove the stale files (checks `stale-files-removed` and `live-files-kept`)

Start a debug pod on the worker. It shares the network of the node, so it needs no address from the range:

```sh
kubectl debug node/"$worker" -it --image=busybox:1.37.0 -- sh
```

Inside the debug pod, list the files and delete every file whose name is not one of the addresses from step 2. Replace the addresses in `keep` with your own list:

```sh
cd /host/var/lib/cni/networks/cbr0
keep="10.244.1.2 10.244.1.3"
for file in *.*.*.*; do
  case " $keep " in *" $file "*) ;; *) rm "$file" ;; esac
done
ls
exit
```

Only your listed addresses, `last_reserved_ip.0` and the lock file remain.

## Step 4: let the crew pods start (check `crew-running`)

The kubelet retries the failed sandboxes on its own. Wait for the rollout:

```sh
kubectl -n starfleet-083-020-02-01 rollout status deployment/crew --timeout=300s
kubectl -n starfleet-083-020-02-01 get pods -l app=crew -o wide
```

All 3 pods run on the worker, with addresses from its range. Delete the debug pod with `kubectl delete pod` and its name from `kubectl get pods`.

## Step 5: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not delete the whole directory. The files of running pods protect their addresses; without them the plugin can hand an address that is in use to a `crew` pod.
>
> Do not scale `crew` down or move it to the control plane. The task is to free the worker range, and the check requires the Deployment unchanged.
>
> Do not look for the address inside a file. The file name is the address; the content is the ID of the owning sandbox.
