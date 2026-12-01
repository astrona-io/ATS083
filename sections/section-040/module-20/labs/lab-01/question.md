# Repair A Service Selector And Target Port

Clients in two namespaces cannot reach the podinfo pods behind the Service `probe` in `starfleet-083-040-02-01`.

1. The Service `probe` selects both probe pods (label `app: probe`), and its EndpointSlice lists both pod addresses as ready.
2. The Service `probe` forwards port 9898 to the container port 9898 (by number or by the name `http`).
3. Pod `shuttle` gets status 200 from `http://probe:9898/` and from each probe pod address on port 9898.
4. Pod `drifter` in `outpost-083-040-02-01` gets status 200 from `http://probe.starfleet-083-040-02-01:9898/`.

Change only the Service `probe`. Keep the Deployment `probe`, its labels and replicas, and the client pods unchanged.
