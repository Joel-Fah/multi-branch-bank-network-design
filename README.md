# Multi-Branch Bank Network — Design and Implementation

[![License: MIT](https://img.shields.io/badge/code-MIT-blue.svg)](LICENSE)
[![License: CC BY 4.0](https://img.shields.io/badge/docs-CC%20BY%204.0-lightgrey.svg)](LICENSE-docs)
[![Packet Tracer 9.0.1](https://img.shields.io/badge/Cisco%20Packet%20Tracer-9.0.1-005073.svg)](#how-to-open-the-project)

A course project for **Network Design and Implementation**: the network of a
bank with three sites — headquarters in Yaoundé and branches in Douala and
Bafoussam — designed on the requirements in the brief and then built and
tested in Cisco Packet Tracer. The main learning goal was subnetting, so the
whole address plan is calculated by hand from a single `172.16.0.0/22` block
using VLSM; everything else (redundancy, the site-to-site VPN, the services
and the security) is built on top of that plan. This repository holds the
design documents, every device configuration, the test results with their
measured evidence, and the Packet Tracer files.

![Final topology](screenshots/01-topology-final.png)

## The brief, and how each requirement is met

| Requirement | Solution | Key test |
|---|---|---|
| Secure communication between sites | Four GRE-over-IPsec tunnels (AES-256, SHA, DH group 5), each branch to **both** HQ edge routers | **V3b** — `ESP encrypts the received packet` for real user traffic |
| Access to the central banking services | All servers in one HQ subnet; branches reach them through the tunnels, filtered per service | **S1**, **S5** — application loads from all three sites; email delivered both ways |
| Automatic IP addressing | DHCP server at HQ reached by relay; local router pools at the branches so a WAN outage cannot stop addressing | **D1–D3** — HQ PCs get the **HSRP virtual IP** as gateway |
| Secure remote connectivity | SSH v2 only, 2048-bit keys, named accounts, Telnet disabled, sessions restricted to the management subnet | **A5** — admin PC logs in; a user PC is refused with no password prompt |
| Redundant connectivity at HQ | Two edge routers on two providers, two core switches with HSRP and tracking, dual-homed access switches | **F2b** — gateway failover measured at **~7 s** |

## Technologies used

VLSM · VLANs and 802.1Q trunking (with an unused native VLAN) · inter-VLAN
routing (SVIs at HQ, router-on-a-stick at the branches) · Spanning Tree
(PVST+) · HSRP with interface tracking · OSPF single-area · GRE over IPsec ·
DHCP and DHCP relay · DNS (split-horizon) · NTP · Syslog · NAT/PAT and static
port forwarding · access control lists · SSH

## Addressing summary

The whole bank fits in **172.16.0.0/22**, divided largest-first so every
subnet lands on a valid boundary and each site is one contiguous block.

| Block | Site | Contains |
|---|---|---|
| `172.16.0.0/24` | HQ | users `/25`, servers `/28`, management `/28`, VPN pool `/28`, DMZ `/29` |
| `172.16.1.0/25` | Douala | users `/26`, management `/29` |
| `172.16.1.128/25` | Bafoussam | users `/27`, management `/29` |
| `172.16.2.0/24` | Infrastructure | router links `/30`, tunnels `/30`, loopbacks `/32` |
| `172.16.3.0/24` | Reserved | a future branch |

Public addressing uses the documentation ranges `203.0.113.0/24` and
`198.51.100.0/24` (RFC 5737), so nothing here can collide with real
addresses. The full calculation, including the host counts and the growth
allowance, is in [`docs/01-addressing-plan.md`](docs/01-addressing-plan.md).

## Repository structure

| Path | Contents |
|---|---|
| `docs/00`–`08` | Requirements, addressing plan, design decisions (D-01…D-29), build log, test plan, topology, interface addressing, services plan, security plan |
| `docs/09-summary.md` | Short summary of the whole project |
| `docs/report/` | The full project report |
| `configs/backup/` | Every device's configuration, read back from the equipment |
| `pkt/` | Packet Tracer files, one per build phase |
| `screenshots/` | Figures used in the report |

## How to open the project

1. Install **Cisco Packet Tracer 9.0.1** or later.
2. Open `pkt/phase-13-departments.pkt` — **the finished network**, and the
   one to open if you only open one. The earlier files are the build
   phases in order, each a working network at that stage:
   `phase-12-sa-lifetime.pkt` is the state before the three department
   VLANs were added, `phase-11-email-final.pkt` before the IPsec key
   lifetime was raised, and `phase-10-hardening-final.pkt` before the
   mail server.
3. Devices require a login. The credentials are **lab-only** and are listed
   in [SECURITY.md](SECURITY.md) — please read that file before reusing
   anything from this repository.

## Before you demo

Packet Tracer rebuilds the encrypted tunnels from scratch every time the
file is opened, and occasionally one router does not finish. It costs two
minutes to check, and it is much better to find it now than in front of an
audience.

**Wait about three minutes after opening the file**, then on each of the
four crypto routers — **HQ-R1, HQ-R2, DLA-R1, BAF-R1** — run:

```
show crypto isakmp sa      → expect QM_IDLE for both peers
show ip ospf neighbor      → expect FULL on Tunnel1 and Tunnel2
```

If a router shows **`MM_NO_STATE`**, **`MM_KEY_EXCH`**, an entry marked
**`(deleted)`**, or is simply missing a tunnel neighbour, that router's
crypto state is stuck. There is no `clear crypto` command in Packet
Tracer, so the fix is to reload it:

```
enable                                  ! password: BankAdmin2026
copy running-config startup-config
reload
```

**One router at a time**, waiting for each to come back and its tunnels to
reach FULL before touching the next — Packet Tracer has crashed on us when
two devices were reloaded in quick succession. Each branch keeps a second
tunnel to the other HQ router throughout, so reloading one HQ router never
isolates a branch.

**If a tunnel is still down after reloading the branch router, reload the
HQ router at the other end of that tunnel.** The stuck end is not always
the one that looks wrong. In our case reloading the branch router fixed
its tunnel to one HQ router and cleared that router's stale association as
a side effect, but the *other* HQ router kept a session marked `(deleted)`
— with the same connection id straight through the branch reload — and
only let go when it was reloaded itself.

One subtlety worth knowing: a stuck tunnel can look healthy from one end.
We have seen an HQ router report ACTIVE associations with climbing
counters toward a branch router that had no association at all. **Check
both ends** before concluding a tunnel is fine.

**Also check SRV-NET's DHCP pools.** Open SRV-NET → Services → DHCP and
confirm there are exactly three: **HQ-OPS**, **HQ-HR** and **HQ-IT**. If
the factory **`serverPool`** has reappeared, delete it — Packet Tracer
recreates it, and it answers for 172.16.0.128 with a gateway of
`0.0.0.0`, which is the worst possible reply to hand a client.

## Test evidence

Every test has its expected result written down *before* it was run, and the
actual result recorded next to it, in
[`docs/04-test-plan.md`](docs/04-test-plan.md). Some highlights:

- **Gateway failover: ~7 seconds.** Measured two independent ways that agree
  — 6 lost replies on a continuous ping, and the HSRP state change logged at
  **+7.0 s**. The log figure is the precise one; a lost-reply count is a
  lower bound. Restoring the failed switch cost **no** lost packets at all.
- **Tunnel failover: ~30–35 seconds**, because a GRE tunnel does not notice
  its far end has gone — the failure is detected by OSPF's dead timer. Packet
  Tracer rejects tunnel keepalives, so this is a property of the design and
  is explained rather than hidden.
- **Encryption, shown both ways.** The repository includes captures of a
  tunnel packet taken *before* IPsec was applied, where every layer is
  readable, next to the decision log afterwards showing `ESP encrypts`. GRE
  solves carriage, not secrecy.
- **ACL hit counters** are used as evidence rather than "it seems to work" —
  each rule is shown carrying its own traffic.

## Known limitations

Recorded honestly rather than designed around:

- **Packet Tracer has no database service**, so the database server is a host
  at a known address with every service switched off; its isolation is proved
  by test rather than claimed.
- **Servers have one network card**, so none can be dual-homed to both cores.
  One of our own tests exposed what that costs.
- **Port security and parking unused ports** are designed in the security
  plan but were not built.
- **The teleworker VPN** is designed and its address pool is reserved, but it
  was not built.
- A list of Packet Tracer quirks found along the way — interactive prompts,
  commands that do not exist, a spanning-tree variant that would not
  converge — is kept in the "Traps to watch for" section of
  [`docs/03-implementation-log.md`](docs/03-implementation-log.md).

## The report

The full write-up is [`docs/report/REPORT.md`](docs/report/REPORT.md) —
about 15,900 words and 14 figures, in two parts. Part I is the subnetting
work: how we read the brief, why `172.16.0.0/22`, and every calculation
step. Part II continues into the network that was built from that plan —
thirteen techniques explained one at a time, four walkthroughs of what
actually happens when two machines talk to each other, the evidence for
each requirement, and an honest account of what went wrong.

A Word version (A4, 31 pages, figures embedded) is produced from the
Markdown with `docs/report/build-docx.py`, which needs only Python and
LibreOffice:

```
python3 docs/report/build-docx.py
soffice --headless --infilter="HTML (StarWriter)" \
        --convert-to 'docx:MS Word 2007 XML' --outdir docs/report/ \
        docs/report/REPORT.html
python3 docs/report/patch-docx.py docs/report/REPORT.docx   # force A4
```

The generated `.docx` and `.html` are not committed, since they are rebuilt
from the Markdown in one command.

## How this was built

The design decisions and the subnetting were worked through by me, with
Claude (Anthropic) acting as a tutor, and the build in Packet Tracer was
driven by Claude Code through **[MCP-Packet-Tracer](https://github.com/Mats2208/MCP-Packet-Tracer)**
by [Mats2208](https://github.com/Mats2208) — an MCP server that lets an
agent drive Packet Tracer's own scripting engine. Without it this project
would have been a lot of typing. Every configuration was reviewed and
approved by me before it was applied. The full account, including what had
to be done by hand and the limitations found in that toolchain, is in
[AI_DISCLOSURE.md](AI_DISCLOSURE.md).

## Author

**Joel Fah**, 2026 — Network Design and Implementation coursework.

## Licence

This repository uses two licences, because it contains two kinds of work:

- **[MIT](LICENSE)** for the configurations and any code-like files — reuse
  them freely.
- **[CC BY 4.0](LICENSE-docs)** for `docs/`, the report and the screenshots —
  reuse with attribution.
