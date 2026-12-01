# Repair A Service Selector And Target Port — Solution

You solve this lab by following the ordered checks from the reading: Service, endpoints, port, then the request. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

```sh
kubectl -n starfleet-083-040-02-01 get pods -o wide --show-labels
kubectl -n starfleet-083-040-02-01 get service probe -o yaml
kubectl -n starfleet-083-040-02-01 get endpointslices -l kubernetes.io/service-name=probe
```

The pods run and are ready, but the EndpointSlice has no endpoints. The Service selects `app: probe-v2`, a label no pod has, and its `targetPort` is 9999, a port nothing listens on.

Prove that the pod network itself works by calling one pod address straight from `shuttle`:

```sh
kubectl -n starfleet-083-040-02-01 get pods -l app=probe -o jsonpath='{.items[0].status.podIP}'
kubectl -n starfleet-083-040-02-01 exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://<POD_IP>:9898/
```

It prints `200`. Pod-to-pod traffic crosses the nodes fine, so the fault is in the Service.

## Step 2: fix the selector (check `service-selector`)

```sh
kubectl -n starfleet-083-040-02-01 patch service probe --type merge -p '{"spec":{"selector":{"app":"probe"}}}'
kubectl -n starfleet-083-040-02-01 get endpointslices -l kubernetes.io/service-name=probe -o wide
```

The EndpointSlice now lists both pod addresses. Requests still fail, because traffic goes to port 9999.

## Step 3: fix the target port (check `service-target-port`)

```sh
kubectl -n starfleet-083-040-02-01 patch service probe --type json -p '[{"op":"replace","path":"/spec/ports/0/targetPort","value":"http"}]'
```

`http` is the name of the container port 9898. The number 9898 works too.

## Step 4: test from both clients (checks `shuttle-reaches-probe` and `drifter-reaches-probe`)

```sh
kubectl -n starfleet-083-040-02-01 exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe:9898/
kubectl -n outpost-083-040-02-01 exec drifter -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-083-040-02-01:9898/
```

Both print `200`. `drifter` needs the namespace in the name, because its search list starts with its own namespace `outpost-083-040-02-01`.

## Step 5: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not relabel the Deployment to match the broken selector. The task fixes the Service, and the Deployment must stay unchanged.
>
> An EndpointSlice with endpoints does not prove the port is right. Endpoints follow the selector only, so check `targetPort` against the container port as well.
>
> A short name such as `probe` resolves only inside the Service's namespace. From another namespace, add the namespace to the name.
