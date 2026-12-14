# Design decisions

Every decision below uses the same three headings:

- **What we chose**
- **Other options we considered**
- **Why we chose this**

A decision without a justification is worth no marks, so nothing goes in here
without the third part filled in.

**No decisions are still open.** The two that were marked TO DISCUSS — the
teleworker VPN and how many PCs to place — were settled with my tutor and are
now D-23 and D-24. D-07 and D-10 point at them.

---

## D-01 — Address range: 172.16.0.0/22 for the whole bank

**What we chose**

We keep one private block, 172.16.0.0/22, and cut every subnet in the bank out
of it.

**Other options we considered**

- 192.168.x.x — the range everyone knows from home networks.
- 10.x.x.x — the big private block.
- Giving every subnet its own full /24.

**Why we chose this**

The main reason for 172.16 instead of 192.168 is overlap. Almost every home
router hands out 192.168.0.x or 192.168.1.x. If an employee works from home and
connects over the VPN, and their home LAN uses the same addresses as one of our
bank subnets, their PC cannot tell the two apart. It will send traffic meant
for the bank to its own home network, and the VPN breaks for that user. Picking
172.16 makes that collision very unlikely, because hardly any home router uses
it.

10.x.x.x would also have avoided the overlap, and it is what a large real bank
would probably use. We did not pick it because it is far bigger than we need —
a /22 out of 172.16 already gives us room for a future branch, and a smaller
block keeps the subnetting exercise readable.

We rejected one /24 per subnet for two reasons. First it wastes addresses:
Bafoussam needs about 21 addresses and would be given 254, and a
router-to-router link needs exactly 2 and would also be given 254. Second, and
this matters more for the grade, it skips VLSM completely. Using a different
mask per subnet, sized to what each one actually needs, is the whole point of
this project.

Why /22 and not /23 or /24 is worked out in docs/01-addressing-plan.md, in the
section "Does everything fit in a single /24?". The short version: the subnets
add up to 288 addresses, which does not fit in a /24 (256), and a /23 would fit
but leave no room to grow, while a /22 leaves a whole spare /24 for a future
branch.

---

## D-02 — WAN topology: hub-and-spoke, with HQ as the hub

**What we chose**

Each branch has one link to HQ. Branches do not link directly to each other.
HQ sits in the middle.

**Other options we considered**

- Full mesh: every site linked to every other site.
- Partial mesh: some direct branch-to-branch links.

**Why we chose this**

Almost all the traffic goes from a branch to the central servers at HQ, because
the banking application at Douala and Bafoussam is just a client of the servers
in Yaoundé. The two branches have very little to say to each other directly, so
a direct Douala–Bafoussam link would cost money and add configuration for
almost no benefit.

Hub-and-spoke is also simpler: with 3 sites a full mesh needs 3 links and 3
tunnels, and if the bank opens a fourth branch it jumps to 6. Hub-and-spoke
needs one new link per new branch, full stop.

The honest downside is that HQ becomes a single point of failure for
branch-to-branch traffic, and in fact for everything. That is exactly why we
build redundancy into HQ itself — see D-04.

---

## D-03 — Inter-site security: GRE over IPsec, with plain IPsec as fallback

**What we chose**

Site-to-site tunnels from each branch to HQ, encrypted with IPsec. The plan is
to run GRE inside IPsec and let OSPF run across the tunnel. If that turns out
not to work in Packet Tracer, we fall back to plain IPsec with static routes.

**Other options we considered**

- Plain IPsec on its own, with static or floating static routes.
- No encryption, just routing over the ISP (not acceptable for a bank).

**Why we chose this**

The requirement says inter-site communication must be secure, so some form of
encryption is not optional. IPsec is the standard answer.

The reason we want GRE on top is a limitation of IPsec itself: plain IPsec only
carries normal unicast IP traffic. It does not carry multicast or broadcast.
OSPF finds its neighbours by sending multicast hello packets, so OSPF simply
cannot run across a plain IPsec tunnel — the hellos never arrive. GRE is a
tunnel that will carry anything, including multicast, so the usual trick is to
put the traffic in a GRE tunnel first and then encrypt the GRE with IPsec. Then
OSPF works and routes are learned automatically.

If GRE over IPsec proves awkward in Packet Tracer, plain IPsec plus static
routes still meets the requirement. We lose automatic failover and have to
write the routes by hand, which is why it is the fallback and not the plan.

We will test this early, because it decides whether routing is dynamic or
static everywhere else.

---

## D-04 — HQ redundancy: two edge routers, two cores, EtherChannel, HSRP, Rapid PVST+

**What we chose**

At HQ: two edge routers with one ISP link each, two core multilayer switches
joined by an EtherChannel, HSRP giving each user VLAN a virtual gateway, Rapid
PVST+ for spanning tree, and access switches with an uplink to each core.

**Other options we considered**

- One edge router and one core switch (much simpler, no redundancy).
- Redundant hardware but no HSRP, with PCs pointing at one core's real IP.

**Why we chose this**

The requirement asks for redundancy at HQ, and redundancy only counts if there
is no single component whose failure takes the site down. So we doubled the
things that would hurt: the ISP link, the edge router, and the core switch.

HSRP is the part that makes it useful to the PCs. A PC has one default gateway
address and cannot be told "try the other one". HSRP lets the two core switches
share one virtual IP: the PCs use that virtual address as their gateway, and
whichever core is active answers for it. If the active core dies, the standby
takes over the same virtual IP and the PCs never notice. This is also why the
HQ user VLAN needs three addresses for routers and not one — see the sizing
section in docs/01-addressing-plan.md.

Two cores plus dual-uplinked access switches creates physical loops, so
spanning tree has to be on. We chose Rapid PVST+ because it converges in a few
seconds instead of the 30–50 seconds of classic STP, and because per-VLAN trees
let us line things up properly.

One detail that is easy to get wrong: the STP root and the HSRP active device
should be the same switch. If HSRP is active on core 1 but spanning tree makes
core 2 the root, traffic goes up to core 2, crosses the EtherChannel to core 1
to be routed, and comes back. It still works, but every packet takes an extra
hop for no reason. Aligning them keeps the path straight.

The EtherChannel between the cores bundles several physical links into one
logical link, so we get more bandwidth between the cores and spanning tree sees
a single link instead of parallel ones it would have to block.

### Amendment 2026-11-30: classic PVST+ instead of Rapid PVST+

**What changed.** The design said Rapid PVST+. The build runs **classic
PVST+** (`spanning-tree mode pvst`, shown by IOS as `protocol ieee`).

**Why — observed in our Packet Tracer 9.0.1 build on Zorin OS 18.1.** Under
`spanning-tree mode rapid-pvst` the topology did not converge to a loop-free
state. Two captures, both from `show spanning-tree vlan 10` on HQ-CORE2:

*With the inter-core links bundled:*

```
Root ID    Priority 4106   Cost 38   Port 3(FastEthernet0/3)
Fa0/1      Altn BLK    Fa0/2  Altn BLK    Fa0/3  Root FWD    Po1  Desg FWD
```

*With the inter-core links as plain trunks:*

```
Root ID    Priority 4106   Cost 19   Port 23(FastEthernet0/23)
Fa0/1  Desg FWD   Fa0/2  Desg FWD   Fa0/3  Desg FWD
Fa0/23 Desg FWD   Fa0/24 Desg FWD
```

**Reconciling these**, because they say different things and an earlier note
of mine overstated the second one. Rapid PVST+ **did** block ports in the
first capture — Fa0/1 and Fa0/2 are `Altn BLK`. So "rapid-PVST+ never blocks
any port" is **wrong**, and the first capture disproves it.

The accurate statement is weaker but still damning: **under Rapid PVST+ the
spanning tree did not converge correctly.** In the first capture it blocked
two ports but chose a root path costing **38** (through an access switch) in
preference to one costing **19**, leaving a third ring unbroken. In the second
it blocked nothing at all, and the port table contradicted its own header —
the header names Fa0/23 as the root port while the table lists that same port
as `Desg`.

The loop was real, not a display artefact. `pt_read_mac_table` showed HQ-ACC3
with both core MAC addresses learned on the wrong ports:

| MAC | Belongs to | Learned on ACC3 | Should be |
|---|---|---|---|
| `0009.7C39.8801` | HQ-CORE1 Vlan10 | `Gi0/2` (towards CORE2) | `Gi0/1` |
| `00D0.BC0A.2101` | HQ-CORE2 Vlan10 | `Gi0/1` (towards CORE1) | `Gi0/2` |

And the pings matched: VLAN 20 (whose only path was the inter-core link) 5/5,
VLANs 10 and 99 (which also cross the access trunks) **0/5** core-to-core.

Switching all nine switches to `spanning-tree mode pvst` fixed it immediately
and consistently:

```
Fa0/23  Root FWD    Fa0/24  Altn BLK          (HQ-CORE2)
Gi0/1   Root FWD    Gi0/2   Altn BLK          (HQ-ACC1/2/3)
```

with all three VLANs 5/5 core-to-core.

**What it costs us.** Convergence is slower. Rapid PVST+ moves a port to
forwarding in a few seconds; classic PVST+ walks listening → learning →
forwarding on two 15-second forward-delay timers, so a failover costs roughly
**30–50 seconds** instead of a few. We measured this in H4c and H5 and wrote
the expected result down before running them. It does not reduce the
redundancy — every failure still recovers automatically — it just takes
longer, and the test plan says so rather than quietly reporting "it failed
over".

A real deployment would use Rapid PVST+ (or MST). This is a simulator
limitation, not a design change.

---

---

## D-05 — DHCP: a server at HQ, router pools at the branches

**What we chose**

HQ VLANs get their addresses from a dedicated DHCP server. Douala and
Bafoussam get theirs from a pool configured on the local branch router.

**Other options we considered**

- One central DHCP server for all three sites, with ip helper-address at the
  branches.
- Router pools everywhere, no server at all.

**Why we chose this**

The requirement asks for automatic IP allocation, so DHCP of some kind is
needed everywhere.

At HQ a real server makes sense: the server is there anyway, it gives us one
place to see all the leases, and it is what a real bank would do.

For the branches we deliberately chose local pools instead of pointing them at
the HQ server. If the WAN link to a branch goes down and that branch depends on
HQ for DHCP, then any PC that reboots during the outage cannot get an address,
so the branch staff lose their local network as well as their link to HQ. With
a pool on the local router, the branch keeps working on its own LAN even while
the tunnel is down. For a bank branch that still needs to run its local
machines, that resilience is worth the small extra configuration.

---

## D-06 — Servers in their own VLAN, public web server in a DMZ, ACLs between

**What we chose**

The internal servers sit in a separate servers VLAN, not with the users. The
public web server sits in a separate DMZ subnet with static NAT to a public
address. Extended ACLs control who may reach what.

**Other options we considered**

- Putting the servers in the user VLAN.
- Putting the public web server in the same VLAN as the internal servers.

**Why we chose this**

Keeping servers in their own VLAN means we can write rules about traffic going
to them, because it has to cross a router interface where an ACL can sit. If
the servers were in the user VLAN, PC-to-server traffic would be switched
inside the VLAN and never pass an ACL at all, so we could not control it.

The web server is different from the other servers because it is reached from
the internet. That makes it the most likely machine to be attacked. Putting it
in a DMZ means that if someone does break into it, they are in a separate
subnet and still have to get through the firewall rules to reach the database
and the internal servers. Static NAT gives it a fixed public address so outside
users can always find it on the same IP.

The ACLs are extended rather than standard because we need to filter on the
service, not just the source. A branch PC should be able to reach the banking
application's port on the server, and nothing else on that server. A standard
ACL can only say "this source address", which is too blunt.

---

## D-07 — Remote connectivity: SSH-only management on a management VLAN

**What we chose**

All device management is over SSH, Telnet is disabled, and management
interfaces live in their own management VLAN separate from user traffic.

**Other options we considered**

- Telnet (simpler, no crypto needed).
- Managing devices from the user VLAN instead of a dedicated one.

**Why we chose this**

Telnet sends everything, including the password, as plain text. Anyone who can
capture traffic on the path reads the enable password. For a bank that is not
defensible, and SSH costs us nothing but a few extra commands (hostname,
domain name, RSA key, `transport input ssh`).

A separate management VLAN means normal users are not even on the same
broadcast domain as the switch and router management addresses, so reaching the
management plane requires crossing a router where we can filter it.

**Resolved.** The teleworker remote-access VPN is designed on paper but not
built — see **D-23**. SSH-only management from the admin subnet, plus the
encrypted site-to-site tunnels, is what answers the "secure remote
connectivity" requirement in the delivered build.

---

## D-08 — Device models

**What we chose**

- Cisco 2911 for all routers (edge and branch)
- Cisco 2960-24TT for access switches
- Server-PT for the servers

**Other options we considered**

- 1941 routers (fewer interfaces), ISR 4331 (newer).
- 2950 access switches (older).

**Why we chose this**

The 2911 has three Gigabit interfaces, which is what we need at HQ where an
edge router has to face the ISP and the internal network at the same time. It
also supports the securityk9 licence that IPsec needs. The 1941 only has two
Gigabit ports, which would have been tight.

The 2960-24TT is the normal CCNA access switch: 24 FastEthernet ports for PCs
plus two Gigabit uplinks, which is exactly the shape we want for an access
switch that dual-uplinks to two cores.

Note for the build: the 2911 needs the securityk9 licence enabled and a reload
before any crypto or IPsec command is accepted. See the traps section in
docs/03-implementation-log.md.

---

## D-09 — HQ core switches: 3560-24PS instead of 3650-24PS

**What we chose**

The two HQ core multilayer switches are Cisco 3560-24PS. This replaces an
earlier draft that said 3650-24PS.

**Other options we considered**

- 3650-24PS, which was the original choice.

**Why we chose this**

The 3560-24PS is the standard multilayer switch at CCNA level and does
everything this design asks of a core switch: inter-VLAN routing, HSRP,
EtherChannel and Rapid PVST+. Nothing in our design needs anything the 3650
offers beyond that.

The practical reason for switching is Packet Tracer. The 3650 does not come
with a power supply fitted, and it has to be added by hand in the Physical tab
before the switch will even power on. That is an extra manual step on two
devices, it is easy to forget, and it produces a confusing dead switch when you
do forget it. The 3560 just works. Since the 3650 bought us nothing we needed,
we dropped it.

---

## D-10 — How many PCs to actually place

**Resolved — see D-24.** Two representative PCs per access switch, plus
HQ-ADMIN. The subnets remain sized for all 110 computers.

---

## D-11 — VLAN plan: the same IDs at every site, plus an unused native VLAN

**What we chose**

| VLAN ID | Name | Where |
|---|---|---|
| 10 | USERS | all three sites |
| 20 | SERVERS | HQ only |
| 30 | DMZ | HQ, on HQ-DMZ-SW only |
| 99 | MANAGEMENT | all three sites |
| 999 | NATIVE-UNUSED | native VLAN on every trunk, carries no hosts |

**Other options we considered**

- Different VLAN IDs per site, for example 110/120 at HQ, 210/220 at Douala,
  310/320 at Bafoussam, so an ID tells you the site as well as the role.
- Leaving the native VLAN at its default of VLAN 1 and not creating 999.
- Putting management in VLAN 1 instead of a VLAN of its own.

**Why we chose this**

We reused the same IDs everywhere because VLAN numbers are only locally
significant — a VLAN ID is not carried across a routed link, so VLAN 10 at
Douala and VLAN 10 at HQ are already completely separate broadcast domains
even though they share a number. Nothing breaks. What we gain is that "VLAN 10
means users" is true everywhere, which makes every switch config read the same
way and makes mistakes easier to spot. Site-specific numbering would have told
us the site from the ID, but we get that from the device name already
(`DLA-SW1`), so it would be duplicated information at the cost of three
different schemes to remember.

VLAN 99 for management keeps the switch and router management addresses out of
the user broadcast domain, so reaching the management plane means crossing a
router where it can be filtered. That is the point of D-07.

VLAN 999 needs more explanation. Every trunk has a **native VLAN**: the one
VLAN whose frames cross the trunk *untagged*. By default that is VLAN 1. The
problem is that if an attacker plugs into an access port that is in VLAN 1 and
sends a frame with a VLAN tag already on it, the switch may forward that frame
onto the trunk and the far end will believe the tag — the attacker has hopped
into a VLAN they were never allowed into. This is called VLAN hopping, or a
double-tagging attack.

The standard defence is to make the native VLAN a VLAN that nothing is in. We
create VLAN 999, name it NATIVE-UNUSED, set it as the native VLAN on every
trunk, and never assign a single port to it. Then there is no access port in
the native VLAN for an attacker to start from. It costs one VLAN ID and buys a
real attack surface reduction, which is cheap for a bank.

Keeping VLAN 1 as native would have been less work and is what Packet Tracer
does if you leave it alone. We rejected it because it is a known weakness, and
because "we left it on the default" is not a justification.

One practical warning for the build: the native VLAN must match on **both
ends** of every trunk. If one side says 999 and the other says 1, the switches
log a native VLAN mismatch and the two VLANs get merged into one broadcast
domain, which is exactly the problem we were trying to avoid.

**Amendment (after the HSRP/STP layer) — VLAN 999 does not converge in
Packet Tracer, and we are accepting that**

VLAN 999 works as designed in every respect except one: **spanning tree does
not converge correctly for it in Packet Tracer.** This is what we measured on
the built network:

| Port | VLAN 10 | VLAN 99 | VLAN 999 |
|---|---|---|---|
| HQ-ACC1 Gi0/2 | `Altn BLK` | `Altn BLK` | `Altn BLK` |
| HQ-ACC2 Gi0/2 | `Altn BLK` | `Altn BLK` | **`Desg FWD`** |
| HQ-ACC3 Gi0/2 | `Altn BLK` | `Altn BLK` | `Altn BLK` |
| HQ-CORE2 Fa0/24 | `Altn BLK` | `Altn BLK` | **`Desg FWD`** |

For VLAN 999 alone, two ports that should be blocking are forwarding, which
leaves two unbroken loops. Every other VLAN converges correctly on every
switch. That is the observation; it is reproducible.

**Our hypothesis for why — still a hypothesis, not a proven cause.** VLAN 999
is the native VLAN, so its frames cross the trunks **untagged**, including
its PVST+ BPDUs. Packet Tracer may not reliably associate an untagged BPDU
with VLAN 999. A switch that never hears its neighbour's VLAN 999 BPDU would
declare itself designated — which is exactly the pattern in the table above.
We have not proved this and we are not asserting it. The one piece of
supporting evidence we do have is described next.

**What we tried: pruning VLAN 999 from the trunks.** If the untagged BPDU is
the problem, removing VLAN 999 from the allowed list on every trunk should
make the symptom disappear, because there is then no VLAN 999 spanning-tree
instance running across those links at all. We ran
`switchport trunk allowed vlan remove 999` on all trunks.

**The result, and why we reverted.** It did fix VLAN 999 — the loop was gone.
But it broke spanning tree for the VLANs that matter: **HQ-CORE2 Fa0/24 went
`Desg FWD` for VLANs 10 and 20** on the inter-core trunks, creating a real
loop in the user and server VLANs, and core-to-core unicast died. We put 999
back with `switchport trunk allowed vlan add 999`, and the network recovered.

That outcome is interesting in both directions. It is **weak supporting
evidence for the hypothesis** — changing whether VLAN 999 rides the trunk
changed the VLAN 999 STP outcome, which is what the hypothesis predicts. But
it also shows the simulator's STP is unstable under native-VLAN changes in
general, which is itself a reason not to read too much into the result.

**The decision: accept and document, no further attempts.**

We judge the residual risk **theoretical in this network**. The reason VLAN
999 is dangerous in principle is that a loop there turns the first untagged
broadcast into a storm. But on our trunks, the only untagged traffic is
**switch control traffic** — BPDUs, CDP, DTP. Those frames are addressed to
switch multicast addresses, so a switch **consumes** them rather than
flooding them onward. There is no host in VLAN 999 (that is the whole point
of D-11) and no access port in it (D-22), so nothing generates an untagged
data frame that could circulate. A loop with no traffic to carry does not
produce a storm.

**What we would do in a real network.** We would prune the native VLAN from
every trunk — `switchport trunk allowed vlan remove 999` — which is standard
practice and is exactly what we tried. On real hardware this is safe, and it
would remove the residual risk entirely instead of merely bounding it. We are
not doing it here only because this simulator reacts to it by breaking the
VLANs we actually depend on, and a broken VLAN 10 is a much worse outcome
than a dormant loop in a VLAN carrying nothing.

The anomaly, the attempt, the revert and this reasoning are logged in
docs/03 so the limitation is visible rather than hidden.

---

## D-12 — Number of switches per site

**What we chose**

| Site | Access switches | PCs | Ports used per switch |
|---|---|---|---|
| HQ | 3 (HQ-ACC1–3) | 60 | 20 of 24 |
| Douala | 2 (DLA-SW1, DLA-SW2) | 30 | 15 of 24 |
| Bafoussam | 1 (BAF-SW1) | 20 | 20 of 24 |

Plus one dedicated DMZ switch at HQ (HQ-DMZ-SW) and the two core switches.

**Other options we considered**

- Fewer, larger switches (a 48-port model at HQ instead of three 24-port).
- One switch at Douala.
- Putting the DMZ web server on a core switch instead of its own switch.

**Why we chose this**

The counts come straight from arithmetic on the 2960-24TT, which has 24
FastEthernet access ports plus two Gigabit uplinks. The uplinks are separate
ports, so they do not eat into the 24 available for PCs.

- **HQ: 60 PCs.** 60 ÷ 24 = 2.5, so two switches physically cannot hold them.
  Three is the minimum. Splitting 60 over three switches gives 20 each and
  leaves 4 free ports per switch for growth, which is tidier than filling two
  switches completely and half-filling a third.
- **Douala: 30 PCs.** This one is forced. 30 is more than 24, so one switch is
  impossible, and two is the minimum. 15 each leaves plenty of room.
- **Bafoussam: 20 PCs.** 20 fits inside 24 with 4 to spare, so one switch is
  enough and a second would be bought for nothing.

We did not use a bigger 48-port switch at HQ because three smaller switches
spread the risk: if one access switch fails, 20 users are affected instead of
48. It also matches the idea of one access switch per floor or per department,
which is how the cabling would really be run.

The DMZ gets its own switch because the whole point of a DMZ is that the
public-facing server is separated from the internal network. Putting SRV-WEB
on a port of HQ-CORE1 would put the most-exposed machine on the same hardware
as the internal servers, and we would be relying on VLAN configuration alone
to keep them apart. A separate switch makes the separation physical as well as
logical. The cost is that HQ-DMZ-SW is a single point of failure, which is
accepted and explained in docs/05-topology-and-cabling.md section 7.

---

## D-13 — HQ-DMZ-SW has no management IP address: console only

**What we chose**

HQ-DMZ-SW gets **no** VLAN 99 SVI and no management IP address. It is the only
switch in the network managed purely over the console port, physically, from
the HQ server room.

**Other options we considered**

- Give it a VLAN 99 SVI like every other layer-2 switch (HQ-ACC1–3, DLA-SW1,
  DLA-SW2, BAF-SW1 all have one).
- Give it a management address inside the DMZ subnet (VLAN 30) instead.
- Manage it over the network but restrict access with an ACL.

**Why we chose this**

The DMZ is the most exposed zone in the whole design. It holds the one server
that is reachable from the internet, and the entire reason for separating it
is the assumption that it *might* be compromised one day.

If HQ-DMZ-SW had a management address in VLAN 99, then that switch — sitting in
the most exposed zone — would have an interface in the management VLAN, which
reaches every router and every switch in the bank. An attacker who got onto
that switch would have a foothold pointing straight at the management plane.
That is exactly the pivot a DMZ is supposed to prevent, and it would undo most
of the benefit of having a DMZ at all.

Putting the management address in VLAN 30 instead is not much better: it would
be an administrative interface sitting in the same broadcast domain as the
internet-facing server.

An ACL could restrict which addresses may reach the management interface, and
that is what a large organisation with proper monitoring would probably do. We
decided it is not worth it here: this is one switch, in our own server room,
with three cables in it. The configuration almost never changes. Walking to it
with a console cable on the rare occasions it needs touching is a small price
for removing the attack path completely.

**The trade-off, stated honestly**

This conflicts with D-07, which says management is SSH-only on a dedicated
management VLAN. HQ-DMZ-SW is a deliberate exception to that rule, not an
oversight. The costs we are accepting:

- The switch cannot be configured remotely. If it needs a change at 2 a.m.,
  somebody drives to the office.
- It cannot send logs to a syslog server or sync time over NTP, because it has
  no IP address at all. Its logs live only in its own local buffer, and its
  timestamps are relative to its own uptime rather than real time. For
  incident investigation on the most exposed switch in the network, that is a
  genuine loss.
- It will not appear in any network management or monitoring system.

We judged the reduced attack surface to be worth more than the convenience,
because the thing being protected is the path into every other device in the
bank. It is recorded here so that the exception is visible and arguable, rather
than looking like something we forgot.

---

## D-14 — VTP mode transparent on every switch

**What we chose**

All nine switches run `vtp mode transparent`. Every VLAN is created by hand on
every switch that needs it.

**Other options we considered**

- Leave the Packet Tracer default, VTP server mode on all switches.
- Run VTP properly: one or two servers with a domain name and a password, and
  the rest as clients, so VLANs propagate automatically.

**Why we chose this**

VTP exists to save typing. One switch is the server, you create a VLAN once,
and every other switch in the domain learns it. That is genuinely useful in a
network with dozens of switches and dozens of VLANs.

We have **nine switches and five VLANs**, and the VLAN list is not going to
change often. The typing VTP would save us is about fifteen lines, once.

Against that saving is a real risk. VTP decides whose VLAN database wins by
**configuration revision number**, not by which switch is important. The
revision number goes up every time a VLAN is added or deleted. If a switch
that has been sitting on a bench — a spare, or one being reused from another
lab — is plugged in with the same domain name and a *higher* revision number
than the live network, the live switches accept its database as newer and
overwrite their own. Every VLAN not on that bench switch disappears across the
whole site, and every access port in those VLANs goes dead. It is a
well-known way to take down a network by plugging in a cable.

Transparent mode opts out entirely: the switch keeps its own VLANs, does not
learn from anyone, and does not teach anyone. For the sake of fifteen lines of
typing, we remove the failure mode completely.

**A useful side effect**

In server or client mode, VLANs live only in `vlan.dat` and do not appear in
`show running-config`. In transparent mode the VLAN definitions move into the
running configuration. That means our `configs/backup/*.cfg` files actually
contain the VLANs, so a backup is a complete picture of the switch instead of
one that silently omits its VLAN database.

---

## D-15 — DNS domain name: bank.internal

**What we chose**

The internal DNS zone is **bank.internal**, served by SRV-NET.

**Other options we considered**

- A real registered domain such as `bank.com` or `bank.cm`.
- `bank.local`.
- `bank.lan` or another made-up suffix.
- `home.arpa`.

**Why we chose this**

In 2024 ICANN formally reserved **`.internal`** for private internal use. That
means it will never be delegated as a real top-level domain, so a name ending
in `.internal` can never collide with something on the public internet. It is
the officially sanctioned answer to exactly our question, and it is recent
enough that it is worth knowing about.

We rejected a real domain like `bank.com` because we do not own it. Using
somebody else's registered name internally works until a user is on a network
where that name resolves publicly, at which point their laptop silently
contacts a stranger's server instead of ours. Even if we *did* own the domain,
using the same name inside and outside creates split-horizon DNS, which is
manageable but adds complexity we do not need.

We rejected **`.local`**, which is the tempting one because so many tutorials
use it. `.local` is reserved by RFC 6762 for **multicast DNS** — the
zero-configuration protocol behind Bonjour and Avahi, used for things like
printer and file-share discovery. Using `.local` as an ordinary DNS zone means
every lookup becomes a race between the mDNS resolver and the DNS server, and
the symptom is name resolution that works on some machines and not others for
no visible reason. It is a classic self-inflicted wound.

`bank.lan` would have worked in practice, but it is just a suffix nobody has
reserved, so it carries a small risk of being delegated one day and none of
the guarantees `.internal` gives. `home.arpa` is reserved (RFC 8375) but, as
the name says, is intended for home networks.

**One thing this ties into:** the same name should be used for
`ip domain-name` on the devices, because SSH builds the RSA key name from
hostname plus domain name. `HQ-CORE1.bank.internal` then matches the DNS
records.

---

## D-16 — The database server is simulated, not real

**What we chose**

SRV-DB is a Server-PT at 172.16.0.133 with **every service switched off**. It
is a host that exists, answers at layer 3, and offers nothing. The "database"
is represented by *where it sits and who may reach it*, not by any software
running on it.

**Other options we considered**

- Enable some other PT service (HTTP, FTP) on SRV-DB to make it "do
  something".
- Leave the database out of the design entirely.
- Put the database on the same machine as the application.

**Why we chose this**

Packet Tracer has no database service. There is no MySQL, no SQL Server, no
way to run a query. That is a hard limitation of the simulator and no amount
of configuration gets around it.

Given that, the question becomes: what part of a database server can we
actually model, and what part are we just pretending about?

What we **can** model faithfully is the network behaviour, which is the part
this course is about:

- the database lives in the servers VLAN, not with the users;
- it has a fixed address that DNS publishes as `db.bank.internal`;
- **only SRV-APP may reach it** — not user PCs, not branch staff, not the DMZ;
- that restriction is enforced by an ACL in step 7 and **demonstrated by
  tests**: a ping from SRV-APP succeeds, a ping from a user PC and from the
  DMZ fails.

That last point is the important one. The security property of a database
server — that it is reachable only from the application tier — is exactly what
we can prove, and proving it with a test is worth more than switching on an
unrelated service to make the icon look busy.

We rejected enabling HTTP or FTP on SRV-DB precisely because it would be
dishonest: it would make the topology appear to do something it does not, and
it would open a port that the real design would not have, contradicting the
least-functionality rule in docs/07.

Leaving the database out altogether was not an option — the requirement names
a database server, and its placement and protection are a real part of the
design.

Putting the database on the application server would remove the tier
separation, which is one of the few genuine security structures in the design.

**Recorded as a limitation:** we cannot demonstrate a real query, real
credentials or real data. We demonstrate reachability and isolation. The
report should say so in those words rather than implying more.

---

## D-17 — Local user accounts now, central AAA as a future improvement

**What we chose**

Each device holds its own **local** usernames and passwords, and SSH
authenticates against them.

**Other options we considered**

- A central AAA server using **RADIUS**.
- A central AAA server using **TACACS+**.
- Shared passwords with no usernames (`line vty` password only).

**Why we chose this**

With fifteen devices in a course project, local accounts are simple, they work
in Packet Tracer without another server, and they have no dependency on
anything else being up. That last point is not nothing: if authentication
depended on a server reachable only across the WAN, then a WAN failure would
also lock us out of the very devices we need to log into to fix it.

Shared line passwords were rejected outright. They give no idea who logged in,
cannot be revoked for one person, and are the thing SSH plus named users is
supposed to replace.

**The honest downsides of local accounts**, which belong in the report:

- A new administrator has to be created on all fifteen devices, by hand.
- Someone leaving means removing their account from fifteen devices. Miss one
  and they still have a way in. This is how stale access survives in real
  organisations.
- There is no central record of who logged into what and when.
- Password changes are fifteen separate operations, so in practice they do not
  happen.

**Why TACACS+ would be the future choice rather than RADIUS.** Both centralise
accounts, but they are built for different jobs. RADIUS was designed for
network *access* — it combines authentication and authorisation and is the
normal choice for 802.1X and VPN users. TACACS+ was designed for device
*administration*: it separates authentication, authorisation and accounting,
and critically it can authorise **individual commands**. That lets a junior
administrator be allowed `show` commands and denied `configure terminal`, with
every command they type recorded centrally. For a bank's network equipment
that command-level control and audit trail is the deciding feature, so TACACS+
is the right target even though RADIUS is more widely deployed overall.

It is listed as a future improvement rather than built because it needs an AAA
server, and the point of this layer is to get secure management working with
what we have.

---

## D-18 — A dedicated administrator workstation, HQ-ADMIN

**What we chose**

One PC, HQ-ADMIN, at 172.16.0.151/28 in the management VLAN 99, on HQ-ACC1
port Fa0/21.

**Other options we considered**

- Manage the network from an ordinary staff PC in the user VLAN.
- Manage from a server in the servers VLAN.
- No admin workstation at all; manage over the console.

**Why we chose this**

Without it, the MGMT-ONLY ACL cannot actually be tested. That ACL permits
only sources in 172.16.0.144/28 to open a VTY session — and until this PC
existed, the only addresses in that subnet were switch SVIs, which cannot
originate an SSH session to another device in Packet Tracer. We would have
had an access control we could assert but not demonstrate, which is worth
nothing in a report.

It also makes the *negative* tests meaningful: SSH from HQ-ADMIN succeeds,
SSH from a user PC is refused by the ACL before any password is asked for.
That pair of results is the proof the control works.

Managing from a user-VLAN PC was rejected because it defeats the purpose of
having a management VLAN at all — the whole idea is that the management plane
is reachable only from a controlled place. Putting the admin machine in the
servers VLAN would mean the servers VLAN needed management access rights,
widening what that VLAN is allowed to do.

It takes the next free address in the management /28 (.145 VIP, .146–.147
cores, .148–.150 access switches, so **.151**), and one spare access port on
HQ-ACC1, leaving three.

---

## D-19 — SERVERS-PROTECT is placed at the destination, breaking the usual rule

**What we chose**

The extended ACL SERVERS-PROTECT is applied **outbound on interface Vlan20 of
both cores** — at the destination — rather than near each source.

**Other options we considered**

- Follow the textbook rule: apply extended ACLs close to the source, i.e.
  inbound on Vlan10 at HQ and inbound on the links carrying branch and VPN
  traffic.
- No ACL at all, relying on VLAN separation alone.

**Why we chose this**

The rule "extended ACL close to the source" exists to stop unwanted traffic
early so it does not waste bandwidth crossing the network. That is a good
rule and here it loses to a better one.

We have **eleven sources** — three departments at each of three sites, the
VPN pool and the management VLAN — in three sites, arriving by different
paths. We have **one destination VLAN**. Applying at the source means writing
the same list eleven times, keeping eleven copies identical, and remembering
every one of them whenever a server changes. Miss a copy and there is a hole,
and nothing announces it. (It was five sources before D-30 split the user
VLANs into departments; the split more than doubled the count and left the
destination a single VLAN, which makes this decision more clearly right than
it was when we took it.)

Applying it on the way into VLAN 20 gives a **single doorway**. Every packet
from every source, by every path, has to pass the same list. One list to
write, one to review, one to change. For a control whose entire purpose is
"nothing reaches these servers except what is listed", one chokepoint is much
more trustworthy than five copies that must agree.

The cost is that denied traffic is carried across the LAN before being
dropped. At this scale that is negligible.

**The catch, stated honestly:** there are two cores, so there are two copies
anyway, and they must stay identical. If a rule is added to HQ-CORE1 and not
HQ-CORE2, the network behaves differently depending on which core is HSRP
active — a bug that only appears after a failover, which is the worst kind.
Any change to this ACL is a change to **both** cores, and the test plan has
to check both.

---

## D-20 — No inbound ACL on the internet-facing interfaces

**What we chose**

No ACL is applied inbound on G0/0 of HQ-R1, HQ-R2, DLA-R1 or BAF-R1. Inbound
protection comes from PAT plus the narrow static NAT entries for the web
server.

**Other options we considered**

- Write an inbound ACL permitting established traffic and denying the rest.
- A stateful firewall (Cisco ASA, or IOS Zone-Based Firewall).

**Why we chose this**

An ACL is **stateless**: it judges each packet alone, with no memory of what
came before. It cannot tell a reply to one of our users' web requests from an
unsolicited packet sent by an attacker.

So an inbound ACL that still lets staff browse would have to permit the
replies — and since replies come from arbitrary servers on arbitrary ports,
"permit the replies" collapses into "permit inbound TCP from anywhere". That
is not a filter. Worse, it would *look* like protection in the configuration
and in the report, which is more dangerous than having nothing, because it
invites everyone to stop thinking about it.

The honest position is: with the tools available, PAT already drops
unsolicited inbound traffic, because such a packet has no entry in the
translation table and the router has nowhere to send it. **That is a side
effect of address translation, not a security control** — it keeps no state
about TCP flags or connection validity and does nothing about attacks carried
inside permitted traffic.

A stateful firewall is the right answer and is listed as the top future
improvement. We are not adding one because the project's scope is routing,
switching and VPN, and a half-hearted stateless imitation would be worse than
naming the gap clearly.

---

## D-21 — Port security violation mode: shutdown

**What we chose**

`switchport port-security violation shutdown` on access ports, with
`maximum 1` and sticky MAC learning.

**Other options we considered**

- `protect` — silently drop frames from unknown MACs.
- `restrict` — drop them, log, and increment a counter.
- No port security.

**Why we chose this**

The three modes differ in what happens when an unexpected MAC appears:

| Mode | Drops traffic | Logs | Port stays up |
|---|---|---|---|
| protect | yes | **no** | yes |
| restrict | yes | yes | yes |
| shutdown | yes | yes | **no — err-disabled** |

`protect` was rejected immediately: it fails silently. Something suspicious
happens and nobody ever finds out, which for a bank is the worst of the
three.

Between `restrict` and `shutdown`, the question is whether an unexpected
device on a bank's access port is routine or serious. We decided it is
serious. Shutting the port is **failing closed**: whatever was plugged in gets
nothing at all, and a human has to look at it before the port works again.
`restrict` keeps the port alive and relies on somebody reading the logs,
which in practice means nobody notices for weeks.

**What this costs us, said plainly:** a legitimate change breaks the port. Swap
a PC, replace a faulty network card, move someone's desk, and the port goes
err-disabled and stays dead until an administrator clears it. That is real
operational pain and it is the reason many organisations choose `restrict`.

For a bank we think fail-closed is the right trade, and the pain can be
reduced with `errdisable recovery cause psecure-violation` plus a timer, so
the port retries itself after a few minutes instead of waiting for a human.
That is listed as a future improvement rather than configured now, because
auto-recovery also weakens the control.

---

## D-22 — Unused ports go in VLAN 998 PARKING, not in the native VLAN

**What we chose**

A separate VLAN 998 named PARKING. Every unused switch port is put into it
**and** shut down.

**Other options we considered**

- Leave unused ports in VLAN 1 (the Packet Tracer default).
- Put unused ports in VLAN 999, the native VLAN we already created.
- Shut the ports down but leave them in whatever VLAN they are in.

**Why we chose this**

Leaving unused ports enabled in VLAN 1 is the default and it is an open door:
anyone who can reach the switch physically plugs in and is on the network,
with no authentication at all.

**Why not VLAN 999, which is already unused?** This is the part worth
understanding, because reusing it looks tidy and is actually a mistake.

VLAN 999 is the **native VLAN** on every trunk (D-11). We created it, and
deliberately put no ports in it, for one specific reason: a double-tagging
VLAN-hopping attack needs the attacker to be in the native VLAN. With nothing
in VLAN 999, there is no port an attacker can start from.

Parking unused ports in VLAN 999 would hand that straight back. Every spare
port in the building would become a position in the native VLAN — exactly the
foothold D-11 was designed to remove. The two VLANs have to be different, and
VLAN 998 exists only to keep them apart.

Shutting the port down as well is belt and braces: if someone later re-enables
a port without thinking, it is still in a VLAN that goes nowhere.

**Amendment — this decision survives the VLAN 999 STP anomaly, and is part
of why we can accept it**

After the build we found that spanning tree does not converge correctly for
VLAN 999 in Packet Tracer: two ports that should block are forwarding, so
VLAN 999 has a loop. The full observation, our hypothesis, the pruning
attempt and the revert are written up in the D-11 amendment; we decided to
accept and document rather than keep trying to fix it.

The part that belongs here is **why that loop is harmless in our build, and
it is this decision that makes it so.** A loop only becomes a broadcast storm
if something injects traffic into the looping VLAN. Because unused ports are
parked in VLAN 998 and shut down, and no port anywhere is assigned to VLAN
999, there is no port in the entire network that can put a data frame into
VLAN 999. The only untagged traffic on the trunks is switch control traffic,
which switches consume rather than flood. The loop exists with nothing to
carry.

If we had made the tidy-looking choice and parked unused ports in VLAN 999,
the same anomaly would have been a live storm risk on every spare port in the
building rather than a dormant one. We chose VLAN 998 for the VLAN-hopping
reason above, before we knew about the STP problem — the storm protection is
a second benefit we got for free.

---

## D-23 — Teleworker VPN: designed on paper, not built

**What we chose**

The remote-access (teleworker) VPN is fully designed and reserved for, but
not configured. "Secure remote connectivity" is delivered by SSH-only
management from the admin subnet plus the encrypted site-to-site tunnels.

**Other options we considered**

- Build the teleworker VPN as well, and leave another layer unfinished.
- Drop the idea entirely and claim SSH alone answers the requirement.

**Why we chose this**

The requirement says "secure remote connectivity" and does not say who is
connecting. Both readings are legitimate (docs/00 §4.2), so we decided not to
guess and not to pretend.

What is actually built covers the reading that the rest of the design depends
on: administrators reach the equipment over SSH only, with named accounts,
from a dedicated management VLAN, and the MGMT-ONLY ACL refuses a session
from anywhere else. Branch staff reach the central services over tunnels that
are encrypted, integrity-protected and authenticated. Nothing travels in
clear.

What is designed and ready rather than built:

- the address pool **172.16.0.160/28** is reserved and appears in docs/01 §6,
  so no other subnet can take it;
- the SERVERS-PROTECT line
  `permit tcp 172.16.0.160 0.0.0.15 host 172.16.0.132 eq 443`
  is already written, so teleworkers get HTTPS to the application and
  nothing else — deliberately stricter than staff on the LAN, who also get
  port 80;
- docs/08 Part 7 already specifies the crypto that a remote-access tunnel
  would reuse.

So enabling it later is configuration, not redesign. That is the difference
between "out of scope" and "not thought about", and it is the distinction we
want the report to show.

We rejected building it because the project's remaining layers — HSRP, WAN,
routing, tunnels, DHCP, services, NAT, ACLs, hardening — are the ones the
requirements actually name, and a half-finished extra feature would be worth
less than a finished core. It is the **first extension if time allows**.

---

## D-24 — Two representative PCs per access switch

**What we chose**

Each access switch gets **2 PCs**: HQ-PC01–06 across HQ-ACC1–3, DLA-PC01–04
across DLA-SW1–2, BAF-PC01–02 on BAF-SW1. Plus HQ-ADMIN in the management
VLAN (D-18) and INTERNET-PC outside the bank. Twelve user PCs on the canvas
representing 110 real computers.

**Other options we considered**

- Place all 110 PCs.
- Place one PC per switch.

**Why we chose this**

Placing 110 PCs would prove nothing that 12 do not. Every PC on a given access
switch is in the same VLAN, gets its address from the same DHCP pool, uses the
same gateway and is covered by the same ACLs. The 61st PC on HQ-ACC1 exercises
no code path the first two did not. What it would do is make the topology
unreadable, slow the simulation, and turn every configuration change into 110
edits.

**Two per switch rather than one** is the deliberate part. One PC per switch
cannot demonstrate that two hosts in the same VLAN on the same switch reach
each other at layer 2 without touching a router, and it leaves nothing to
compare when something only half works. Two gives a within-VLAN test on every
switch for the cost of one extra icon.

**The subnets are still sized for the full count**, and in fact for more: HQ
users are sized for 72 possible hosts (3 switches × 24 ports) plus 3 HSRP
addresses, not for 60. The addressing has to be correct for the real bank, not
for the drawing. Reducing the icons is a simplification of the *diagram* only,
and it changes no mask, no pool and no ACL.

**Stated plainly for the report:** the Packet Tracer file shows 13 user PCs;
the design supports 110 and has headroom beyond that. Those are two different
numbers and both are deliberate.

### Amendment, 2026-12-14 — the switches carry the full port plan

After D-30 split each site into three departments, this decision needed a
boundary drawn more carefully than "fewer icons".

What is reduced is the **number of PCs**, nothing else. Every access port
in a department's range is configured on the switch with that department's
VLAN and the same access-port settings (`switchport mode access`, the
access VLAN, `spanning-tree portfast`, `spanning-tree bpduguard enable`),
whether or not a PC is plugged into it. HQ-ACC1 Fa0/11–15 are HR-ADMIN
ports and Fa0/16–20 are IT ports on the device, not merely on paper.

We did it the other way first, configuring only the ports that had a
machine in them, and the configuration backups had to carry a caveat
explaining that the device and `docs/05` disagreed. That caveat was the
signal the shortcut was wrong: a port plan that the switch does not
implement is a document, not a configuration, and the next person to plug
a machine into Fa0/14 would have put an HR computer into OPERATIONS
without any warning.

The count also changed: **13 user PCs, not 12** — BAF-PC03 was added so
Bafoussam has one machine in each of its three departments.

The one asymmetry worth noting is that HQ-ACC3 has an OPERATIONS PC and an
HR-ADMIN PC but no IT PC, because three representative machines across
three switches cannot cover three departments twice over. The IT ports
there are configured and empty, which is exactly the normal state of a
real switch.

---

## D-25 — Link aggregation between the cores: EtherChannel on paper, plain trunks in the build

**What we chose**

The design specifies an **EtherChannel** between HQ-CORE1 and HQ-CORE2 (D-04).
No EtherChannel would form in our Packet Tracer 9.0.1 build, in any
combination we tried, so the two inter-core cables are configured as **two
plain trunks** and spanning tree blocks one. EtherChannel remains what a real
deployment of this design would use.

> **Correction.** An earlier version of this entry blamed EtherChannel for a
> layer-2 loop. That was wrong. The loop was caused by **Rapid PVST+** (see
> the amendment in D-04), which was in use at the same time. Once the STP mode
> was fixed, the network was loop-free *with and without* a bundle. The
> EtherChannel problem is a separate and narrower one: the bundle will not
> form at all.

**The three ways to bundle links**

| Mode | Protocol | Behaviour |
|---|---|---|
| `mode active` / `passive` | **LACP** (IEEE 802.3ad) | open standard, cross-vendor, negotiates |
| `mode desirable` / `auto` | **PAgP** (Cisco proprietary) | negotiates, Cisco only |
| `mode on` | none | static, no negotiation |

We wanted **LACP active on both ends**: it is the standard, it is
cross-vendor, and it negotiates — if the far end is not configured it refuses
to bundle rather than quietly building a loop. `mode on` has no such
protection, which is why we never used it.

**The evidence matrix — all four combinations tested**

Every test used byte-identical member configuration on both cores
(`switchport trunk encapsulation dot1q`, `switchport mode trunk`,
`native vlan 999`, `allowed vlan 10,20,99,999`), verified by reading the
running-config of Fa0/23 and Fa0/24 on each side.

| | Rapid PVST+ | Classic PVST+ |
|---|---|---|
| **LACP** (`mode active`) | `Po1(SD)` — both members `(s)` suspended | `Po1(SD)` — both members `(s)` suspended |
| **PAgP** (`mode desirable`) | `Po1(SU)` — bundled, members `(P)` | `Po1(SD)` — both members `(s)` suspended |

The one cell that bundled is odd and we are reporting it as observed rather
than explaining it away: it happened only after a `no channel-group` /
re-add cycle, and `show etherchannel summary` reported the **Protocol as
LACP** even though `mode desirable` (PAgP) had been configured. Repeating the
same PAgP configuration cleanly under classic PVST+ produced suspended
members like every other attempt. We think that single success reflects
leftover internal state rather than a working PAgP implementation, but we
cannot prove that, so it is in the table as a result.

In every failing case both ends logged the same thing at the same moment:

```
%EC-5-L3DONTBNDL2: Fa0/23 suspended: LACP currently not enabled on the remote port.
%EC-5-L3DONTBNDL2: Fa0/24 suspended: LACP currently not enabled on the remote port.
```

— each switch reporting that *the other* had not enabled the protocol, while
both plainly had. A clean `shutdown` / `no shutdown` of both members on both
cores changed nothing.

**What we built instead**

Two plain trunks on Fa0/23 and Fa0/24, with spanning tree blocking one.

**What this costs, precisely**

- **Bandwidth aggregation is lost.** Two 100 Mbps links give 100 Mbps of
  usable capacity instead of 200, because one is blocked.
- **Redundancy is NOT lost**, and we proved it. In test **H4c** we shut the
  forwarding link, watched Fa0/24 go `Root LIS` → `Root FWD`, and VLAN 20
  recovered on its own.
- Failover is slower than a bundle's. Losing one member of an EtherChannel is
  invisible — the channel stays up. Losing one of two trunks costs an STP
  transition, which under classic PVST+ is 30–50 seconds (D-04 amendment).

**Why this matters more than it looks**

VLAN 20 is pruned from the core-to-access trunks (Layer 2, deliberately), so
**the inter-core link is the servers VLAN's only path**. We saw what happens
when it fails: during the EtherChannel experiments VLAN 20 split into two
segments, each with its own STP root and its own HSRP Active router, both
answering for 172.16.0.129. VLANs 10 and 99 survived the same outage by going
the long way round through an access switch; VLAN 20 had nowhere to go.

That is exactly why the inter-core link is **two physical cables**. With
EtherChannel unavailable, keeping both as trunks with STP failover is not
optional tidiness — it is the thing protecting the servers VLAN.

**What a real deployment would do**

Use EtherChannel with LACP. The design is unchanged; only our ability to
demonstrate it in this simulator is. The test is marked "not achievable in our
PT setup" with the evidence attached, and replaced by H4b and H4c which prove
the property that actually matters.

---

## D-26 — The core-to-core OSPF adjacency runs over VLAN 99

**What we chose**

HQ-CORE1 and HQ-CORE2 form their OSPF adjacency over **VLAN 99, the
management VLAN**. Both cores use `passive-interface default`, then
`no passive-interface` on Vlan99, on the routed uplinks (Gi0/1), and on the
tunnel interfaces where they apply.

**Other options we considered**

- VLAN 20, the servers VLAN.
- VLAN 10, the users VLAN.
- A dedicated point-to-point transit VLAN just for the adjacency.
- No adjacency between the cores at all — let them reach each other only
  through the edge routers.

**Why we chose this**

The cores need to be OSPF neighbours so that if one loses its uplink it can
still reach the rest of the network through the other. That matters for the
interface tracking in open item 4.1: tracking lowers the failing core's HSRP
priority so the healthy one takes over, and the failing core then forwards
through its neighbour. With an adjacency, losing an uplink costs **an extra
hop**; without one, it is a **black hole**.

So the question is which VLAN the adjacency should live on, and the answer
comes straight from a failure we have already seen.

**VLAN 99 is the only core VLAN carried on both the inter-core trunks and the
access uplinks.** VLAN 10 is too, but it is the user VLAN and we would rather
not run a routing protocol across it. VLAN 20 is **pruned from the access
trunks** (Layer 2, deliberately), so an adjacency there would depend entirely
on the inter-core link.

That dependency is not theoretical. During the EtherChannel experiments the
inter-core link went down and **VLAN 20 split into two segments with two STP
roots and two HSRP Actives**, while VLANs 10 and 99 survived by routing the
long way round through an access switch (D-25). An OSPF adjacency on VLAN 20
would have dropped at exactly the moment it was most needed. On VLAN 99 it
survives, because it can re-form through any of the three access switches.

A **dedicated transit VLAN** is the textbook-tidy answer and we rejected it
for the same reason: it would exist only on the inter-core trunks, so it
would carry precisely the single dependency we are trying to avoid. Tidier
and more fragile.

Running no adjacency at all was rejected because it makes tracking useless,
and tracking is what stops a half-failed core from black-holing traffic.

**The trade-off, stated honestly**

Using the management VLAN as a routing-protocol transit mixes two roles. A
large network would separate them, and `passive-interface default` is what
keeps the mixing contained — OSPF speaks only on the interfaces we name, so
it never appears on the user or server VLANs.

**One thing to watch:** `passive-interface default` means every new interface
is silent until explicitly enabled. If a future adjacency does not form, the
first thing to check is whether its interface was ever taken out of passive.
It is a quiet failure mode and it is in the test plan as R1.

**Amendment (VPN layer) — we dropped `passive-interface default` on the four
routers and wrote the passive list out by hand**

The warning above turned out to be worse than we thought, and it cost us a
long debugging session, so it is worth writing down properly.

When we built the four GRE tunnels, the adjacencies came up immediately even
though the routers were running `passive-interface default` and we had never
typed `no passive-interface Tunnel1`. We assumed tunnels were simply exempt.
They are not. What actually happened is a **build-order accident**:

- `passive-interface default` only applies to interfaces that exist, or are
  created, *while that command is in effect in the running configuration*.
- We typed `passive-interface default` during the WAN layer, when no tunnel
  existed. Later we created Tunnel1 and Tunnel2 **interactively**, and IOS
  did not retro-apply the default to them. So they were active, and OSPF
  worked.

Then we saved, closed the `.pkt` and reopened it. On reopen, Packet Tracer
replays the **startup-config from the top**. In that file `router ospf 1` and
its `passive-interface default` are parsed *before* the interfaces are
brought up, so this time the tunnels **did** inherit passive. Every tunnel
adjacency stayed down and the branches lost HQ. Nothing in the configuration
had changed — only the order in which it was applied.

The obvious fix does not work: **Packet Tracer rejects
`no passive-interface Tunnel1`** inside `router ospf`. The Tunnel keyword is
not accepted there, so we cannot carve the tunnels out of the default.

So we removed the default on **HQ-R1, HQ-R2, DLA-R1 and BAF-R1** and listed
every passive interface explicitly instead:

```
router ospf 1
 no passive-interface default
 passive-interface GigabitEthernet0/0
 passive-interface GigabitEthernet0/2
 passive-interface Loopback0
 passive-interface Vlan1
```

(The branch routers also list `GigabitEthernet0/1` and its `.10`, `.99` and
`.999` subinterfaces, because that is where their users live. The two HQ
routers do not have those subinterfaces — their user VLANs are routed by the
cores — so their lists are shorter. We only listed interfaces that actually
exist on each router.)

This inverts the safety property, and we are choosing that deliberately:

| | `passive-interface default` | explicit list |
|---|---|---|
| A new interface we forget about | silent — adjacency never forms | speaks OSPF — may leak the protocol |
| Failure is | invisible, looks like a routing bug | visible, shows up as an unexpected neighbour |
| Depends on config replay order | **yes** — this is the bug | no |

We took the second column because order-dependence is the one failure we
cannot test for in a live session. A live test proves nothing here: the bug
only appears on a cold reload or a file reopen, which is exactly the
situation we will be in when we demo this.

**The standing rule that comes out of this:** every interface we add from now
on must either be added to the passive list, or be explicitly justified as an
interface OSPF is allowed to speak on. There is no longer a default catching
them, so "I forgot" now means a leak instead of a silence.

**The durability proof.** We did not trust a live `show`. We reloaded DLA-R1
completely and watched the boot log:

```
00:00:24: %OSPF-5-ADJCHG: Process 1, Nbr 172.16.2.242 on Tunnel2 from LOADING to FULL
00:00:24: %OSPF-5-ADJCHG: Process 1, Nbr 172.16.2.241 on Tunnel1 from LOADING to FULL
```

Both adjacencies back 24 seconds after boot, with no manual command. After
the reload, `show ip protocols` on all four routers shows no Tunnel interface
in the passive list, all eight tunnel adjacencies are FULL, and the pings
that used to be 3/5 across Tunnel1 are now 5/5.

The three cores and HQ-DMZ-SW were left on `passive-interface default`,
because they have no tunnels and no interface that could be created after the
OSPF block is parsed. The rule above still applies to them.

---

## D-27 — Only 203.0.113.2 is published as the website address

**What we chose**

The public website is published on **203.0.113.2** (HQ-R1). 203.0.113.6
(HQ-R2) carries the same static NAT entry, but it is the address the site is
reached on **after a failover**, not a second simultaneously usable address.

**Why — the asymmetry nobody notices until it breaks**

The DMZ has an HSRP pair (group 30, VIP 172.16.0.177, HQ-R1 active). SRV-WEB
has **one** default gateway: the VIP. So every reply it sends leaves through
whichever router is HSRP active, and that router translates the reply to
**its own** public address.

Now follow a visitor who connects to 203.0.113.6 while HQ-R1 is active:

1. The request arrives at HQ-R2, which translates it and forwards it to
   SRV-WEB.
2. SRV-WEB replies to its default gateway — the VIP — which is **HQ-R1**.
3. HQ-R1 translates the reply to **203.0.113.2** and sends it out.
4. The visitor receives a packet from 203.0.113.2 for a session they opened
   to 203.0.113.6, does not recognise it, and drops it.

The connection fails, and it fails in the most annoying way possible: the
request reaches the server, the server answers, and the browser still times
out. This is **asymmetric NAT** — the traffic goes out by a different path
from the one it came in by, and NAT makes the two paths visibly different.

**What we do about it**

Publish **one** address, 203.0.113.2. DNS and any documentation point there.
The second entry on HQ-R2 exists so that when HQ-R1 fails, the DMZ HSRP group
makes HQ-R2 active and the site becomes reachable on 203.0.113.6 — at which
point .2 is unreachable anyway, because the router owning it is down. The two
addresses are **alternatives in time, not in parallel**.

**Other options we considered**

- **Publish both** and let clients try either. Rejected: half of them fail
  for the reason above.
- **Round-robin DNS across both.** Same failure, intermittently, which is
  worse than consistently.
- **One address shared between the routers** at the public edge. Correct in
  principle and not possible here: the two routers face different ISPs with
  different /30s.

**What a real deployment would do**

Either take a provider-independent address block and advertise it with BGP
from both edges, so one address genuinely works through either path, or put
both servers behind a load balancer with a single virtual address. Both are
out of scope and both are the right answer.

**Test impact:** N1's expected result changes. It was "the page loads via
.2 and via .6". It becomes: **.2 loads; .6 does not load while HQ-R1 is
active, and that is correct.** Reaching the site on .6 is tested by failing
HQ-R1 over first.

---

## D-28 — Single-area OSPF, so the summary routes are not used yet

**What we chose**

All of OSPF is in **area 0**. The per-site summary routes designed in
docs/01 §7 are not configured.

**Why**

Route summarisation in OSPF happens at an **area boundary** — an ABR
summarising one area's routes before advertising them into another. With
every router in area 0 there is no boundary, so there is nowhere for a
summary to be created. Every router carries every prefix.

With six routers and about a dozen prefixes that is completely fine. Multiple
areas would add ABRs, area types and more ways to get it wrong, for no
benefit at this size.

**Why the summaries were still worth designing**

Because the addressing has to support them *before* you need them, and it
cannot be retrofitted. docs/01 gives each site one contiguous block —
172.16.0.0/24 for HQ, 172.16.1.0/25 for Douala, 172.16.1.128/25 for
Bafoussam — specifically so that each site *can* be expressed as a single
route. That property is now available whenever it is wanted:

- make each site its own OSPF area and summarise at the ABR, or
- keep single-area OSPF and use static summary routes at the edges.

Neither is possible if the addressing is scattered, and no amount of routing
configuration fixes scattered addressing later. **The summary design is the
part that had to be right now; using it is a change we can make at any
time.** Listed as a future improvement.

---

## Known Packet Tracer limitations

> Placeholder — anything PT cannot simulate, and the workaround used instead.
> Fill this in as we hit them during the build. The first candidates are the
> real database and the real banking application, which PT cannot run; we will
> stand in for them with a generic server and a service that proves
> reachability.


## D-29 — An email server at HQ, with its own ACL rules

**What we chose**

A fourth HQ server, **SRV-MAIL** at 172.16.0.135, running **only** the
EMAIL service (SMTP and POP3) for the domain bank.internal. It sits on
**HQ-CORE2**, and SERVERS-PROTECT permits TCP 25 and 110 to it from the
three user subnets and from nowhere else.

**Other options we considered**

- No email at all, treating it as outside the brief.
- Putting email on SRV-APP, which already runs a service.
- Putting it in the DMZ beside the web server.
- Permitting the whole bank (172.16.0.0/22) to reach it, rather than
  listing the three user subnets.

**Why we chose this**

The brief says the branches need "access to the central banking
services". We first read the HQ servers as web, database and application
plus network services. Re-reading it, an internal **mail** service is part
of what a bank's central services means in practice — staff at Douala and
Bafoussam need to write to HQ. Leaving it out would have been a narrow
reading of the requirement.

**Why its own server and not SRV-APP.** Least functionality (docs/08
section 5): a server that runs one service has one service to attack and
one to patch. Adding SMTP and POP3 to the application server would also
mean an ACL rule that could not distinguish "reach the app" from "reach
the mail", because both would be the same host.

**Why not in the DMZ.** The DMZ is for services the *internet* reaches.
Our mail is internal only — nobody outside the bank sends to it — so
putting it there would expose it for no benefit and would then need
DMZ-IN holes to let staff back in to collect their mail.

**Why HQ-CORE2.** SRV-APP and SRV-DB are both on HQ-CORE1. Putting mail on
the other core means one core failure costs at most two of the four HQ
servers rather than three. It does not fix the single-NIC weakness the F2b
test exposed, but it spreads the damage.

**Why the three user subnets and not 172.16.0.0/22.** Listing the whole
bank would be one line instead of six and would look tidier. It would also
silently permit the **management** subnet, the **DMZ** and the **VPN pool**
to reach the mail server. The DMZ one matters: a compromised web server
could then open a session to the mail service. Naming the three user
subnets costs five extra lines and keeps the permission to exactly the
people who need it.

**The subnetting consequence: none.** docs/01 sized the servers subnet for
3 servers + 20% growth = 4. SRV-MAIL is exactly that fourth server, so it
fitted without changing a single subnet, mask or DHCP range. This is the
clearest return on the growth allowance in the whole project — the
allowance was not decoration, it absorbed a real requirement we had
missed.

---

## D-30 — Three department VLANs per site, replacing the single user VLAN

**Date:** 2026-12-13. Raised by reviewer feedback: a bank's staff are not one
undifferentiated group, and a design that puts all of them in one broadcast
domain with one set of permissions does not reflect how a bank actually
works.

**Decision.** Replace the single VLAN 10 "USERS" at each site with three
department VLANs, the same IDs everywhere:

| VLAN | Name | Who |
|---|---|---|
| 10 | OPERATIONS | tellers, counter and back-office staff (renamed from USERS) |
| 11 | HR-ADMIN | human resources and administration |
| 12 | IT | the IT department |

PC counts: HQ 30 / 15 / 15, Douala 18 / 6 / 6, Bafoussam 14 / 3 / 3 — the
same 60, 30 and 20 totals as the brief.

**Why three, and why these.** Operations is much the largest group and the
one that uses the banking application constantly. HR-ADMIN handles personnel
records, which is exactly the kind of data that should not be reachable from
a counter PC. IT needs broader access to manage things, and should be
separable from both. Those are three genuinely different permission profiles,
which is the test for whether a VLAN is worth creating: *if two groups would
always get identical rules, they do not need separate VLANs.*

**Why keep VLAN 10 as OPERATIONS rather than renumbering.** The existing PCs,
DHCP bindings, ACL lines and test results all refer to VLAN 10. Renaming it
and keeping the ID means the largest department needs no re-cabling and the
smallest possible change to what already works. The two new VLANs take the
next free IDs.

**VLAN 99 is not a department** and was not touched. It is the network's own
management VLAN — switch SVIs and the administrator workstation. Calling it
"a user group" would be a category error, and it is worth stating explicitly
because a reader counting VLANs might otherwise think the bank has four
departments.

**Departments share switches.** A switch per department would need nine
access switches instead of six and leave most ports idle. Instead the VLAN is
a property of the **port**: each access switch carries ports in several VLANs
and its uplink trunk carries all of them tagged. Two PCs side by side can be
in different departments and unable to reach each other without a router. The
port plan is in docs/05.

### The subnetting consequence, which is the interesting part

**HQ and Douala cost nothing.** The departments subdivide the old user blocks
exactly:

- HQ: /26 + /27 + /27 = 64 + 32 + 32 = **128** = the old `172.16.0.0/25`
- Douala: /27 + /28 + /28 = 32 + 16 + 16 = **64** = the old `172.16.1.0/26`

Both end on the same boundary they used to, so nothing after them moved, and
**every ACL line that referred to those sites still covers all three
departments unchanged**. `172.16.0.0 0.0.0.127` matched the old /25 and
matches the three new subnets, because they occupy the same addresses.

**Bafoussam costs real complexity.** Three departments do not fit in its old
`172.16.1.128/27`: OPERATIONS alone needs 18 of the 30 usable addresses, and
what is left cannot be cut into two subnets that each survive losing a
network and a broadcast address. So OPERATIONS keeps the /27 and the two new
departments come from the free space further down the /25, at .168 and .176.

That free space exists only because D-04 gave **both** branches a /25 even
though Bafoussam's needs fitted a /26 — a decision taken for symmetry, which
turns out to be the reason this change was possible without renumbering
anything.

The price is paid in the access lists. Because HR-ADMIN and IT sit outside
`172.16.1.128/27`, every rule permitting a Bafoussam department to reach a
server needs **two extra lines** where HQ and Douala need none. And they must
be two exact `0.0.0.7` lines: the tempting single `172.16.1.168 0.0.0.15`
actually matches .160–.175, which includes the **management subnet** and
still misses half of IT (docs/08 §1.3).

**The general lesson.** Growing *inside* an existing block is free; growing
*outside* it costs a rule everywhere that block is named. That is an argument
for leaving contiguous space when you first allocate, and it is the clearest
practical reason in this project for why summarisable, contiguous allocation
is worth the effort.

### Alternatives rejected

- **One VLAN per department per site with different IDs at each site** (10,
  11, 12 at HQ; 20, 21, 22 at Douala…). Rejected for the same reason as
  D-11: VLAN IDs are locally significant, and reusing them means VLAN 11
  means HR-ADMIN everywhere, so every switch configuration reads the same.
- **Renumbering Bafoussam so its departments are contiguous.** It would give
  tidier ACLs, but it would change every Bafoussam address, including ones
  already tested and documented, to save two lines per rule. Not worth it.
- **Keeping one VLAN and separating departments with ACLs alone.** Hosts in
  one VLAN reach each other through the switch without passing a router, so
  an ACL on an SVI would never see that traffic — the same reason test A3
  passes trivially today (docs/04). Separation that the traffic never meets
  is not separation.

---
