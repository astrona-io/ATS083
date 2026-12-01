# Installing and Configuring CNI Plugins

Picture a new Kubernetes cluster where the control plane runs, but every node reports `NotReady` and CoreDNS waits in `Pending`. Nothing is wrong with the nodes or the images. The cluster simply has no network plugin yet. To fix faults like this, you need to know how a node finds its network plugin and what that plugin must do.

A Container Network Interface (CNI) plugin is a program on each node that gives a pod its network interface and address. The container runtime, not the kubelet, finds the plugin through files in `/etc/cni/net.d`, runs the binary from `/opt/cni/bin` and reads the result. A network plugin installer such as flannel puts both the file and the binary on every node.

In this section, you learn how the runtime reads a CNI configuration and calls each plugin, why a node stays `NotReady` without one, and how to install, verify and change a network plugin on a real cluster.

## What you will learn

The section moves from a single plugin call up to a whole cluster:

- **How The Runtime Finds And Calls A CNI Plugin.** How the runtime picks a configuration file, builds a plugin chain and calls each binary, what the CNI operations return, and how the specification versions, error codes and garbage collection work.
- **Installing A Network Plugin On A Cluster.** Why nodes stay `NotReady` without a plugin, how to install and verify flannel, and how to add a plugin such as `bandwidth` to the chain that flannel installs.

## How this section works

Each module has its own playground: a private two-node `kind` cluster that runs Kubernetes v1.37. Start it from the first page of the module and keep it running while you read, because every page has commands to try.

When a page teaches a skill you can be graded on, a lab comes right after it. A lab gives you a short task in a fresh cluster and checks your result. Each module ends with a summary, and the section ends with a capstone lab and a short knowledge check.

## By the end of this section

You will be able to:

- find the CNI configuration and plugin binaries on a node and say which file the runtime uses;
- read a `.conflist` file and predict the order of the plugin calls for `ADD`, `DEL` and `CHECK`;
- remove a stale configuration file that hides the working one;
- explain why a node reports `NotReady` and which pods still run without a network plugin;
- install flannel from a pinned manifest and prove that pods on different nodes reach each other;
- add the `bandwidth` plugin to the flannel chain, roll it out to every node and give a pod a bandwidth limit.
