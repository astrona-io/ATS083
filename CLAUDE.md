# Writing style for this repo

All study text here (course pages, lab docs, READMEs, comments in YAML and
scripts) is for people learning a technical subject, often for a
certification exam. Many of them are not native English speakers and have no
university degree.

## Technical documentation in plain English

This is technical documentation. Say exactly what the system does, with the
real technical terms, in clear and simple English. Never hide a concept
behind a metaphor, a made-up name or a vague word: the reader must learn the
words they will meet in the product, the logs and the exam.

Strict guidelines:

1. Use the correct technical term every time (request, response, pod,
   namespace, Service, sidecar proxy, certificate, mTLS, JWT, listener). The
   first time a term appears in a file, define it in one plain sentence that
   says what it is and what it does. Spell out every acronym on first use.
2. No metaphors or analogies in explanations. Not "the communications
   officer", but "the sidecar proxy (Envoy)"; not "a signal", but "a
   request"; not "the planet", but "the namespace".
3. Simple sentences. Target a Flesch-Kincaid Grade Level of 8 or 9 for the
   prose around the terms. Keep sentences direct; split long sentences into
   two. No corporate buzzwords.
4. Use short paragraphs (max 3-4 sentences per paragraph).
5. Use the active voice ("istiod sends the configuration", not "the
   configuration is sent").

## How this applies to course material

- **Know which file you are in.** A module has a short landing page, a few
  deep-dive parts and a summary page. The landing page is a map: goals, what
  to know first, the order of the parts. The real teaching goes in the parts.
  The summary closes the module. A lab
  has a task, a step-by-step solution and a short intro. Keep each file to its
  job. Do not add "Prerequisite: ... Next: ..." navigation lines to pages;
  the landing page and the course outline already give the order.
- **Name files in steps of ten.** The folder view shows the reading order.
  A section starts with `00-introduction.md`. Modules are `module-10`,
  `module-20`, `module-30`. In a module, the landing page is `course-000.md`,
  the parts are `course-010-<slug>.md`, `course-020-<slug>.md`, and the
  summary is always `course-100-summary.md`. Lab folders and lab names keep
  their own numbers, and question `id`s never change.
- **Keep each part short.** One idea per part, about 5 to 8 minutes of
  reading and at most about 8 command blocks, so a learner can finish it with
  the playground in one sitting of about 15 minutes. Split at a natural seam
  where each half ends with something the learner has seen work. Never split
  only to hit a number. When you split, give the new part a free step-ten
  number (or renumber the parts), fix every "Part N" reference in the module
  and `astrona.yaml`.
- **Read like a book, not like a web page.** Each part reads as a chapter of
  a technical book. Open with a short paragraph on the problem it solves and
  why it matters. Link each paragraph to the next with a transition sentence.
  Close with a paragraph that sums up what the reader now knows and the
  question still open, before `## Common pitfalls`. Write
  explanations as prose; keep bullets for real lists (fields, ordered steps,
  options). Use `##` only when the topic changes and `###` only inside a long
  section, never for a single command. Weave hands-on steps into the text:
  one or two sentences on what to run and why, the command, the real output,
  then a sentence or two on what it shows.
- **The module ends with a summary.** The last page of every module is
  `course-100-summary.md` with the title `# Summary`: a few short prose
  paragraphs on what the reader learned, organised by idea, optionally with
  one short list of key facts. It names no parts, modules, sections or
  chapters, and has no links, lab table, quiz or commands. Its last line is
  `<!-- astrona:playground:destroy -->` on its own line; the platform turns it
  into the step that removes the playground.
- **Every heading gets an intro.** A `##` section that has `###`
  subsections starts with one to three sentences that say what the section
  is about and why it matters, before the first `###`. Never put a `###`
  directly under a `##`.
- **Every module stands on its own.** Never refer to other sections or
  modules: no "see section 040", "as module 3 showed", "you met this in
  section 000", and no links to pages in another module. If the reader needs
  a fact from elsewhere, state the fact directly in one or two sentences.
  This also goes for parts of the same module: never write "Part 2 shows",
  "from Part 1" or "as in Part 3". Say the fact itself ("the commands below
  need the `scout` `DestinationRule` applied"). This includes the summary.
  The landing page does not have a "Where this fits" section.
- **Write words out in full.** Do not use informal short forms in prose:
  write "communications", "configuration", "repository", "administrator",
  "for example" and "that is", never "comms", "config", "repo", "admin",
  "e.g." or "i.e.". Names in code, commands and file paths stay as they are.
- **Exam terms stay.** The product's own names are what the reader must learn
  (for example a resource kind, a field, a command). Use them as they are and
  define each one in plain technical words the first time it appears in a
  file. Spell out acronyms on first use, with a short plain meaning.
- **The space theme is only for examples.** Space appears in two places and
  nowhere else: the names of the example workloads (the Starfleet: `shuttle`,
  `probe`, `drifter`, `tender`, the `starfleet` and `outpost` namespaces) and
  the short scenario that opens a lab task or a practice exercise (for
  example "the `drifter` in `outpost` must keep reaching the probe"). The
  explanation around an example is plain technical text: write "the
  `shuttle` pod sends a request to the `probe` Service", never "the shuttle
  sends a signal to the probe ship". Do not address the reader as an
  astronaut, and do not use space metaphors (communications officer, mission
  control, badge, airlock, guest list, star chart) for Istio or Kubernetes
  concepts. Titles of pages and labs name the technical task ("Require mTLS
  With PeerAuthentication"), not a space story.
- **Show one real example before the rule.** Start with a concrete case the
  reader can run, then give the general rule.
- **Say which part does the work.** Readers often mix up the parts of a system
  that sit close together. Whenever something happens, say which component
  did it.
- **Never change code to fit the style.** Commands, configuration files, field
  names, resource names, log lines and command output stay exactly as they
  are. They were run and checked on a real system. Never make up command
  output. If you shorten it, say that you did.
- **Prose only.** The grade-level and sentence rules apply to explanations.
  They do not apply to code blocks, tables of field names or reference lists
  (those may stay short and dense).
- **Keep the page furniture the same.** Hands-on steps are part of the prose
  (see "Read like a book"), not boxes or headings of their own. A `> [!TIP]` box is
  only for a real tip: advice the reader can reuse beyond this one step (a
  habit, a shortcut, how to spot a problem, an exam habit). Everything else
  is a normal sentence: notes about the current step ("if the log line is
  old, run it again"), background facts, optional extra steps, and plain
  information. Never a command snippet, never two in a row, and most pages
  need zero or one tip. Each part ends with a
  `## Common pitfalls` `> [!WARNING]` block for that part only. Draw a
  picture wherever it explains a flow, an order, a state change or who does
  what better than text. Prefer a hand-drawn SVG in the module's `images/`
  folder (shown with `![Diagram: what it shows](images/<name>.svg)`): light
  box fills with dark text so it reads on light and dark pages, green for
  allowed, red dashed for dropped, real names in monospace, a `<title>` and
  `<desc>`. When an image has a version for each theme, name the pair
  `<name>.light.svg` and `<name>.dark.svg` (or `.png`) and show it with a
  `<picture>` element, the dark file as the `prefers-color-scheme: dark`
  source and the light file as the `<img>`:

  ```html
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/pod-network.dark.png">
    <img src="images/pod-network.light.png" alt="Two pods talking through the CNI">
  </picture>
  ```

  A dark image without `.dark.` in its name is shown on the light theme, so
  never give a dark drawing a plain name. One image that reads on both
  themes keeps a plain name and the Markdown image link above.
  Mermaid is still fine for a quick flow. Keep either under about
  12 boxes, and follow it with one sentence that says what it shows.
- **Labs come right after the part they practise.** Do not collect all
  graded labs at the end of a module. In `astrona.yaml`, put each lab (its
  `question.md` reading and the `lab` entry) right after the reading part it
  tests. If a part teaches a gradeable skill and no lab covers it, create a
  new lab. The part itself ends with `## Common pitfalls`; it has no
  `## Your mission` section or lab commands, because the platform shows the
  lab right after it.
- **No renew markers.** Reading parts do not carry
  `<!-- astrona:playground:renew -->`. Landing pages carry
  `<!-- astrona:playground -->` and summary pages end with
  `<!-- astrona:playground:destroy -->`; nothing else.
- **Mermaid without HTML.** The platform renders Mermaid with HTML labels
  switched off, so `<br/>` and any other HTML tag break the drawing. Rules:
  - One line per box, no `<br/>`, no HTML. Keep the box to the thing's name
    (`"scout-v2"`, `"istiod"`, `"Service: scout"`).
  - Put the logic on the arrows: `E -->|"version: v2"| P2`,
    `I -->|"CDS"| C`, `A -->|"end-user: jason"| B`. Keep edge labels short.
  - Quote every label. Prefer `flowchart TB`; use `LR` only for a short chain.
  - Sequence diagrams: short participant aliases (`participant S as shuttle`)
    and short message text.
  - Anything longer (cluster names, full hostnames) goes in the sentence under
    the diagram.
- **Every course starts with an Introduction.** It lives in `sections/intro/`
  and is the first entry in `astrona.yaml` (`id: module-intro`, title
  "Introduction"). It has exactly these four pages, in this order:
  - `00-introduction.md`, `# Introduction`: what the introduction covers and its three
    pages, named in prose (no links), ending with the topic the course starts
    with.
  - `10-welcome.md`, `# Welcome To The Course`: who the course is for,
    the exam domain and what the reader can do at the end, the words the
    course uses, the example app, how the course is laid out and how to read
    a page.
  - `20-get-your-machine-ready.md`, `# Get Your Machine Ready`: the
    tools to install, the `astrona` commands used every day, and what to do
    when a start goes wrong.
  - `30-how-this-course-is-made.md`, `# How This Course Is Made`: how
    content is written and checked, "About the authors" (one HTML
    `<table>` per author or maintainer, no header row: 320 × 320 PNG photo, shown at 120 × 120, from
    `images/author/<handle>.png` beside one cell with three lines split by `<br>`:
    the bold name, a short bio, then the GitHub link and optional LinkedIn link; roles live only in `AUTHORS.md`; the format is in CONTRIBUTING.md;
    it must match `AUTHORS.md`, and `scripts/ci/check-authors.py` checks it),
    how to report a mistake, and the license.
  The Introduction teaches no product content and has no playground, labs or
  summary. Its only links are the repository's contributors page, issues
  page and license, and the GitHub and LinkedIn profiles of the authors.
- **No links to other course files.** A course page (every reading listed in
  `astrona.yaml`, the playground guide `docs/overview.md`, and a lab's
  `question.md` and `solution.md`) never links to or points the reader at
  another page or file of the repository: no links to parts, summaries,
  labs, `question.md`, other modules, sections or the Introduction, and no
  "see `practice.md`" or "open `config.yaml`". The platform shows the pages in
  the order of `astrona.yaml`, so a link only adds a second, often wrong,
  path. Name a thing in plain words when the reader needs it ("the task is on
  the next page"), and state a fact on the page itself instead of sending the
  reader somewhere else. Repository files for authors (the root `README.md`,
  a playground's `README.md`) may link.
- **No links to outside sources.** Course pages, labs and playground docs do
  not link to or point at outside websites (the one exception is the
  `resources` field of a lab entry in `astrona.yaml`) (official docs, GitHub, blogs,
  RFCs), and they have no "Reference" or "Official docs" lists. Everything the
  reader needs is explained on the page itself. Not affected: addresses the
  reader actually uses in a command or browser (`http://127.0.0.1:9080`,
  `curl https://httpbin.org`), and the Introduction's contributors and
  "report a mistake" links.
- **Configuration goes to a file first.** Whenever the reader should apply
  YAML (course parts, playground docs, labs), use three separate steps:
  1. "Save this as `virtualservice-scout.yaml`:" followed by a plain
     ` ```yaml ` block with only the YAML. No `cat > file <<'EOF'`, no
     `kubectl apply -f - <<EOF`, no shell around it.
  2. "Apply it:" followed by a ` ```sh ` block with only
     `kubectl apply -f virtualservice-scout.yaml`.
  3. "Then check the result:" followed by the check commands, if any.
  The file name says the kind and the object. If a value must come from the
  reader's cluster (an IP address), use a placeholder like `<PARTNER>` in the
  YAML and say how to get the value (`echo $PARTNER`); never put shell
  variables inside YAML. Apply an object the first time its YAML appears; do
  not show it once "to read" and paste it again later. Never tell the reader
  to apply something from the playground's `examples/` folder: they start the
  playground with `astrona run`, so that folder is not on their machine.
- **Helpers have readable names.** Shell helper functions and variables use
  names that say what they do (`check_route`, `count_versions`,
  `$SERVICE_URL`), never single letters.

## Exam-ready labs (CKNE trainings ATS083–ATS087)

Graded labs in the CKNE trainings are written to run in the full lab exam, where several
labs share one kind cluster. The full convention, with a before and after
example, is `authoring/exam-ready-labs.md` in `astrona-io/astrona-content`.
ATS020 (CNPE: Observability and Operations) is the model training format:
where this repo and ATS020 differ on grader layout, check style or the time
line, follow ATS020. The context guard is the exception: ATS020 has none,
this repo keeps it, like the CKS labs. ATS031 (CKS: Cluster Setup) applies
the convention; copy from it. In short:

- **Own namespaces.** Name each namespace `<role>-<training>-<section>-<module>-<lab>`
  from the lab's `metadata.name`: `starfleet-083-020-10-01`,
  `outpost-083-020-10-01`; a capstone uses `cap` for module and lab:
  `starfleet-083-020-cap`. Never a bare `starfleet`, `outpost` or `dock`.
- **Keep the context guard; no hardcoded cluster.** Every script and helper
  refuses to run unless `kubectl config current-context` is the lab's own
  context, read from `${ASTRONA_KUBE_CONTEXT:-kind-astro-<lab>}` so the guard
  also passes on an exam cluster. Never remove the guard to make a lab
  portable. Scripts that exec into a node read `ASTRONA_KIND_CLUSTER` and
  `ASTRONA_CONTAINER_ENGINE` with the lab mode value as fallback and run
  `"$engine" exec "$cluster-worker"`, never `podman exec astro-<lab>-worker`.
  `live.py` uses `NODE`, `WORKER`, `ENGINE` and `node_exec()`.
- **One grader per outcome.** `config.yaml` lists `validation.scripts`, one
  per outcome, each with `description` and `points`, sourced from
  `validation/validate-<outcome>.sh` (ATS020's layout). Each is the same
  wrapper that runs `validate.sh <outcome>` and `testing/check.py`, which
  prints one `PASS:` or `FAIL:` line. `check.py`, `verify-start.sh`,
  `wait-solved.sh` and the wrappers are identical in every lab; do not edit
  them per lab. Tag `requirements.json` entries with `"outcome"` and put
  `live.py` checks under `if wants('<id>'):`. Checks without an outcome are
  guards and run with every outcome. Every outcome fails on the unsolved lab
  and passes for the reference solution.
- **`testing.init`.** `testing/verify-start.sh` (every outcome fails at the
  start), then `solution/apply.sh`, then `testing/wait-solved.sh`.
- **Exam time.** The lab's `astrona.yaml` entry sets `estimated_duration`
  (for example `10m`): the exam time for a prepared student. Over 20 minutes
  cannot join an exam. `question.md` carries no time line.
- **`examScope`.** Not set in this repo. `exams/upcoming/ckne.yaml` in
  `astrona-content` defines the CKNE exam (status `in_test`, 120 minutes,
  15 to 20 performance-based tasks) but has no kind cluster profile yet, and
  every lab here needs a cluster without kind's default CNI (flannel, plus
  Multus in section 050). Add `examScope` only when the maintainer publishes a
  CKNE cluster profile the lab fits.
- **Verify end to end.** `astrona validate <lab-dir>` and
  `astrona test <lab-dir> --accept-terms --headless` must both pass.
- **Hands off** `task_kind`, `tags` and `topic`: other tooling owns them.

### Lab docs: question and solution

Model: `sections/section-010/module-10/labs/lab-01`. A lab folder has no
`README.md`. `question.md` and `solution.md` have no front matter and no
kubeconfig or context lines: the student is already inside the lab.

`question.md` reads like one real exam task, about 15 lines:

- `# <Title>`, then one or two sentences of scenario: which namespace, which
  objects, what must be true.
- The task as 3 to 5 numbered points. Each point matches one grader outcome
  in `config.yaml`, so a lab has 3 to 5 `validation.scripts`. Merge or split
  outcomes in `live.py`, `config.yaml` and `validation/` when a lab has fewer
  or more.
- One closing line of constraints (what must not be created or changed).
- No starting-state section (that is `docs/case-study.md`), no "check your
  work" commands, no hints, no time line.

`solution.md` is a guide that solves the task step by step:

- `# <Title> — Solution`, then one paragraph: keep `astrona submit --watch`
  running in a second terminal; each check passes as its task is done.
- `## Step 1: look at the starting state` with read-only commands.
- One `## Step N: <what> (check `<outcome>`)` per task. Explain why it works
  before or after the YAML; follow "Configuration goes to a file first".
- A test step with the lab's own client or `kubectl` commands and the result
  each must print. Show only output the code makes certain; never invent it.
- `## Step N: submit`: stop the watch and run `astrona submit`, which grades
  for real, ends the attempt and removes the lab.
- `## Common pitfalls` as one `> [!WARNING]` block, taken from what the
  graders reject.

All or nothing, checked for every lab:

- **Untouched lab fails every check.** Start the lab, change nothing, submit:
  every outcome prints `FAIL:`, none crashes. Start each `if wants('<id>'):`
  block with the guard that needs the student's object (for example
  `hub_policy()` reading the policy), so a missing object fails at once.
- **Reference solution passes every check.** After `solution/apply.sh` every
  outcome prints `PASS:`.
- **`solution.md` is the reference solution.** Its YAML and commands are the
  same as the files in `solution/`, and its steps cover the outcomes in the
  order `question.md` lists them. A student who follows it passes every check.
- `astrona test` proves both states (`verify-start.sh`, then `apply.sh`,
  then `wait-solved.sh`). Until it has run, say a lab was checked by reading,
  not tested.

## About this repo (ATS083 only)

The course covers **Core Infrastructure and CNI**, worth **15%** of
**Certified Kubernetes Network Engineer (CKNE)**. It is part of **ATP017**.
The CKNE exam is published: an online, proctored, performance-based exam of
two hours, taken on a Linux remote desktop with a terminal and web-based
interfaces. The official objectives are listed in `astrona.yaml`, and
`README.md` lists the modules under each one.

| Section | Official objective |
| --- | --- |
| 010 | Installing and Configuring CNI Plugins |
| 020 | Managing IPAM and Pod CIDR Allocation |
| 030 | Using Linux Tools (iptables, ip, tcpdump) for Packet-level Issues |
| 040 | Troubleshooting Pod Connectivity (DNS, pod-to-pod) |
| 050 | Configuring Multi-interface Pods |

CoreDNS customization (the Corefile, stub domains, plugins) belongs to the
Service Networking and DNS domain (ATS084). DNS here is pod-level: the pod's
`/etc/resolv.conf`, `dnsPolicy`, `dnsConfig` and the search path. Do not
duplicate the CoreDNS lessons of ATS084.

### Playground and graded lab scope

Each module has one private, ungraded playground (`module-N0/playground/`) and
graded labs (`module-N0/labs/lab-NN/`). Each section also ends with a
capstone lab (`section-0N0/capstone/labs/lab-01`). Register each graded task,
its launch entry and its solution directly after the reading it practises
(the capstone after the last module of its section). Capstones are kept as
section labs by maintainer decision (2026-12-01), and they may exceed the
3–5 checks and 20-minute limit of a module lab. Today every ATS083 capstone
has 3–4 checks and takes 20 minutes or less. Use context guards and
bounded waits; node commands may target only this environment's containers.

No lab or playground in this repo has been run end to end yet: only static
checks have run (`astrona validate`, `bash -n`, a YAML parse and the
`scripts/ci` checks). Do not write command output you have not seen, and keep
the sentence in `sections/intro/30-how-this-course-is-made.md` that says the
authors are still running every lab until they all pass.

### Environment plans and versions

Every lab and playground starts a two-node kind cluster
(`kindest/node:v1.37.0`, the kind v0.33.0 default, pinned by digest) with `disableDefaultCNI: true` and
`podSubnet: 10.244.0.0/16`. The bootstrap installs the reference CNI plugins
v1.9.1 on every node with the `cni-plugins` DaemonSet in `kube-system`,
because the kind node image has only `host-local`, `loopback`, `ptp` and
`portmap`. It then installs flannel v0.28.11 from a checksum-verified
manifest (namespace `kube-flannel`, DaemonSet `kube-flannel-ds`, ConfigMap
`kube-flannel-cfg`), except where installing flannel is the task. Section 050
adds Multus v4.3.2; its bootstrap raises the `kube-multus` memory limit
from the upstream 50Mi to 200Mi, because with 50Mi the container is
OOMKilled while it starts and pods created then get no Multus annotations.
The section 020 labs that delete stale host-local allocation files decide by
the container ID in each file (no `crictl pods` sandbox owns it), like their
grader, and their bootstraps wait for `local-path-provisioner`, so a pod that
is still starting never loses its file. Example workloads use `ghcr.io/stefanprodan/podinfo:6.15.0`
(port 9898) and `curlimages/curl:8.22.0`. Flannel does not enforce
NetworkPolicy, so no lab depends on it. The environment files are edited
directly; there is no generator in the repository.

flannel (since v0.25) exits at start with `Failed to check br_netfilter` when
`/proc/sys/net/bridge/bridge-nf-call-iptables` is missing, and recent Docker
hosts (the GitHub runners among them) no longer load the `br_netfilter`
kernel module. Every bootstrap therefore runs
`"$engine" exec "$cluster-control-plane" sh -c 'test -e /proc/sys/net/bridge/bridge-nf-call-iptables || modprobe br_netfilter'`
after the `cni-plugins` rollout and before flannel is installed. The kind
nodes share the host kernel and mount `/lib/modules`, so one load covers both
nodes and any later flannel install by the student or the reference solution.
Keep this step in every new environment. Downloads in the bootstraps and the
`cni-plugins` DaemonSet use `curl --retry 5 --retry-all-errors`, because
GitHub release downloads sometimes fail once with an unusual status code.

Every lab and playground `config.yaml` lists `runtime.kind.preloadImages`, so
kind loads each image into the nodes before the bootstrap runs and no start
waits on (or is rate-limited by) a registry pull. List every image the
environment, its reference solution and its pages pull, written exactly as the
pod asks for it (same registry path and tag), because a different spelling or
tag is pulled again:

- in every environment: `ghcr.io/flannel-io/flannel:v0.28.11` and
  `ghcr.io/flannel-io/flannel-cni-plugin:v1.10.0-flannel1` (the images in the
  pinned `kube-flannel.yml`, also where installing flannel is the task),
  `registry.k8s.io/pause:3.10` and `curlimages/curl:8.22.0` (the `cni-plugins`
  DaemonSet);
- where the environment or its pages use them:
  `ghcr.io/stefanprodan/podinfo:6.15.0`, `busybox:1.37.0` (the only busybox
  tag the pages use) and `nicolaka/netshoot:v0.14`;
- in section 050: `ghcr.io/k8snetworkplumbingwg/multus-cni:v4.3.2`. The
  upstream `multus-daemonset.yml` asks for `multus-cni:snapshot`, and the
  bootstrap rewrites it to `v4.3.2` with `sed` before applying, so the
  preloaded tag matches.

When you add an image to a manifest, script or page, or bump a version, update
the preload list of every environment that uses it in the same change.

The domain needs no web-based interface: every task here is done in the
terminal with `kubectl`, `ip`, `iptables`, `nft` and `tcpdump`. Web UIs
(Hubble UI, Grafana and the like) belong to the CKNE observability domain.

### Naming

- Playground: `ats-083-playground-<section>-<module>`.
- Lab: `ats-083-lab-<section>-<module>-<lab>`; capstone: `ats-083-lab-<section>-cap`.
- Lab namespaces: `<role>-083-<section>-<module>-<lab>`, capstone
  `<role>-083-<section>-cap`.
- Repository: `ssh://git@github.com/astrona-io/ATS083.git`.
- Topic: `core-infrastructure-and-cni`. Tags start with `ckne` and
  `core-infrastructure-and-cni`.

### Teaching structure and depth

Every section begins with its own introduction and measurable learning outcomes.
Every module contains a landing page, developed teaching lessons and a final
`# Summary` page. Put the summary after all its lessons and before the next
module. The summary ends with <!-- astrona:playground:destroy --> on its own line.

Explain mechanisms, responsible components, realistic examples and the limits
of each claim. Include worked reasoning and relevant failure cases. Avoid thin
outlines, repetitive filler and invented command output. Split broad topics when
needed; do not force a fixed number of lessons. The shared plain-English,
self-contained-page and Mermaid rules apply throughout.

### Reusable question data

Write original single-choice questions as YAML question banks. Each section has
one `sections/section-0N0/quiz.yaml` with 5–15 questions, registered after the
section's capstone, and the course ends with `sections/final-domain-quiz.yaml`.
Use the versioned contract in `scripts/ci/question-bank.schema.json`: stable
IDs, one correct option, per-option feedback, a measurable learning objective
and source reading paths for author traceability.

Register every bank in astrona.yaml as a `type: quiz` entry with `path`,
`question_count` (equal to the number of questions) and `pass_score`, after the
readings it checks. Content sync turns the bank into a knowledge-check page
that grades in the browser. `scripts/ci/check-assessments.py` checks that every
bank is registered, matches the schema and comes after the readings it uses.
These public banks are practice material, not secure or official exam questions.

### Review and authoring checks

Keep course IDs, official domain weights and ATP links unchanged. Course pages
(`00-introduction.md`, `course-*.md` and the intro pages) and a lab's
`question.md` and `solution.md` have no front matter; a lab's `docs/` pages
keep theirs. ATP017 is published in `astrona-content` with `maturity: alpha`.

The repository holds only what the platform and CI read: no planning,
coverage, sources or authoring files (`AUTHORING.yaml`, `CURRICULUM.md`,
`.astrona/` and the like were removed on purpose). Do not add them back.

Check facts against primary sources: the official CKNE objectives
(https://training.linuxfoundation.org/certification/certified-kubernetes-network-engineer-ckne/,
last checked 2026-12-01), the CNI specification
(https://github.com/containernetworking/cni/blob/main/SPEC.md), kubernetes.io
(Cluster Networking, Services, Networking and DNS for Services and Pods) and
each tool's own docs (flannel, Multus, the CNI plugins). Do not claim live
verification until the actual runtime result has been recorded.

Run the same checks as CI (`.github/workflows/labs.yml`) before a pull request:

```sh
python3 -m pip install -r scripts/ci/requirements.txt
python3 scripts/ci/test-course-structure.py
python3 scripts/ci/check-course-structure.py   # registration, module order, lab layout
python3 scripts/ci/test-assessments.py
python3 scripts/ci/check-assessments.py        # quiz banks against the schema
python3 scripts/ci/check-authors.py            # intro page 30 against AUTHORS.md
```

CI boots only the labs and playgrounds a pull request changes
(`scripts/ci/list-environments.sh`). Run `astrona test` on a lab only when the
maintainer asks for a test batch.

### Releases: a locked OCI copy of the course

Publishing a GitHub release runs `.github/workflows/release.yml`. It needs a
tag such as `v1.2.0` (or `v1.2.0-rc.1`) on a commit that is already on `main`.
It runs the five course checks above and then pushes the course to
`ghcr.io/<owner>/courses/<repo>:<version>`, with the `v` dropped from the tag.
Labs are not run again; pull requests test them.

- Artifact type `application/vnd.astrona.course.v1`, one layer
  `application/vnd.astrona.course.content.v1.tar+gzip`: `git archive` of the
  tag under one folder `<REPO>-<version>/`, the same shape as a GitHub tarball,
  built with `gzip -n`, so one tag always gives the same bytes.
- The annotations carry the version, commit, commit time, source repository
  and `io.astrona.training.id`.
- A version is published once. If the tag already exists in the registry, the
  run fails instead of overwriting it. To change the content, make a new
  release.
- The tarball, its `.sha256` file and the artifact digest are attached to the
  GitHub release.
