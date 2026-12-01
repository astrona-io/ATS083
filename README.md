<p align="center">
  <a href="https://astrona.io/courses/certified-kubernetes-network-engineer-ckne">
    <img src="https://astrona.io/courses/certified-kubernetes-network-engineer-ckne/domains/ATS083.svg" alt="ATS083: Core Infrastructure and CNI, part of the Certified Kubernetes Network Engineer course on Astrona" width="100%">
  </a>
</p>

# Certified Kubernetes Network Engineer (CKNE) - Core Infrastructure and CNI (ATS083)

Learn how pods get their network: the Container Network Interface (CNI), pod addresses, the Linux tools that show each packet, and pods with more than one interface. This course covers the Core Infrastructure and CNI domain of the Certified Kubernetes Network Engineer (CKNE) exam, which is 15% of the score.

You read how each part works, try it in your own playground, and then prove it in a graded lab. Take the course on [Astrona](https://astrona.io/courses/certified-kubernetes-network-engineer-ckne).

## What you will learn

**CNI plugins.** See how the container runtime finds and calls a CNI plugin, install a network plugin and change its plugin chain.

- How The Runtime Finds And Calls A CNI Plugin
- Installing A Network Plugin On A Cluster

**IPAM and pod CIDRs.** Follow a pod address from the cluster range to the node range to the pod, for IPv4 and dual-stack clusters.

- Pod CIDR Allocation To Nodes
- IPAM In The CNI Plugin

**Linux tools.** Read pod interfaces and routes with `ip`, Service rules with `iptables` and `nft`, and live packets with `tcpdump`.

- Inspecting Pod Network Interfaces With ip
- Packet-level Tools: iptables, nftables And tcpdump

**Pod connectivity.** Troubleshoot name resolution inside a pod and traffic between pods.

- Troubleshooting Pod DNS
- Troubleshooting Pod-to-Pod Connectivity

**Multi-interface pods.** Give a pod a second interface with Multus and fix attachments that fail.

- Multus And Network Attachment Definitions
- Troubleshooting Secondary Interfaces

## How the course works

- **Reading pages** explain one idea at a time, with real commands and output.
- **Playgrounds** are private, ungraded environments for following along. They run on kind (Kubernetes in Docker) with flannel as the network plugin.
- **Labs** give you an exam-style task in a fresh environment and grade the result.
- **Knowledge checks** close each section with a short quiz, and a final quiz covers the whole domain.

You start playgrounds and labs with the `astrona` CLI, and work in a browser workspace with a terminal ready to use.

## Contributing

Found a mistake or want to improve something? See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

Created by Astrona.io. Course content is licensed under [CC BY-NC-SA 4.0](LICENSE-CONTENT), and code under [AGPL v3](LICENSE). See [NOTICE](NOTICE) for details.
