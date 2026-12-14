# Summary — multi-branch bank network

This is the short version of the project: what we built, how we know each
requirement is met, what went wrong along the way, what Packet Tracer could
not do, and what we would do next with more time.

The long version is in docs/00–08 (the design) and docs/03 (the build log,
written as we went).

---

## 1. What we built

Three sites — **HQ Yaoundé**, **Douala** and **Bafoussam** — joined over a
simulated internet, with HQ as the hub.

| | HQ | Douala | Bafoussam |
|---|---|---|---|
| Users | 60 | 30 | 20 |
| Edge routers | 2 (HQ-R1, HQ-R2) | 1 | 1 |
| Core | 2 × 3560 multilayer | — | — |
| Access switches | 3 | 2 | 1 |

Everything is addressed from **172.16.0.0/22** using VLSM, plus
172.16.2.0/24 for infrastructure links and loopbacks. The public side uses
the documentation ranges 203.0.113.0/24 and 198.51.100.0/24 (RFC 5737), so
nothing in the design could ever collide with a real address.

The main building blocks:

- **VLANs** 10 OPERATIONS, 11 HR-ADMIN, 12 IT (the three departments),
  20 servers, 30 DMZ, 99 management, 999 unused native. The same IDs at
  every site, because VLAN numbers are only locally significant and
  reusing them makes every switch config read the same way. VLAN 99 is
  the network's own management VLAN, **not** a department.
- **Three departments per site**, added late in the project at a
  reviewer's request. The subnetting result is the interesting part: HQ's
  and Douala's departments subdivide their old user blocks **exactly**
  (128 = 64+32+32 and 64 = 32+16+16), so every access-list line naming
  those sites still covers all three without being touched. Bafoussam's
  did not fit, so two of them were cut from the free space of its /25 —
  which exists only because both branches were given a /25 for symmetry —
  at the cost of two extra ACL lines per rule.
- **HSRP** on all three HQ user-facing VLANs, so PCs point at a virtual
  gateway that survives a core switch failing.
- **OSPF** single area 0 everywhere, carried between sites inside the
  tunnels.
- **Four GRE-over-IPsec tunnels**, each branch to *both* HQ routers.
- **DHCP** from a server at HQ (via `ip helper-address`) and from the
  routers at the branches, so a branch keeps working if the tunnels drop.
- **NAT**: PAT for outbound traffic, static port-forwarding to publish the
  web server.
- **Three ACLs** protecting the servers VLAN, containing the DMZ, and
  restricting who may open a management session.
- **SSH only** for remote management, with a named account per device.

---

## 2. How each requirement is met

Each row names the single test we would show as evidence. Every one of
these was run on the built network; the full results are in docs/04.

| Requirement (docs/00) | How it is met | Evidence |
|---|---|---|
| **Secure inter-site communication** | GRE over IPsec, AES-256 / SHA / DH group 5, between all four router pairs | **V3b** — a real PC-to-server ping, 172.16.1.6 → 172.16.0.132, with `ESP encrypts the received packet` in DLA-R1's decision log, and `ESP finds a matching SPI` on the way back |
| **Access to central banking services** | SRV-APP in VLAN 20 at HQ, reachable from all three sites over HTTP/HTTPS only | **S1** — `http://app.bank.internal` loads from HQ, Douala and Bafoussam |
| **Automatic IP allocation** | Server pool for HQ via relay; router pools at the branches | **D1–D3** — every PC gets the right subnet, and HQ PCs get gateway **172.16.0.1**, the HSRP virtual IP, not either core's real address |
| **Secure remote connectivity** | SSH v2 with 2048-bit keys, named accounts, `transport input ssh`, and `access-class MGMT-ONLY` | **A5** — SSH from HQ-ADMIN succeeds with banner and privilege 15; from a user PC it is refused **with no password prompt at all** |
| **HQ redundancy** | Two edge routers, two cores, dual-homed access switches, HSRP with interface tracking | **F2b** — shutting every HQ-CORE1 port moved the gateway to CORE2 in **~7 s** and the PC kept working; CORE1 preempted back with **no lost packets** |

### The two numbers worth quoting

**Gateway failover: ~7 seconds.** Measured twice, by two independent
methods that agree — 6 lost replies on a continuous ping, and
`HSRP Vlan99 Standby → Active` at **+7.0 s** in the logs. The log figure is
the precise one; a lost-reply count is a lower bound, because a timed-out
ping line can last longer than the send interval.

We quote that figure as **observed, not as what the design would deliver
on real hardware**. Two things had to happen in those seven seconds: the
access switch's alternate uplink had to start forwarding (its root port
went down with HQ-CORE1 — its log records `Gi0/1 down` at the exact
instant the test began), and HQ-CORE2 had to take the virtual gateway.
Under classic PVST+, which is what we run, the first of those should cost
about 30 seconds of listening and learning. Packet Tracer did it far
faster than its own timers advertise. On real classic-PVST+ switches this
failover should take 30 seconds or more; the protocol that genuinely
converges in seconds is Rapid PVST+, which is the one that would not
converge in our build.

**Tunnel failover: ~30–35 seconds.** Much slower, and for a reason worth
understanding: a GRE tunnel does not notice that its far end has gone,
because the static default route still provides a path to the tunnel
destination. The failure is only detected when **OSPF's dead timer**
expires. HSRP protects the gateway in seconds; the WAN takes half a minute.

---

## 3. Problems we hit, and how we solved them

These are the ones that taught us something, not every hiccup.

**Rapid PVST+ would not converge.** The inter-core links kept forming a
loop. We first blamed EtherChannel and were wrong — the real cause was the
spanning-tree mode. Switching every switch to classic PVST+ fixed it. The
cost is slower convergence (15 s forward delay), which is why the inter-core
test H4c takes ~30–50 s while HSRP takes 7.

**`passive-interface default` silently killed the tunnels — but only after
a reload.** The tunnels worked when configured by hand, then every
adjacency was down after reopening the file. The cause is **config replay
order**: typed live, the tunnels were created after the OSPF block and
escaped the default; replayed from startup-config, the OSPF block is parsed
first and they inherit it. PT also refuses `no passive-interface Tunnel1`.
We replaced the default with explicit passive lists and proved it with a
full reload — both adjacencies back 24 s after boot, unaided.

**"The VPN has disappeared."** A capture showed plain GRE on the wire where
ESP was expected. The configuration was fine: **Packet Tracer had an older
file open**. The fingerprint was that HQ-R1 still had its ISAKMP policy
while DLA-R1 had no crypto at all — exactly the state before the canary was
built. The lesson went into the build log: check which file is actually
open before diagnosing anything.

**Our own evidence was weaker than we thought.** We first "proved"
encryption from the simulation event list's Type column — `IPsec` meaning
encrypted, `OSPF` meaning not. That inference is wrong: PT labels the *same*
encrypted packet `OSPF` at one moment and `IPsec` at another. We replaced it
with a proof that holds every variable constant — Tunnel1 and Tunnel2
leaving the *same interface in the same second*, where only Tunnel1's log
says `ESP encrypts`. The conclusion did not change, but a weak proof of a
security property is worth correcting.

**A test that did not test what it claimed.** F2 measured a "core failure"
by pinging SRV-APP — which is cabled to the very switch being failed, so
the outage measured was the length of the fault, not the convergence time.
Re-run as **F2b** against a server on the *other* core, it gave a real
figure. This also exposed a genuine design weakness (see §5).

**Two controls that were present but incomplete — both found by
auditing, not by testing.** This is the pattern we would most want a
marker to notice, because in each case every individual test passed.

*First:* with SERVERS-PROTECT on HQ-CORE1 only, the protection lasted
exactly as long as CORE1 stayed active — the first failover would have
removed it silently, and nothing would have alerted. We forced the
failover and re-ran the test to prove CORE2's copy works too.

*Second:* at the very end, a consistency audit of the saved configurations
found that `line vty 5 15` on all four routers had **no
`access-class MGMT-ONLY`**. It had been applied to `vty 0 4` on the
routers but to both ranges on the switches, and the later hardening added
`transport input ssh` and `login local` to both ranges — so lines 5–15
*looked* configured. VTY lines are allocated **lowest-free-first**, so
anyone who opened five sessions to occupy 0–4 would have landed on line 5
with no source restriction at all. Our own A5 test passed throughout,
because it only ever used line 0.

The lesson we would draw: **testing proves a control works where you
tested it; only reading the configuration proves it is complete.** Both
gaps were invisible to a passing test.

---

## 4. What Packet Tracer could not do

Recorded honestly, with the workaround we used. The full list is in docs/03.

| Limitation | What we did |
|---|---|
| **No real database.** PT has no database service | SRV-DB is modelled as a host at a known address with **every service off**, and its isolation is *proved by test* (A2/A3) rather than asserted (D-16) |
| **No real banking application** | SRV-APP serves a web page standing in for the app — the closest honest approximation |
| **securityk9 licence needs an interactive EULA** the bridge cannot answer | Enabled by hand in the PT GUI on all four routers |
| **`crypto key generate rsa modulus 2048` is rejected as one line** | Only the interactive form exists; answer the modulus prompt separately. 2048 bits worked on all twelve devices |
| **`HWIC-1GE-SFP` is unusable** — no `GLC-T` SFP exists in the catalogue, so the port never comes up and a cable cannot be attached | Used `HWIC-4ESW` and put the address on an SVI. Note this **changes the cable type** to straight-through, because the port is now a switchport |
| **`keepalive` is rejected on tunnel interfaces** | Tunnel failure detection is left to OSPF's dead timer — which is exactly why it takes ~30–35 s |
| **VLAN 999 spanning tree does not converge** (two ports forward that should block) | Accepted and documented. The residual risk is theoretical here: no host and no access port is in VLAN 999, so nothing can inject traffic into the loop. Pruning it from the trunks — the standard fix — broke VLANs 10 and 20 in the simulator, so we reverted |
| **`#recv errors` is misattributed** between SAs sharing one crypto map | Compare the far end's `encaps` with the local `decaps` instead |
| **IOS logs no `%SPANTREE` state changes by default** | STP timing cannot be measured from logs; only HSRP and OSPF can |
| **PT crashed twice**, both times on the second 3560 touched in quick succession | Snapshot before touching the second core, and leave a gap |

---

## 5. What we would improve with more time

In roughly the order we would do them.

**Port security and parked ports (A8/A9).** Designed in docs/08 §8.2 but not
built. Unused ports should go into VLAN 998 and be shut down, and active
access ports should take `port-security maximum 1` with sticky MACs. This is
the most obvious gap, because an unused live port is an open door.

**Dual-home the servers.** F2b exposed this: SRV-APP and SRV-DB are both
cabled to HQ-CORE1 alone, so losing that switch takes the application *and*
its database with it. HSRP protects the gateway, not the server's cable.
PT's Server-PT has a single NIC, so we could not fix it here — the real
answer is two NICs per server in an EtherChannel to both cores. Splitting
APP and DB across the cores would not help, since the service needs both.

**Console login.** `login local` on `line con 0` is specified in docs/08 and
was deliberately skipped: the console is how the automation reached every
device, and an error there would have locked out all twelve at once. On real
hardware, with physical access as the fallback, it should be applied.

**A stateful firewall at the edge.** Our ACLs are stateless: they cannot
tell a reply from an unsolicited packet, which is why DMZ-IN has to permit
replies by matching source port 80/443. A stateful firewall would track
connections and remove that compromise.

**Multi-area OSPF.** One area is right at this size (three sites, ~20
routing devices). At four or five times the size, area 0 plus a per-site
area would keep each site's instability local and allow summarisation on
the area boundaries.

**A separate VLAN for the database.** SRV-APP and SRV-DB currently share
VLAN 20, so traffic between them is switched and never meets an ACL — which
is why A3 passes trivially. Putting the database in its own VLAN would force
that traffic through a router where it could be filtered, turning D-16's
isolation from a convention into something enforced.

**Per-department access policy.** The departments are separate broadcast
domains and separate subnets, but routing between them is allowed by
default: the server ACL names whole sites, not departments. Making HR
records unreachable from a counter PC is a few more lines, and it is easy
precisely because each department is one clean wildcard. The addressing
work is done; only the policy is outstanding.

**The teleworker VPN.** Designed on paper and reserved for (the
172.16.0.160/28 pool exists and is already permitted in SERVERS-PROTECT),
but not built — D-23 says so explicitly rather than pretending otherwise.

**Central AAA.** We use named local accounts on twelve devices, which means
twelve places to change a password. RADIUS or TACACS+ would centralise that
and give per-command logging (D-17).

---

## 6. What we would claim, and what we would not

We would claim the design meets all five requirements and that each one is
demonstrated by a test on the built network, not by assertion.

We would **not** claim the figures are precise beyond what the method
supports. The ~7 s and ~30–35 s come from log timestamps across
NTP-synchronised devices, which is sound. The lost-ping counts are
lower-bound estimates that happen to agree. Where a test proved less than it
appeared to — A2's browse half, A6's telnet half, the first V3 — we said so
in docs/04 rather than taking the tick.
