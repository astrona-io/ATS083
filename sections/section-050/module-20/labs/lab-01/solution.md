# Repair Pods With Failed Attachments — Solution

Each pod fails for a different reason, and the pod events name it. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the failures

Find the pods that do not run, then read their events:

```sh
kubectl get pods -A | grep -v Running
kubectl -n outpost-083-050-02-01 describe pod ferry
kubectl -n starfleet-083-050-02-01 describe pod cutter
kubectl -n starfleet-083-050-02-01 describe pod skiff
```

Look for the `FailedCreatePodSandBox` events. Multus adds its own text in front of the plugin's error, so read to the end of each message. Then read the definitions themselves:

```sh
kubectl get network-attachment-definitions -A
kubectl -n starfleet-083-050-02-01 get network-attachment-definitions dock-net wharf-net -o jsonpath='{range .items[*]}{.metadata.name}{"\t"}{.spec.config}{"\n"}{end}'
```

Write down three causes. `ferry` asks for `side-net`, but that name has no definition in `outpost-083-050-02-01`. `dock-net` names the plugin `bridg`, and `/opt/cni/bin` has no such file. `wharf-net` has a comma before its last `}`, so its `spec.config` is not valid JSON.

## Step 2: give ferry a network it can find (check `ferry-attached`)

A short name in the annotation means "in the pod's own namespace". Either reference the other namespace with `starfleet-083-050-02-01/side-net`, or create a definition with the same name in `outpost-083-050-02-01`. A copy in the pod's namespace keeps working when Multus runs with namespace isolation, so this guide makes the copy.

Save this as `networkattachmentdefinition-side-net-outpost.yaml`:

```yaml
apiVersion: k8s.cni.cncf.io/v1
kind: NetworkAttachmentDefinition
metadata:
  name: side-net
  namespace: outpost-083-050-02-01
spec:
  config: '{"cniVersion": "1.0.0", "name": "side-net", "type": "bridge", "bridge": "side0", "ipam": {"type": "host-local", "subnet": "192.168.60.0/24"}}'
```

Apply it, then create `ferry` again so that Multus reads the network on a fresh start. Save the pod as `pod-ferry.yaml`:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: ferry
  namespace: outpost-083-050-02-01
  annotations:
    k8s.v1.cni.cncf.io/networks: side-net
spec:
  containers:
  - name: client
    image: curlimages/curl:8.22.0
    command: ["sh", "-c", "while true; do sleep 30; done"]
```

```sh
kubectl apply -f networkattachmentdefinition-side-net-outpost.yaml
kubectl -n outpost-083-050-02-01 delete pod ferry
kubectl apply -f pod-ferry.yaml
```

## Step 3: fix the plugin name in dock-net (check `dock-net-fixed`)

Save this as `networkattachmentdefinition-dock-net.yaml`:

```yaml
apiVersion: k8s.cni.cncf.io/v1
kind: NetworkAttachmentDefinition
metadata:
  name: dock-net
  namespace: starfleet-083-050-02-01
spec:
  config: '{"cniVersion": "1.0.0", "name": "dock-net", "type": "bridge", "bridge": "dock0", "ipam": {"type": "host-local", "subnet": "192.168.70.0/24"}}'
```

```sh
kubectl apply -f networkattachmentdefinition-dock-net.yaml
```

## Step 4: start cutter again (check `cutter-attached`)

Save `cutter` as `pod-cutter.yaml`, with the same content as `ferry` but `name: cutter`, `namespace: starfleet-083-050-02-01` and the annotation value `dock-net`. Then recreate it:

```sh
kubectl -n starfleet-083-050-02-01 delete pod cutter
kubectl apply -f pod-cutter.yaml
```

## Step 5: fix the JSON of wharf-net and start skiff again (check `skiff-attached`)

The API server stores `spec.config` as a plain string and does not check the JSON. Save the corrected definition as `networkattachmentdefinition-wharf-net.yaml`:

```yaml
apiVersion: k8s.cni.cncf.io/v1
kind: NetworkAttachmentDefinition
metadata:
  name: wharf-net
  namespace: starfleet-083-050-02-01
spec:
  config: '{"cniVersion": "1.0.0", "name": "wharf-net", "type": "bridge", "bridge": "wharf0", "ipam": {"type": "host-local", "subnet": "192.168.75.0/24"}}'
```

Save `skiff` as `pod-skiff.yaml` the same way, with the annotation value `wharf-net`, then apply both:

```sh
kubectl apply -f networkattachmentdefinition-wharf-net.yaml
kubectl -n starfleet-083-050-02-01 delete pod skiff
kubectl apply -f pod-skiff.yaml
```

## Step 6: test the result

Wait for the pods, then read the second interface that Multus reports for each:

```sh
kubectl -n outpost-083-050-02-01 wait --for=condition=Ready pod/ferry --timeout=180s
kubectl -n starfleet-083-050-02-01 wait --for=condition=Ready pod/cutter pod/skiff --timeout=180s
kubectl -n outpost-083-050-02-01 exec ferry -- ip -4 addr show dev net1
kubectl -n starfleet-083-050-02-01 exec cutter -- ip -4 addr show dev net1
kubectl -n starfleet-083-050-02-01 exec skiff -- ip -4 addr show dev net1
kubectl -n starfleet-083-050-02-01 exec shuttle -- curl -s -o /dev/null -w '%{http_code}\n' http://probe:9898/healthz
```

The addresses come from `192.168.60.0/24`, `192.168.70.0/24` and `192.168.75.0/24`, and the last command prints `200`.

## Step 7: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Fixing the definition does not fix a pod that already exists: Multus reads the annotation and the definition when it builds the pod sandbox. Delete the pod and create it again so the result does not depend on retries.
>
> Do not move `ferry` to another namespace or rename a network to make the error go away. The checks look for the same names.
>
> `kubectl apply` accepts broken JSON in `spec.config`. Parse it yourself, for example with `python3 -m json.tool`, before you apply it.
