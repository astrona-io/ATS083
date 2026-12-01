# Give Pods DNS Names With A Headless Service

Clients in `starfleet-083-040-01-02` must reach each crew pod (`nav` and `helm`, label `app: crew`) by a stable DNS name instead of its IP address.

1. Create a headless Service `crew` that selects `app: crew` and has a TCP port named `http` on 9898.
2. Pods `nav` and `helm` set `hostname` to their own name and `subdomain` to `crew`, and the EndpointSlice of `crew` lists both hostnames.
3. From pod `shuttle`, `http://nav.crew.starfleet-083-040-01-02.svc.cluster.local:9898/` is answered by `nav` and `http://helm.crew.starfleet-083-040-01-02.svc.cluster.local:9898/` by `helm`.

Keep the pod names, the label `app: crew`, the image `ghcr.io/stefanprodan/podinfo:6.15.0` and pod `shuttle` unchanged.
