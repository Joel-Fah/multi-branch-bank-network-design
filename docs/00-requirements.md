# Requirements, interpretations and assumptions

---

## 1. Requirements as given by the lecturer

Copied word for word, so the wording the grade is based on is never lost:

> Design and implement a multi branch banking network with the following;
> - headquarter Yaoundé - 60 computers with web, database, main servers.
> - Douala branch - 30 computers, banking application.
> - Baffousam branch - 20 computers, banking application.
>
> consider the following ;
> - secure communication between branches.
> - Access to central banking service.
> - automatic IP address allocation.
> - secure remote connectivity.
> - redundant connectivity at head quarter

**Spelling note.** The assignment writes "Baffousam". The town's correct
spelling is **Bafoussam**, and that is what we use everywhere in this project
— in device names (BAF-R1, BAF-SW1, BAF-PC01) and throughout the documents.
The quotation above is left exactly as written so the original wording is
preserved.

## 2. Sites and host counts

| Site | PCs | Servers | Notes |
|---|---|---|---|
| HQ Yaoundé | 60 | web, database, main servers | redundant connectivity |
| Douala | 30 | — | banking app client of HQ servers |
| Bafoussam | 20 | — | banking app client of HQ servers |

110 computers in total.

## 3. Functional requirements

| # | Requirement (as written) | How the design answers it |
|---|---|---|
| R1 | secure communication between branches | GRE over IPsec tunnels, AES-256 + SHA, two tunnels per branch (D-03, docs/08 Part 7) |
| R2 | Access to central banking service | branches reach SRV-APP on HTTP/HTTPS through the tunnels; SERVERS-PROTECT permits exactly that and nothing else (docs/08 Part 2) |
| R3 | automatic IP address allocation | DHCP — a server at HQ with a relay on both cores, router pools at the branches (D-05, docs/07) |
| R4 | secure remote connectivity | SSH-only management from the admin subnet, plus the encrypted site-to-site tunnels. Teleworker VPN designed but not built — see D-23 and §4.2 |
| R5 | redundant connectivity at head quarter | 2 edge routers on 2 ISP links, 2 core switches, EtherChannel, HSRP, Rapid PVST+, dual-uplinked access switches (D-04) |

---

## 4. Interpretations

Where the assignment is short, this is how we read it and why. Getting these
wrong would mean building the wrong thing correctly, so they are written down
rather than assumed silently.

### 4.1 "banking application" at the branches means a client, not a server

The branches are listed with a banking application but no servers, and HQ is
listed with "main servers". We read that as: the application *runs* at HQ and
the branches *use* it. So Douala and Bafoussam host no servers, and all their
application traffic crosses the WAN to SRV-APP at HQ.

This is the interpretation that makes the hub-and-spoke topology the right
answer (D-02) and makes the tunnels load-bearing rather than decorative.

### 4.2 "secure remote connectivity" — we cover both readings, build one

This phrase can mean two different things:

1. **Administrators manage the equipment securely** — SSH instead of Telnet,
   from a controlled place.
2. **An employee at home connects into the bank network** — a remote-access
   (teleworker) VPN.

We could not get a ruling, so rather than guess we did both on paper and built
the one that is load-bearing. Reading 1 is fully built: SSH-only, named local
accounts, a dedicated management VLAN, and the MGMT-ONLY ACL that refuses a
session from anywhere but the admin subnet. Reading 2 is fully designed — the
address pool 172.16.0.160/28 is reserved and the SERVERS-PROTECT line that
lets teleworkers reach the application over HTTPS is already written — but not
configured. See D-23.

### 4.3 "redundant connectivity at head quarter" means no single point of failure

We read "redundant connectivity" as applying to the whole path, not just the
internet link. So HQ has two of everything that would otherwise be a single
point of failure: two edge routers, two ISP links, two core switches, an
EtherChannel between them, and two uplinks from every access switch.

One thing is deliberately **not** redundant: HQ-DMZ-SW (D-13). That is a
conscious trade-off, explained there, not an oversight.

### 4.4 "60 computers" means capacity, not necessarily icons on the canvas

The subnets are sized for the real numbers — in fact for the maximum number of
devices that could physically be plugged into the switches we specified, which
is more than 110. The Packet Tracer file shows a representative sample so that
the topology stays readable. See D-24.

### 4.5 The ISP is simulated, and is not ours to configure

Nothing in the assignment describes the provider, so we model it with two
routers using documentation address ranges. They are treated as equipment
belonging to someone else: we do not put our NTP, Syslog or management ACLs on
them (docs/07 §8, docs/08 §4.3).

---

## 5. Assumptions

Things taken as true that the assignment does not state:

| # | Assumption | Consequence if wrong |
|---|---|---|
| A1 | The bank owns the private block 172.16.0.0/22 and can use it freely | the whole addressing plan would be renumbered, though the VLSM method would not change |
| A2 | Each site has one ISP connection (HQ has two, one per edge router) | more or fewer links would change the WAN design |
| A3 | The provider gives us static public addresses | with dynamic addresses the VPN peers could not be fixed, and we would need DNS-based peers or DMVPN |
| A4 | The banking application is reached over HTTP/HTTPS | if it used its own TCP port, SERVERS-PROTECT would permit that port instead — the structure would be identical |
| A5 | Inter-branch traffic is negligible; branches talk to HQ | justifies hub-and-spoke over a mesh (D-02) |
| A6 | 110 computers is today's count, with modest growth expected | drives the spare capacity in each subnet and the reserved /24 for a fourth branch |
| A7 | There is no existing network to migrate from | we design greenfield, with no legacy addressing to accommodate |
| A8 | Lab-grade credentials are acceptable for a simulated build | a real deployment needs proper secrets management and central AAA (D-17) |

---

## 6. Open questions — resolved

Both questions were originally raised for the lecturer. No answer arrived in
time, so they were settled with my tutor and recorded as decisions.

| # | Question | Resolution |
|---|---|---|
| 1 | Place the full PC count per VLAN, or a representative sample? | **Representative sample** — 2 PCs per access switch plus HQ-ADMIN. Subnets still sized for all 110. **D-24** |
| 2 | Is a teleworker remote-access VPN required, or is SSH management enough? | **Designed, not built.** SSH-only management plus the site-to-site tunnels answer R4; the teleworker design is ready to enable. **D-23** |

No TO DISCUSS items remain open in docs/02-design-decisions.md.

---

## 7. Methodology

How the project is being run, which is itself part of what is being assessed.

### Paper before packets

No layer is built in Packet Tracer until the documents it depends on are
finished and approved (CLAUDE.md rule 5). The mapping from layer to document
is in that rule. This is not bureaucracy — it already caught a real error:
docs/01 and docs/06 disagreed about two subnet masks and about where the DMZ
lived, and because nothing had been configured yet the fix cost a document
edit instead of a debugging session (docs/03, 2026-11-30).

### Build in layers, verify each one

The order is: devices & cabling → VLANs/trunks → inter-VLAN routing →
HSRP/STP/EtherChannel → ISP & WAN addressing → routing → VPN tunnels → DHCP →
server services → NAT/ACLs → hardening & SSH → remote access.

After each layer: run the verification tests, save a `.pkt` snapshot in
`pkt/`, back the configurations up to `configs/backup/`, append to the
implementation log, update the test plan, and commit to git. The point is that
every layer has a known-good state to go back to.

### Expected results written before testing

Every test in docs/04-test-plan.md has its **expected** result filled in
before it is run, and the **actual** result written in afterwards. Deciding
what "correct" looks like in advance is what stops a test from quietly
becoming "whatever the network happened to do".

### Verify, do not trust

A command that returns without an error has not necessarily done anything.
Two `copy running-config startup-config` commands reported `[OK]` and silently
saved nothing (docs/03, 2026-11-30). Since then every save is checked by
reading the configuration back off the device.

### Record the failures too

The implementation log keeps the problems, the dead ends and the Packet Tracer
quirks, not just the successes — including the mistakes that were ours. A log
that only records things working is not a log.

### Tooling

Packet Tracer 9.0.1 on Zorin OS 18.1, driven through the Packet Tracer MCP
server so that configuration can be applied and read back programmatically.
Everything — documents, configurations, snapshots, screenshots — is version
controlled in git, so the history of the design is recoverable.
