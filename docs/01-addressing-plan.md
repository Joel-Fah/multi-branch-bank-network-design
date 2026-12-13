# Addressing plan

> Status: **verified with my tutor** (steps 2 and 3). This replaces the earlier
> draft, which had the DMZ at 172.16.0.160/29 and the branch management
> subnets at /28 — both wrong, see section 9.
>
> This file is the **single source of truth** for every subnet in the project.
> Per-interface addresses live in docs/06-interface-addressing.md, and the two
> files must agree. No address goes on a device unless it is written down in
> one of them first.

---

## 1. Base block

Private block allocated to the bank: **172.16.0.0/22**
(= 172.16.0.0 – 172.16.3.255, four /24s worth of space.)

Public addresses are **not** taken from this block. The simulated ISP uses
203.0.113.0/24, a documentation range (RFC 5737), covered in section 7.

## 2. Why not one /24 per subnet?

The easy thing would be to give every subnet its own /24: 172.16.0.0/24 for HQ
users, 172.16.1.0/24 for Douala users, and so on. We did not do that, for two
reasons.

The first is waste. A /24 has 254 usable addresses. Bafoussam needs about 21.
That means 233 addresses sitting unused in that one subnet. It gets sillier on
the router-to-router links: a link between two routers has exactly two ends, so
it needs 2 addresses, and giving it a /24 wastes 252.

The second reason matters more for this project. Giving everything the same
mask is not VLSM — it is the opposite of it. VLSM means Variable Length Subnet
Mask: the mask changes from subnet to subnet depending on how many hosts that
subnet really has. Sizing each subnet to its real need is the skill this
project is about, so using /24 everywhere would skip the whole exercise.

## 3. Does everything fit in a single /24?

Before choosing a /22 I checked whether a single /24 would have been enough. A
/24 is 256 addresses in total. Here is what we actually need, counting the
whole size of each subnet (not just the usable addresses, because the network
and broadcast addresses are consumed too):

| Subnet | Size |
|---|---|
| HQ departments (/26 + /27 + /27) | 128 |
| Douala departments (/27 + /28 + /28) | 64 |
| Bafoussam departments (/27 + /29 + /29) | 48 |
| **Departments subtotal** | **240** |
| HQ servers (/28) | 16 |
| Management × 3 sites | 16 + 8 + 8 = 32 |
| **Total** | **304** |

304 > 256, so it does not fit. The department VLANs alone already eat 240 of the 256,
which leaves only 32 addresses for the servers, all three management subnets,
the DMZ, the VPN pool, every router-to-router link and every loopback. (And
that is before the DMZ, the VPN pool and the infrastructure links, so the real
total is much higher — the answer only gets more "no".)

So a /24 is out. The next size up is a /23, which is 512 addresses. That does
fit 288 with room left over, but it leaves no space for a whole new site, and
the bank may open another branch. A /22 is 1024 addresses: it holds everything
comfortably and still leaves a complete spare /24 (172.16.3.0/24) for a future
branch, without having to renumber anything we have already built.

That is why the block is 172.16.0.0/22.

## 4. CIDR vs classful addressing

It is worth being clear about this, because the old "class A / class B / class
C" idea still gets taught and it causes confusion with what we are doing here.

In the original design of the internet, the first bits of an address decided
the mask for you. An address starting 192.168 was "class C" and automatically
had a /24 mask; 172.16 was "class B" and automatically had a /16. You did not
choose — the class chose for you. That is called classful addressing.

It was replaced by CIDR (Classless Inter-Domain Routing) in 1993, because
classful addressing wasted enormous amounts of space: an organisation that
needed 300 addresses was too big for a class C (254) and so got a class B,
65534 addresses, and wasted 65000 of them.

With CIDR the class no longer means anything. The mask can end at any bit
position, and you write it explicitly after the address. That is all the /26 in
172.16.1.0/26 is: it says the first 26 bits are the network part and the
remaining 6 bits are for hosts. Nothing about the address itself implies it —
we are the ones choosing 26.

This matters in practice for us in two ways. First, we are free to use 172.16
with a /22 and then cut /25s, /26s, /27s, /28s, /29s and /30s out of it, even
though "class B" would have said 172.16 means /16. Second, Packet Tracer still
behaves in the old classful way in one place: when you type an IP address
starting with 172.16 into a device, it auto-fills the mask as 255.255.0.0, the
class B default. That is wrong for us every single time and has to be
overwritten. It is listed in the traps section of
docs/03-implementation-log.md.

---

## 5. Step 2 — How many addresses does each subnet actually need?

### The counting rules

1. **Count every address that lives in the subnet, not just the PCs.** A subnet
   also has to hold the default gateway, and — where there is first-hop
   redundancy — *three* router addresses, not one: the HSRP virtual IP that the
   hosts point at, plus the real interface address on each of the two core
   switches.
2. **Count what could be plugged in, not what is plugged in today.** Every
   access port on a switch is a device that will one day ask for an address.
   A 2960-24TT has 24 access ports, so a switch is worth 24 hosts whether or
   not they all exist yet.
3. **Leave the first five usable addresses out of the DHCP pool**: the
   gateway(s) plus a reserve for printers, spare switches and anything else
   that later needs a fixed address. Handing out a static address from inside
   a DHCP range is how you get duplicate IPs a month later.
4. **Round up to the next power of two, then subtract 2** (the network address
   and the broadcast address are never usable).

### The host-count table

| Subnet | Devices today | Gateway addresses | Reserve | Needed today | Max if every port is used | Prefix chosen | Usable | Spare |
|---|---|---|---|---|---|---|---|---|
| HQ OPERATIONS (VLAN 10) | 30 PCs | 3 (HSRP VIP + 2 cores) | 2 | **39** | 3 switches shared, VLAN by port | **/26** | 62 | 23 |
| HQ HR-ADMIN (VLAN 11) | 15 PCs | 3 (HSRP VIP + 2 cores) | — | **21** | 3 switches shared, VLAN by port | **/27** | 30 | 9 |
| HQ IT (VLAN 12) | 15 PCs | 3 (HSRP VIP + 2 cores) | — | **21** | 3 switches shared, VLAN by port | **/27** | 30 | 9 |
| HQ servers (VLAN 20) | 3 servers | 3 (HSRP VIP + 2 cores) | — | **6** | ~11 with more servers | **/28** | 14 | 8 |
| HQ management (VLAN 99) | 5 switch SVIs | 1 (HSRP VIP) | — | **6** | ~10 with more switches | **/28** | 14 | 8 |
| HQ DMZ (VLAN 30) | 1 web server | 3 (HSRP VIP + 2 routers) | — | **4** | 6 | **/29** | 6 | 2 |
| HQ VPN pool | up to 14 teleworkers | — | — | **14** | 14 | **/28** | 14 | 0 |
| Douala OPERATIONS (VLAN 10) | 18 PCs | 1 (router subif) | 4 | **27** | 2 switches shared, VLAN by port | **/27** | 30 | 3 |
| Douala HR-ADMIN (VLAN 11) | 6 PCs | 1 (router subif) | — | **9** | 2 switches shared, VLAN by port | **/28** | 14 | 5 |
| Douala IT (VLAN 12) | 6 PCs | 1 (router subif) | — | **9** | 2 switches shared, VLAN by port | **/28** | 14 | 5 |
| Douala management (VLAN 99) | 2 switch SVIs | 1 (router subif) | — | **3** | 6 | **/29** | 6 | 3 |
| Bafoussam OPERATIONS (VLAN 10) | 14 PCs | 1 (router subif) | 4 | **22** | 1 switch shared, VLAN by port | **/27** | 30 | 8 |
| Bafoussam HR-ADMIN (VLAN 11) | 3 PCs | 1 (router subif) | — | **5** | 1 switch shared, VLAN by port | **/29** | 6 | 1 |
| Bafoussam IT (VLAN 12) | 3 PCs | 1 (router subif) | — | **5** | 1 switch shared, VLAN by port | **/29** | 6 | 1 |
| Bafoussam management (VLAN 99) | 1 switch SVI | 1 (router subif) | — | **2** | 6 | **/29** | 6 | 4 |

### Where each prefix comes from

The counting rule for a department is the same everywhere: **PCs × 1.2,
rounded up, plus the gateway addresses** — 3 at HQ because HSRP needs a
virtual address and one per core, 1 at a branch where a single router
sub-interface is the gateway.

- **HQ OPERATIONS → /26.** 30 × 1.2 = 36, + 3 HSRP = 39. A /27 gives 30
  usable, short by nine. So /26.
- **HQ HR-ADMIN and HQ IT → /27 each.** 15 × 1.2 = 18, + 3 = 21. A /28 gives
  14 usable, short by seven. So /27.
- **Douala OPERATIONS → /27.** 18 × 1.2 = 22, + 1 = 23. A /28 gives 14, short
  by nine. So /27.
- **Douala HR-ADMIN and IT → /28 each.** 6 × 1.2 = 8, + 1 = 9. A /29 gives 6,
  short by three. So /28.
- **Bafoussam OPERATIONS → /27.** 14 × 1.2 = 17, + 1 = 18. A /28 gives 14,
  short by four. So /27 — the same prefix the old single user subnet had.
- **Bafoussam HR-ADMIN and IT → /29 each.** 3 × 1.2 = 4, + 1 = 5. A /29 gives
  exactly 6, so it fits with one spare. This is the tightest subnet in the
  plan and it is deliberate: see section 8.
- **HQ servers, HQ management → /28.** Both need about 6 addresses now. A /29
  (6 usable) would fit today with zero room to add a single server or switch,
  so /28 for the headroom.
- **HQ DMZ → /29.** 1 server + 3 router addresses = 4. A /30 gives 2 usable,
  far too small. /29 gives 6.
- **HQ VPN pool → /28.** 14 usable, i.e. 14 teleworkers connected at once.
- **Branch management → /29.** Douala needs 3 addresses, Bafoussam 2. A /30
  (2 usable) would fit Bafoussam exactly and fail Douala, and would leave no
  room for a second switch anywhere. /29 gives 6 at both sites and keeps the
  two branches identical, which makes the configs easier to compare.

---

## 6. Step 3 — The allocation

### The two layout rules

- **Each site gets one contiguous block**, so the site can be advertised to the
  rest of the network as a *single summary route* instead of one route per
  VLAN. That keeps the routing tables small (see section 8).
- **Inside each block, allocate largest subnet first.** A subnet has to start
  on an address that is a multiple of its own size, so if you place the small
  ones first you strand gaps that nothing fits into.

### Why the DMZ moved from .160 to .176

This is the change from the earlier draft, and it is a good illustration of the
largest-first rule.

The first draft had no VPN pool. HQ was laid out: users /25 (.0–.127), servers
/28 (.128–.143), management /28 (.144–.159), and then the DMZ /29 went straight
after at **.160**–.167.

Then the teleworker VPN pool was added, needing a /28. Working largest-first,
the three /28s have to be placed before the /29, so the VPN /28 takes the next
free /28 boundary at **.160**–.175, and the DMZ /29 moves down the queue to
**.176**–.183.

It is worth seeing why doing it the other way round is worse. Suppose we kept
the DMZ at .160–.167 and then tried to add the VPN /28. A /28 must start on a
multiple of 16, so the next place it could go is .176. That would leave
.168–.175 stranded — eight addresses, too small for a /28, usable only as
another /29. Allocating largest-first avoids that hole entirely.

### HQ Yaoundé — 172.16.0.0/24

| Subnet | Purpose | VLAN | Range | Usable | Broadcast |
|---|---|---|---|---|---|
| 172.16.0.0/26 | OPERATIONS | 10 | .0 – .63 | .1 – .62 (62) | .63 |
| 172.16.0.64/27 | HR-ADMIN | 11 | .64 – .95 | .65 – .94 (30) | .95 |
| 172.16.0.96/27 | IT | 12 | .96 – .127 | .97 – .126 (30) | .127 |
| 172.16.0.128/28 | Servers | 20 | .128 – .143 | .129 – .142 (14) | .143 |
| 172.16.0.144/28 | Management | 99 | .144 – .159 | .145 – .158 (14) | .159 |
| 172.16.0.160/28 | VPN pool (teleworkers) | — | .160 – .175 | .161 – .174 (14) | .175 |
| 172.16.0.176/29 | DMZ (public web) | 30 | .176 – .183 | .177 – .182 (6) | .183 |
| 172.16.0.184 – .255 | Reserved for growth | — | .184 – .255 | — | — |

No overlaps, no gaps, and 72 addresses still free at the top.

**The three departments subdivide the old user block exactly.** What used to
be one `172.16.0.0/25` is now /26 + /27 + /27 = 64 + 32 + 32 = **128**, the
same 128 addresses, ending on the same boundary at .127. Nothing after it
moved: servers still start at .128. This matters beyond tidiness — it means
every access list that referred to HQ users as `172.16.0.0 0.0.0.127` still
covers all three departments and **needs no change at all**.

### Douala — 172.16.1.0/25

| Subnet | Purpose | VLAN | Range | Usable | Broadcast |
|---|---|---|---|---|---|
| 172.16.1.0/27 | OPERATIONS | 10 | .0 – .31 | .1 – .30 (30) | .31 |
| 172.16.1.32/28 | HR-ADMIN | 11 | .32 – .47 | .33 – .46 (14) | .47 |
| 172.16.1.48/28 | IT | 12 | .48 – .63 | .49 – .62 (14) | .63 |
| 172.16.1.64/29 | Management | 99 | .64 – .71 | .65 – .70 (6) | .71 |
| 172.16.1.72 – .127 | Reserved for growth | — | .72 – .127 | — | — |

Douala subdivides exactly too: /27 + /28 + /28 = 32 + 16 + 16 = **64**, the
old `172.16.1.0/26`, ending on the same boundary at .63 so management still
begins at .64. As at HQ, the ACL line `172.16.1.0 0.0.0.63` still covers all
three departments unchanged.

### Bafoussam — 172.16.1.128/25

| Subnet | Purpose | VLAN | Range | Usable | Broadcast |
|---|---|---|---|---|---|
| 172.16.1.128/27 | OPERATIONS | 10 | .128 – .159 | .129 – .158 (30) | .159 |
| 172.16.1.160/29 | Management | 99 | .160 – .167 | .161 – .166 (6) | .167 |
| 172.16.1.168/29 | HR-ADMIN | 11 | .168 – .175 | .169 – .174 (6) | .175 |
| 172.16.1.176/29 | IT | 12 | .176 – .183 | .177 – .182 (6) | .183 |
| 172.16.1.184 – .255 | Reserved for growth | — | .184 – .255 | — | — |

**Bafoussam is the interesting one, and it is where the /25 earns its keep.**
Unlike HQ and Douala, Bafoussam's departments do **not** subdivide its old
user subnet. Three departments cannot fit inside `172.16.1.128/27`: the
OPERATIONS department alone needs 18 addresses of the 30, leaving 12 — not
enough for two more subnets once each loses a network and a broadcast
address. So OPERATIONS keeps the /27 unchanged and HR-ADMIN and IT are cut
from the **free space further down the /25**, at .168 and .176, just past the
management subnet.

That free space exists only because we gave both branches a /25 in section 6,
even though Bafoussam's original needs fitted a /26. At the time that looked
like a tidiness decision — "both branches get the same size". It is the
reason this change was possible without renumbering anything.

**It is not free, though.** Because the two new subnets sit outside
`172.16.1.128/27`, the access-list line that covered Bafoussam users no
longer covers Bafoussam. Every rule that permits a Bafoussam department to
reach a server now needs **two more lines**, one per new subnet — where HQ
and Douala needed none. That is the price of growing outside the original
block instead of inside it, and it is a good illustration of why contiguous
allocation is worth something.

### Summary of the whole block

| Block | Purpose |
|---|---|
| 172.16.0.0/24 | HQ Yaoundé |
| 172.16.1.0/25 | Douala |
| 172.16.1.128/25 | Bafoussam |
| 172.16.2.0/24 | Infrastructure (links, tunnels, loopbacks) |
| 172.16.3.0/24 | Reserved for a future branch |

## 7. Infrastructure and public addressing

### Infrastructure — 172.16.2.0/24

Point-to-point links get a **/30**: two usable addresses, one for each end, and
nothing wasted. Loopbacks get a **/32**, a single address, because a loopback is
a virtual interface with no second end.

| Purpose | Subnet | A end | B end |
|---|---|---|---|
| HQ-R1 ↔ HQ-CORE1 | 172.16.2.0/30 | .1 (HQ-R1 G0/1) | .2 (HQ-CORE1 Gi0/1) |
| HQ-R2 ↔ HQ-CORE2 | 172.16.2.4/30 | .5 (HQ-R2 G0/1) | .6 (HQ-CORE2 Gi0/1) |
| Tunnel HQ-R1 ↔ DLA-R1 | 172.16.2.8/30 | .9 (HQ-R1 Tu1) | .10 (DLA-R1 Tu1) |
| Tunnel HQ-R2 ↔ DLA-R1 | 172.16.2.12/30 | .13 (HQ-R2 Tu1) | .14 (DLA-R1 Tu2) |
| Tunnel HQ-R1 ↔ BAF-R1 | 172.16.2.16/30 | .17 (HQ-R1 Tu2) | .18 (BAF-R1 Tu1) |
| Tunnel HQ-R2 ↔ BAF-R1 | 172.16.2.20/30 | .21 (HQ-R2 Tu2) | .22 (BAF-R1 Tu2) |
| Free for growth | 172.16.2.24 – .240 | — | — |
| Loopback0 HQ-R1 | 172.16.2.241/32 | — | — |
| Loopback0 HQ-R2 | 172.16.2.242/32 | — | — |
| Loopback0 HQ-CORE1 | 172.16.2.243/32 | — | — |
| Loopback0 HQ-CORE2 | 172.16.2.244/32 | — | — |
| Loopback0 DLA-R1 | 172.16.2.245/32 | — | — |
| Loopback0 BAF-R1 | 172.16.2.246/32 | — | — |

Four tunnels, not two: each branch has a tunnel to **both** HQ edge routers, so
losing one HQ router does not cut a branch off.

### Public / ISP — 203.0.113.0/24

These are documentation addresses standing in for real public ones. All /30.

| Link | Subnet | ISP end | Customer end |
|---|---|---|---|
| HQ-R1 ↔ ISP-A | 203.0.113.0/30 | .1 (ISP-A G0/0) | .2 (HQ-R1 G0/0) |
| HQ-R2 ↔ ISP-B | 203.0.113.4/30 | .5 (ISP-B G0/0) | .6 (HQ-R2 G0/0) |
| DLA-R1 ↔ ISP-A | 203.0.113.8/30 | .9 (ISP-A G0/1) | .10 (DLA-R1 G0/0) |
| BAF-R1 ↔ ISP-B | 203.0.113.12/30 | .13 (ISP-B G0/1) | .14 (BAF-R1 G0/0) |
| ISP-A ↔ ISP-B | 203.0.113.16/30 | .17 (ISP-A G0/2) | .18 (ISP-B G0/2) |

### The rest of the internet — 198.51.100.0/24

One more documentation range (RFC 5737) stands in for "somewhere out on the
internet", so that NAT and the DMZ rules can be tested from a host that is
genuinely outside the bank rather than pretending.

| Device | Interface | Address | Notes |
|---|---|---|---|
| ISP-A | Gi0/0/0 | 198.51.100.1/24 | on an added HWIC-1GE-SFP + GLC-T, slot 0/0 |
| INTERNET-PC | Fa0 | 198.51.100.10/24 | external test host, gateway 198.51.100.1 |

Why a third range and not more of 203.0.113.0/24: keeping them separate makes
the roles obvious at a glance. **203.0.113.0/24 is the link between us and the
provider**; **198.51.100.0/24 is the world beyond the provider**. A packet
with a 198.51.100.x address is one that has genuinely left our ISP, which is
exactly what a NAT test needs to prove.

Neither range overlaps 172.16.0.0/22, and neither overlaps the other.

### Summary routes

This is the payoff for giving each site one contiguous block. Instead of
advertising every subnet separately, each site can be announced as one route:

| Site | Summary route | Replaces |
|---|---|---|
| HQ Yaoundé | 172.16.0.0/24 | 5 subnets (users, servers, management, VPN, DMZ) |
| Douala | 172.16.1.0/25 | 2 subnets (users, management) |
| Bafoussam | 172.16.1.128/25 | 2 subnets (users, management) |
| Infrastructure | 172.16.2.0/24 | 6 /30s and 6 /32s |
| Whole bank | 172.16.0.0/22 | everything, as seen from outside |

So a branch router needs one route to reach all of HQ, instead of five. If the
blocks had been handed out in the order the subnets were invented, no summary
would be possible and every router would carry every subnet.

## 8. ⚠ Bafoussam: the DHCP pool is tight

Worth writing down, because it looks fine until you do the subtraction.

Bafoussam OPERATIONS has a **/27**: 30 usable addresses (.129 – .158),
against 14 PCs today. That is comfortable. The tight ones now are its two
new departments:

| | HR-ADMIN /29 | IT /29 |
|---|---|---|
| Usable addresses | 6 | 6 |
| Gateway | −1 | −1 |
| **Left for DHCP** | **5** (.170 – .174) | **5** (.178 – .182) |
| PCs today | 3 | 3 |
| **Spare** | **2** | **2** |

Each fits with two addresses to spare — correct by the sizing rule (3 × 1.2
= 4, plus the gateway = 5, and a /29 gives 6), and genuinely small. A fourth
PC in either department still fits; a fifth does not, and the subnet would
have to grow to a /28. There is room immediately above IT (.184 onwards is
free), so that growth would not need renumbering — but it would need a new
ACL line, for the reason given in section 6.

The older warning still stands in a different form: sizing on today's count
makes a subnet look roomier than it is, because the gateway and the reserve
come out of the same pool. A /29 with 3 PCs is not "half empty"; it is two
PCs from full.

## 9. Correction history

The earlier draft of this file was wrong in two places. Both were caught by
cross-checking it against docs/06-interface-addressing.md before anything was
built.

| What the draft said | What is correct | Why it changed |
|---|---|---|
| DMZ = 172.16.0.160/29 | DMZ = 172.16.0.**176**/29 | The VPN pool /28 was added and, allocating largest-first, took .160–.175. See section 6. |
| Douala management = 172.16.1.64/**28** | 172.16.1.64/**29** (.65–.70, broadcast .71) | 3 addresses needed; a /29 is the right size and keeps both branches identical. |
| Bafoussam management = 172.16.1.160/**28** | 172.16.1.160/**29** (.161–.166, broadcast .167) | Same. |

### Why the mask must match on every device in a subnet

The /28-vs-/29 mistake is the dangerous kind, because every address involved is
valid under *both* masks — .65, .66 and .67 sit inside 172.16.1.64/28 and
inside 172.16.1.64/29. Nothing looks wrong when you type it in.

What breaks is that the mask is how a device works out which addresses are
local and where the subnet ends. If DLA-R1's subinterface is configured /29 and
DLA-SW1's SVI is configured /28, the two disagree about two things:

- **The broadcast address.** /29 says .71, /28 says .79. A broadcast sent by
  one is not recognised as a broadcast by the other.
- **Which addresses are on the same subnet.** The switch with the /28 thinks
  .72–.78 are local neighbours it can ARP for directly. The router with the /29
  thinks they are somewhere else and should be routed. Traffic to those
  addresses would behave differently depending on which device you asked.

The symptom is horrible to debug, because basic pings between .65, .66 and .67
all work perfectly — the mismatch only shows up at the edges of the subnet.

So the rule is: **the mask is a property of the subnet, not of the device.**
Every router subinterface and every switch SVI in a subnet must carry exactly
the same prefix length. The masks here are now consistent between this file and
docs/06.

---

## 10. VLAN IDs

The same IDs are used at every site. The reasoning is in D-11 in
docs/02-design-decisions.md.

| VLAN ID | Name | Site | Subnet | Gateway |
|---|---|---|---|---|
| 10 | OPERATIONS | HQ | 172.16.0.0/26 | 172.16.0.1 (HSRP VIP) |
| 11 | HR-ADMIN | HQ | 172.16.0.64/27 | 172.16.0.65 (HSRP VIP) |
| 12 | IT | HQ | 172.16.0.96/27 | 172.16.0.97 (HSRP VIP) |
| 20 | SERVERS | HQ | 172.16.0.128/28 | 172.16.0.129 (HSRP VIP) |
| 30 | DMZ | HQ | 172.16.0.176/29 | 172.16.0.177 (HSRP VIP) |
| 99 | MANAGEMENT | HQ | 172.16.0.144/28 | 172.16.0.145 (HSRP VIP) |
| 10 | OPERATIONS | Douala | 172.16.1.0/27 | 172.16.1.1 (DLA-R1 G0/1.10) |
| 11 | HR-ADMIN | Douala | 172.16.1.32/28 | 172.16.1.33 (DLA-R1 G0/1.11) |
| 12 | IT | Douala | 172.16.1.48/28 | 172.16.1.49 (DLA-R1 G0/1.12) |
| 99 | MANAGEMENT | Douala | 172.16.1.64/29 | 172.16.1.65 (DLA-R1 G0/1.99) |
| 10 | OPERATIONS | Bafoussam | 172.16.1.128/27 | 172.16.1.129 (BAF-R1 G0/1.10) |
| 11 | HR-ADMIN | Bafoussam | 172.16.1.168/29 | 172.16.1.169 (BAF-R1 G0/1.11) |
| 12 | IT | Bafoussam | 172.16.1.176/29 | 172.16.1.177 (BAF-R1 G0/1.12) |
| 99 | MANAGEMENT | Bafoussam | 172.16.1.160/29 | 172.16.1.161 (BAF-R1 G0/1.99) |
| 999 | NATIVE-UNUSED | all sites | none | none — carries no traffic by design |

**VLAN 99 is not a department.** It is the network's own management VLAN —
switch SVIs and the administrator workstation — and no ordinary staff PC is
ever placed in it. The three departments are VLANs 10, 11 and 12. VLAN 20 is
servers and VLAN 30 the DMZ, which are not departments either.

**Departments share switches; the VLAN is decided per port.** We did not buy
a switch per department. Each access switch carries ports in several VLANs,
assigned with `switchport access vlan <id>`, and the trunk to the core or
router carries all of them tagged. The per-switch port plan is in
`docs/05-topology-and-cabling.md`.

## 11. Per-interface assignments

Moved to **docs/06-interface-addressing.md**, which lists every addressed
interface with its device, VLAN, IP, mask, gateway and notes, one section per
site. Keeping them in one place stops the two files drifting apart — which is
exactly what went wrong once already (section 9).
