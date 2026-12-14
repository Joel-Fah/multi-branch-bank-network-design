# Topology and cabling

This is the paper version of the physical network. It is finished and checked
with my tutor, so it is what Layer 1 gets built from.

No IP addresses appear in this file. Addresses live in
docs/01-addressing-plan.md and docs/06-interface-addressing.md. This file only
answers: which devices exist, what is plugged into what, and with which cable.

---

## 1. Concepts I am using

### Naming convention

Every device name is `SITE-ROLE` plus a number, in capitals:

| Part | Meaning | Values I use |
|---|---|---|
| SITE | which site the device is at | `HQ` (Yaoundé), `DLA` (Douala), `BAF` (Bafoussam), `ISP` (the simulated provider) |
| ROLE | what the device does | `R` router, `CORE` core multilayer switch, `ACC` access switch, `SW` plain switch, `DMZ-SW` the DMZ switch, `SRV` server, `PC` user PC |
| number | which one, when there is more than one | `1`, `2`, `3`, or `01`, `02` for PCs |

So `HQ-CORE2` is the second core switch at headquarters, and `DLA-PC01` is the
first PC at Douala. The servers are named after their job instead of a number
(`SRV-DB` is the database server), because that is more useful than `SRV-2`
when I am reading a config six weeks later.

I chose this because the name alone tells me where a device is and what it
does. When I am looking at a routing table or a CDP neighbour list, I should
not have to go and look anything up.

### Port roles

Every port in the port map below is one of four kinds. This matters because
the role decides what commands go on the port later.

- **Access port** — carries exactly one VLAN, and the device plugged into it
  has no idea VLANs exist. This is what a PC or a server connects to. The
  frames leaving an access port have no VLAN tag.
- **Trunk port** — carries many VLANs over one cable, by adding a tag to each
  frame saying which VLAN it belongs to. This is what I use between two
  switches, and between a router and a switch when the router has to route for
  several VLANs. Without trunks I would need one cable per VLAN.
- **Routed port** — a switch or router port that behaves like a router
  interface: it has its own IP address and is not part of any VLAN. On a
  multilayer switch this is a port where I turn switching off (`no
  switchport`). I use these for the links between the HQ routers and the core
  switches, and for everything facing the ISP.
- **EtherChannel** — several physical cables bundled so the switches treat
  them as one logical link. I use two cables between HQ-CORE1 and HQ-CORE2.
  This gives more bandwidth, and it also stops spanning tree from blocking one
  of the two cables, because STP sees one link instead of two parallel ones.

### Router-on-a-stick

At Douala and Bafoussam there is no multilayer switch, so the plain 2960
switches cannot route between VLANs. The branch router has to do it, but the
router only has one spare Gigabit port facing the LAN and there are several
VLANs.

The solution is router-on-a-stick: the single physical link between the router
and the switch is made a **trunk**, and on the router side the physical
interface is split into **subinterfaces**, one per VLAN. Each subinterface is
tagged with its VLAN and carries the gateway address for that VLAN. Traffic
from VLAN 10 to VLAN 99 goes up the trunk, into the router, gets routed, and
comes straight back down the same cable.

The obvious weakness is that all inter-VLAN traffic crosses one cable in both
directions, so the link can become a bottleneck. At a branch with 30 PCs that
is fine. At HQ it would not be, which is exactly why HQ has multilayer core
switches doing the routing instead.

### Cable rule

Which copper cable to use depends on whether the two devices are **alike** or
**unlike**:

- **Unlike devices → straight-through.** PC↔switch, server↔switch,
  router↔switch.
- **Like devices → crossover.** switch↔switch, router↔router, PC↔PC,
  PC↔router.

The subtlety that catches people out is that **a router counts as the same
kind of device as a PC**, not as a switch. Both a router and a PC transmit on
one pair of wires and listen on another; a switch is wired the opposite way
round, which is what lets a straight cable work between them. Put two routers
together and they would both transmit on the same pair and nobody would be
listening, so the cable has to cross the pairs over. That is why
`HQ-R1 ↔ ISP-A` is a crossover but `HQ-R1 ↔ HQ-DMZ-SW` is straight-through.

Real modern equipment has auto-MDIX and fixes this automatically, so on real
kit the rule barely matters any more. In Packet Tracer it does matter: the
wrong cable gives a link that never comes up, with red dots on both ends and
no error message explaining why.

---

## 2. VLAN plan

The same VLAN IDs are used at every site.

| VLAN ID | Name | Where it exists | What it is for |
|---|---|---|---|
| 10 | OPERATIONS | all three sites | the operations department's PCs |
| 11 | HR-ADMIN | all three sites | the HR and administration department's PCs |
| 12 | IT | all three sites | the IT department's PCs |
| 20 | SERVERS | HQ only | internal servers (app, database, network services, mail) |
| 30 | DMZ | HQ, on HQ-DMZ-SW only | the public web server |
| 99 | MANAGEMENT | all three sites | switch and router management addresses |
| 999 | NATIVE-UNUSED | all trunks | native VLAN, deliberately carries nothing |

**VLANs 10, 11 and 12 are the three departments. VLAN 99 is not a
department** — it is the network's own management VLAN, holding switch SVIs
and the administrator workstation, and no ordinary staff PC belongs in it.
VLAN 20 and VLAN 30 are servers, not people.

**Departments share switches.** We did not give each department its own
switch; that would need nine access switches instead of six and would waste
most of their ports. Instead each access switch carries ports in several
VLANs — the VLAN is a property of the **port**, set with `switchport access
vlan <id>` — and the uplink trunk carries all of them tagged. Two PCs side by
side on the same switch can therefore be in different departments and unable
to reach each other without passing a router. The per-switch allocation is in
section 5.

Reusing the same IDs everywhere means VLAN 11 means "HR-ADMIN" no matter which
site I am looking at. The reasoning, and why VLAN 999 exists at all, is in
D-11 in docs/02-design-decisions.md.

---

## 3. Logical topology

The network is **hub-and-spoke**, with HQ Yaoundé as the hub. Douala and
Bafoussam each have one link towards HQ and no link to each other, because
almost all their traffic is going to the central servers anyway (D-02).

The provider is simulated by two routers, **ISP-A** and **ISP-B**, joined to
each other. Having two gives each HQ edge router a genuinely separate path:
HQ-R1 goes out through ISP-A, HQ-R2 through ISP-B. Douala attaches to ISP-A
and Bafoussam to ISP-B, so neither branch depends on the same provider router
as the other.

HQ is built in three layers:

- **Edge:** HQ-R1 and HQ-R2, one ISP link each.
- **Core:** HQ-CORE1 and HQ-CORE2, two 3560 multilayer switches joined by an
  EtherChannel. These do the inter-VLAN routing for HQ and will hold the HSRP
  gateways.
- **Access:** HQ-ACC1, HQ-ACC2 and HQ-ACC3, each with an uplink to *both*
  cores, so losing one core does not isolate any floor of PCs.

The HQ servers hang off the cores directly. The public web server is separate:
it sits on **HQ-DMZ-SW**, its own small switch, reached from both HQ routers.

Douala has a router and two switches (DLA-SW2 hangs off DLA-SW1). Bafoussam
has a router and one switch. Both branches route between VLANs with
router-on-a-stick.

### Site summary

| Site | Routers | Switches | Servers | PCs (real count) |
|---|---|---|---|---|
| HQ Yaoundé | HQ-R1, HQ-R2 | HQ-CORE1, HQ-CORE2, HQ-ACC1–3, HQ-DMZ-SW | SRV-APP, SRV-DB, SRV-NET, SRV-WEB | 60 |
| Douala | DLA-R1 | DLA-SW1, DLA-SW2 | — | 30 |
| Bafoussam | BAF-R1 | BAF-SW1 | — | 20 |
| ISP (simulated) | ISP-A, ISP-B | — | — | 1 external test host (INTERNET-PC) |

---

## 4. Device list

| Device | Model | Site | Role |
|---|---|---|---|
| HQ-R1 | Cisco 2911 | HQ | edge router, ISP-A path |
| HQ-R2 | Cisco 2911 | HQ | edge router, ISP-B path |
| HQ-CORE1 | Cisco 3560-24PS | HQ | core multilayer switch (STP root, HSRP active) |
| HQ-CORE2 | Cisco 3560-24PS | HQ | core multilayer switch (standby) |
| HQ-ACC1 | Cisco 2960-24TT | HQ | access switch |
| HQ-ACC2 | Cisco 2960-24TT | HQ | access switch |
| HQ-ACC3 | Cisco 2960-24TT | HQ | access switch |
| HQ-DMZ-SW | Cisco 2960-24TT | HQ | DMZ switch |
| SRV-APP | Server-PT | HQ | banking application server |
| SRV-DB | Server-PT | HQ | database server |
| SRV-NET | Server-PT | HQ | network services (DHCP, DNS) |
| SRV-WEB | Server-PT | HQ DMZ | public web server |
| DLA-R1 | Cisco 2911 | Douala | branch router (router-on-a-stick) |
| DLA-SW1 | Cisco 2960-24TT | Douala | access switch, uplink to router |
| DLA-SW2 | Cisco 2960-24TT | Douala | access switch, hangs off DLA-SW1 |
| BAF-R1 | Cisco 2911 | Bafoussam | branch router (router-on-a-stick) |
| BAF-SW1 | Cisco 2960-24TT | Bafoussam | access switch |
| ISP-A | Cisco 2911 | ISP | simulated provider router |
| ISP-B | Cisco 2911 | ISP | simulated provider router |
| HQ-ADMIN | PC-PT | HQ | administrator workstation, management VLAN 99 (added for the security layer — D-18) |
| INTERNET-PC | PC-PT | "internet" | external test host, proves NAT works from outside (docs/08 §6.5) |

21 devices in total (19 infrastructure + 2 added for the security layer).

---

## 5. Port map

One row per link. `Gi` = GigabitEthernet, `Fa` = FastEthernet, `G0/x` on the
2911 routers = GigabitEthernet0/x.

### HQ — edge routers

| Device | Interface | Connects to | Remote interface | Cable | Notes |
|---|---|---|---|---|---|
| HQ-R1 | G0/0 | ISP-A | G0/0 | crossover | routed, public side |
| HQ-R1 | G0/1 | HQ-CORE1 | Gi0/1 | straight | routed, inside |
| HQ-R1 | G0/2 | HQ-DMZ-SW | Fa0/1 | straight | routed, DMZ side (HSRP pair with HQ-R2) |
| HQ-R2 | G0/0 | ISP-B | G0/0 | crossover | routed, public side |
| HQ-R2 | G0/1 | HQ-CORE2 | Gi0/1 | straight | routed, inside |
| HQ-R2 | G0/2 | HQ-DMZ-SW | Fa0/2 | straight | routed, DMZ side (HSRP pair with HQ-R1) |

All three Gigabit ports are used on both edge routers — there is no spare.

### HQ — core switches

| Device | Interface | Connects to | Remote interface | Cable | Notes |
|---|---|---|---|---|---|
| HQ-CORE1 | Fa0/23 | HQ-CORE2 | Fa0/23 | crossover | EtherChannel member 1, trunk |
| HQ-CORE1 | Fa0/24 | HQ-CORE2 | Fa0/24 | crossover | EtherChannel member 2, trunk |
| HQ-CORE1 | Fa0/1 | HQ-ACC1 | Gi0/1 | crossover | trunk |
| HQ-CORE1 | Fa0/2 | HQ-ACC2 | Gi0/1 | crossover | trunk |
| HQ-CORE1 | Fa0/3 | HQ-ACC3 | Gi0/1 | crossover | trunk |
| HQ-CORE1 | Fa0/10 | SRV-APP | Fa0 | straight | access VLAN 20 |
| HQ-CORE1 | Fa0/11 | SRV-DB | Fa0 | straight | access VLAN 20 |
| HQ-CORE2 | Fa0/1 | HQ-ACC1 | Gi0/2 | crossover | trunk |
| HQ-CORE2 | Fa0/2 | HQ-ACC2 | Gi0/2 | crossover | trunk |
| HQ-CORE2 | Fa0/3 | HQ-ACC3 | Gi0/2 | crossover | trunk |
| HQ-CORE2 | Fa0/10 | SRV-NET | Fa0 | straight | access VLAN 20 |

### HQ — access switches

| Device | Interface | Connects to | Remote interface | Cable | Notes |
|---|---|---|---|---|---|
| HQ-ACC1 | Gi0/1 | HQ-CORE1 | Fa0/1 | crossover | uplink A, trunk |
| HQ-ACC1 | Gi0/2 | HQ-CORE2 | Fa0/1 | crossover | uplink B, trunk |
| HQ-ACC1 | Fa0/1–10 | OPERATIONS PCs | Fa0 | straight | access **VLAN 10** |
| HQ-ACC1 | Fa0/11–15 | HR-ADMIN PCs | Fa0 | straight | access **VLAN 11** |
| HQ-ACC1 | Fa0/16–20 | IT PCs | Fa0 | straight | access **VLAN 12** |
| HQ-ACC1 | Fa0/21 | HQ-ADMIN | Fa0 | straight | access VLAN 99 — administrator workstation (D-18) |
| HQ-ACC1 | Fa0/22–24 | — | — | — | spare |
| HQ-ACC2 | Gi0/1 | HQ-CORE1 | Fa0/2 | crossover | uplink A, trunk |
| HQ-ACC2 | Gi0/2 | HQ-CORE2 | Fa0/2 | crossover | uplink B, trunk |
| HQ-ACC2 | Fa0/1–10 | OPERATIONS PCs | Fa0 | straight | access **VLAN 10** |
| HQ-ACC2 | Fa0/11–15 | HR-ADMIN PCs | Fa0 | straight | access **VLAN 11** |
| HQ-ACC2 | Fa0/16–20 | IT PCs | Fa0 | straight | access **VLAN 12** (Fa0/21–24 spare) |
| HQ-ACC3 | Gi0/1 | HQ-CORE1 | Fa0/3 | crossover | uplink A, trunk |
| HQ-ACC3 | Gi0/2 | HQ-CORE2 | Fa0/3 | crossover | uplink B, trunk |
| HQ-ACC3 | Fa0/1–10 | OPERATIONS PCs | Fa0 | straight | access **VLAN 10** |
| HQ-ACC3 | Fa0/11–15 | HR-ADMIN PCs | Fa0 | straight | access **VLAN 11** |
| HQ-ACC3 | Fa0/16–20 | IT PCs | Fa0 | straight | access **VLAN 12** (Fa0/21–24 spare) |

**HQ department totals:** OPERATIONS 3 × 10 = **30**, HR-ADMIN 3 × 5 = **15**,
IT 3 × 5 = **15** — the 60 PCs of the brief, matching the host counts in
docs/01. Each department is spread across all three access switches rather
than concentrated on one, so losing a switch costs every department a third
of its machines instead of costing one department everything.

### HQ — DMZ

| Device | Interface | Connects to | Remote interface | Cable | Notes |
|---|---|---|---|---|---|
| HQ-DMZ-SW | Fa0/1 | HQ-R1 | G0/2 | straight | access VLAN 30 |
| HQ-DMZ-SW | Fa0/2 | HQ-R2 | G0/2 | straight | access VLAN 30 |
| HQ-DMZ-SW | Fa0/10 | SRV-WEB | Fa0 | straight | access VLAN 30 |

### Douala

| Device | Interface | Connects to | Remote interface | Cable | Notes |
|---|---|---|---|---|---|
| DLA-R1 | G0/0 | ISP-A | G0/1 | crossover | routed, public side |
| DLA-R1 | G0/1 | DLA-SW1 | Gi0/1 | straight | trunk — router-on-a-stick |
| DLA-SW1 | Gi0/2 | DLA-SW2 | Gi0/1 | crossover | trunk |
| DLA-SW1 | Fa0/1–9 | OPERATIONS PCs | Fa0 | straight | access **VLAN 10** |
| DLA-SW1 | Fa0/10–12 | HR-ADMIN PCs | Fa0 | straight | access **VLAN 11** |
| DLA-SW1 | Fa0/13–15 | IT PCs | Fa0 | straight | access **VLAN 12** |
| DLA-SW2 | Fa0/1–9 | OPERATIONS PCs | Fa0 | straight | access **VLAN 10** |
| DLA-SW2 | Fa0/10–12 | HR-ADMIN PCs | Fa0 | straight | access **VLAN 11** |
| DLA-SW2 | Fa0/13–15 | IT PCs | Fa0 | straight | access **VLAN 12** |

**Douala department totals:** OPERATIONS 2 × 9 = **18**, HR-ADMIN 2 × 3 =
**6**, IT 2 × 3 = **6** — 30 PCs, as in the brief.

### Bafoussam

| Device | Interface | Connects to | Remote interface | Cable | Notes |
|---|---|---|---|---|---|
| BAF-R1 | G0/0 | ISP-B | G0/1 | crossover | routed, public side |
| BAF-R1 | G0/1 | BAF-SW1 | Gi0/1 | straight | trunk — router-on-a-stick |
| BAF-SW1 | Fa0/1–14 | OPERATIONS PCs | Fa0 | straight | access **VLAN 10** |
| BAF-SW1 | Fa0/15–17 | HR-ADMIN PCs | Fa0 | straight | access **VLAN 11** |
| BAF-SW1 | Fa0/18–20 | IT PCs | Fa0 | straight | access **VLAN 12** (Fa0/21–24 spare) |

**Bafoussam department totals:** OPERATIONS **14**, HR-ADMIN **3**, IT **3** —
20 PCs. With only one access switch there is no way to spread a department
across switches here, so BAF-SW1 is a single point of failure for the whole
site; that is noted in section 7 and unchanged by this design.

### Which ports the representative PCs occupy

**The whole plan above is configured on the switches**, not just the ports
that happen to have a PC in them: every port in a department's range
carries that department's VLAN, with the same access-port settings. A
machine plugged into HQ-ACC1 Fa0/14 tomorrow is in HR-ADMIN without anyone
touching the switch.

Following D-24 we build only a few representative PCs, and each sits on the
**first free port of its department's block**.

| PC | Department | Switch | Port | Change |
|---|---|---|---|---|
| HQ-PC01 | OPERATIONS | HQ-ACC1 | Fa0/1 | stays |
| HQ-PC02 | HR-ADMIN | HQ-ACC1 | Fa0/11 | **moved from Fa0/2** |
| HQ-PC03 | OPERATIONS | HQ-ACC2 | Fa0/1 | stays |
| HQ-PC04 | IT | HQ-ACC2 | Fa0/16 | **moved from Fa0/2** |
| HQ-PC05 | OPERATIONS | HQ-ACC3 | Fa0/1 | stays |
| HQ-PC06 | HR-ADMIN | HQ-ACC3 | Fa0/11 | **moved from Fa0/2** |
| HQ-ADMIN | *management, VLAN 99* | HQ-ACC1 | Fa0/21 | stays |
| DLA-PC01 | OPERATIONS | DLA-SW1 | Fa0/1 | stays |
| DLA-PC02 | HR-ADMIN | DLA-SW1 | Fa0/10 | **moved from Fa0/2** |
| DLA-PC03 | OPERATIONS | DLA-SW2 | Fa0/1 | stays |
| DLA-PC04 | IT | DLA-SW2 | Fa0/13 | **moved from Fa0/2** |
| BAF-PC01 | OPERATIONS | BAF-SW1 | Fa0/1 | stays |
| BAF-PC02 | HR-ADMIN | BAF-SW1 | Fa0/15 | **moved from Fa0/2** |
| BAF-PC03 | IT | BAF-SW1 | Fa0/18 | **new PC** |

**Why move the cables at all?** Because a PC's department is decided by the
port it is plugged into. Leaving HQ-PC02 on Fa0/2 and making that one port
VLAN 11 would work, but it would mean the port plan no longer described the
switch: Fa0/2 would be an HR port inside a block of OPERATIONS ports, and the
next person configuring Fa0/3 would have to know that. Moving the cable keeps
one rule — *this range of ports is this department* — instead of a rule plus
a list of exceptions.

**Freed ports are shut down**, not left enabled: HQ-ACC1 Fa0/2, HQ-ACC2
Fa0/2, HQ-ACC3 Fa0/2, DLA-SW1 Fa0/2, DLA-SW2 Fa0/2, BAF-SW1 Fa0/2 — six
ports. An enabled access port with nothing plugged into it is exactly the
open door described in section 7: anyone with physical access gets an
OPERATIONS address from DHCP. `shutdown` costs nothing and removes it.

**Every HQ access switch keeps one OPERATIONS PC plus one other
department.** HQ-PC05 therefore stays on HQ-ACC3 Fa0/1 rather than moving,
and HQ-PC06 becomes HR-ADMIN rather than IT. Without that, HQ-ACC3 would
have had no VLAN 10 machine and nothing on that switch to test the largest
department with. The pattern across the site is ACC1 = OPS + HR, ACC2 = OPS
+ IT, ACC3 = OPS + HR.

**New access ports are configured like the existing ones**, not just given
a VLAN:

```
switchport mode access
switchport access vlan <10|11|12>
spanning-tree portfast
spanning-tree bpduguard enable
```

PortFast because a PC port has no business waiting out listening and
learning, and BPDU guard because a port that should never see a BPDU should
shut itself down if one arrives — that is the defence against someone
plugging a switch into a desk port.

### ISP

| Device | Interface | Connects to | Remote interface | Cable | Notes |
|---|---|---|---|---|---|
| ISP-A | G0/0 | HQ-R1 | G0/0 | crossover | routed |
| ISP-A | G0/1 | DLA-R1 | G0/0 | crossover | routed |
| ISP-A | G0/2 | ISP-B | G0/2 | crossover | routed, provider backbone |
| ISP-B | G0/0 | HQ-R2 | G0/0 | crossover | routed |
| ISP-B | G0/1 | BAF-R1 | G0/0 | crossover | routed |
| ISP-B | G0/2 | ISP-A | G0/2 | crossover | routed, provider backbone |
| ISP-A | Gi0/0/0 | INTERNET-PC | Fa0 | crossover | routed, 198.51.100.1/24 — on an added HWIC-1GE-SFP + GLC-T in slot 0/0 (docs/08 §6.5) |

---

## 6. Redundant paths and loops

The dual uplinks from each access switch are deliberate loops. With HQ-ACC1
connected to both cores, and the cores connected to each other, there is a
physical ring: HQ-ACC1 → HQ-CORE1 → EtherChannel → HQ-CORE2 → HQ-ACC1. Three
access switches means three such rings.

Loops are what give us the redundancy, but left alone a loop would broadcast
storm the switches to death, so spanning tree has to be running and has to
block one path per ring.

| Ring | Path | Expected to be blocked |
|---|---|---|
| 1 | HQ-ACC1 – CORE1 – CORE2 – HQ-ACC1 | HQ-ACC1 Gi0/2 (towards CORE2) |
| 2 | HQ-ACC2 – CORE1 – CORE2 – HQ-ACC2 | HQ-ACC2 Gi0/2 (towards CORE2) |
| 3 | HQ-ACC3 – CORE1 – CORE2 – HQ-ACC3 | HQ-ACC3 Gi0/2 (towards CORE2) |

I intend **HQ-CORE1 to be the spanning tree root**, so each access switch
keeps its uplink to CORE1 forwarding and blocks the one towards CORE2. The
reason for choosing CORE1 rather than CORE2 is that CORE1 will also be the
HSRP active gateway. If the STP root and the HSRP active device were different
switches, traffic would go up to CORE2, cross the EtherChannel to CORE1 to be
routed, and come back — an extra hop on every single packet for no reason.

The two EtherChannel cables between the cores are *not* a loop that STP has to
break, because the EtherChannel makes the switches see them as one link.

None of this is configured in Layer 1. Layer 1 only puts the cables in. STP
will come up with its own defaults, and I will set the root properly in the
HSRP/STP/EtherChannel layer.

Douala has no loop: DLA-SW2 has only one path, through DLA-SW1. Bafoussam has
a single switch, so no loop either.

---

## 7. Notes, limitations and accepted risks

**Packet Tracer servers have only one NIC.** A Server-PT has a single
FastEthernet0 port, so each of my servers has exactly one connection and one
path to the network. On real equipment I would dual-home the important servers
to both core switches with two NICs, so a single cable or switch failure would
not take the server offline. I cannot model that here. This is a limitation of
the simulator, not a design choice, and it is worth saying so explicitly in
the report.

**SRV-NET is on HQ-CORE2 on purpose.** SRV-APP and SRV-DB hang off HQ-CORE1,
so I put the network services server on HQ-CORE2 instead. Since the servers
cannot be dual-homed, putting all four on the same core would mean one core
failure takes out DHCP and DNS for the whole site. Splitting them means that
if CORE1 dies, DHCP and DNS keep working, and if CORE2 dies, the application
and database keep working. It does not remove the problem, it just stops one
failure from taking everything.

**HQ-DMZ-SW is a single point of failure.** Both HQ routers reach the DMZ
through this one switch, so if it fails the public web server is unreachable,
even though the routers themselves are redundant. I am accepting this, for two
reasons: the DMZ holds one server and losing the public website is less serious
for a bank than losing internal banking services, and a second DMZ switch would
add another loop and more spanning tree to manage for very little gain. It is a
conscious trade-off rather than an oversight, which is why it is written down
here.

**Spare capacity.** Each HQ access switch uses Fa0/1–20 for PCs. HQ-ACC1 also
uses Fa0/21 for the administrator workstation (D-18), leaving it three spare
ports; HQ-ACC2 and HQ-ACC3 keep four each. Douala uses 15 of 24 ports per
switch and Bafoussam 20 of 24.

**Two devices were added after the original design**, both for the security
layer: HQ-ADMIN (an administrator workstation in the management VLAN, so that
SSH and the MGMT-ONLY ACL can actually be tested from a legitimate source) and
INTERNET-PC (a host genuinely outside the bank, so that NAT and the DMZ rules
can be tested from where a real attacker or customer would be). Neither
changes the addressing plan — HQ-ADMIN takes the next free address in the
management /28, and INTERNET-PC is on a documentation range outside our
block.

**STP root and HSRP alignment is a later layer.** Layer 1 is cabling only. The
intent is recorded here so that the later layer has something to be checked
against.


## Addition (2026-12-01): SRV-MAIL

| Device | Model | Connects to | Port | Cable |
|---|---|---|---|---|
| SRV-MAIL | Server-PT | HQ-CORE2 | FastEthernet0/11 | straight-through |

HQ-CORE2 `Fa0/11` is an access port in **VLAN 20** with PortFast and BPDU
guard, exactly like the other server ports. Straight-through because
switch-to-server is an unlike pair.

**Why HQ-CORE2 and not HQ-CORE1.** SRV-APP and SRV-DB already hang off
HQ-CORE1. Putting the mail server on the other core spreads the services
across both, so losing one core does not take every server with it. It
does not solve the single-NIC problem (see the F2/F2b finding), but it
does mean a core failure now costs at most two of the four HQ servers
instead of three.
