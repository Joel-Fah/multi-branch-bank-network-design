# Addressing plan — DRAFT

> Status: draft. Nothing here is final until the sizing is checked against the
> final device count. This file is the **single source of truth** for every
> address used in the project: no address goes on a device unless it is written
> down here first.

## Base block

Private block allocated to the bank: **172.16.0.0/22**
(= 172.16.0.0 – 172.16.3.255, four /24s worth of space.)

## Why not one /24 per subnet?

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

## Does everything fit in a single /24?

Before choosing a /22 I checked whether a single /24 would have been enough. A
/24 is 256 addresses in total. Here is what we actually need, counting the
whole size of each subnet (not just the usable addresses, because the network
and broadcast addresses are consumed too):

| Subnet | Size |
|---|---|
| HQ users (/25) | 128 |
| Douala users (/26) | 64 |
| Bafoussam users (/27) | 32 |
| **Users subtotal** | **224** |
| HQ servers (/28) | 16 |
| Management × 3 sites (/28 each) | 48 |
| **Total** | **288** |

288 > 256, so it does not fit. The user VLANs alone already eat 224 of the 256,
which leaves only 32 addresses for the servers, all three management VLANs, the
DMZ, every router-to-router link and every loopback. (And 288 is before the DMZ
/29 and the infrastructure links, so the real total is higher still — the
answer only gets more "no".)

So a /24 is out. The next size up is a /23, which is 512 addresses. That does
fit 288 with room left over, but it leaves no space for a whole new site, and
the bank may open another branch. A /22 is 1024 addresses: it holds everything
comfortably and still leaves a complete spare /24 (172.16.3.0/24) for a future
branch, without having to renumber anything we have already built.

That is why the block is 172.16.0.0/22.

## CIDR vs classful addressing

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
with a /22 and then cut /25s, /26s, /27s, /28s and /30s out of it, even though
"class B" would have said 172.16 means /16. Second, Packet Tracer still behaves
in the old classful way in one place: when you type an IP address starting with
172.16 into a device, it auto-fills the mask as 255.255.0.0, the class B
default. That is wrong for us every single time and has to be overwritten. It
is listed in the traps section of docs/03-implementation-log.md.

## Sizing logic

The plan is **VLSM**: each subnet is sized to the number of hosts it actually
needs, instead of giving every network the same mask. Two rules drive it:

1. **Count every address that lives in the subnet, not just the PCs.** A subnet
   also has to hold the default gateway, and — where there is first-hop
   redundancy — *three* router addresses, not one.
2. **Round up to the next power of two, then subtract 2** (network address and
   broadcast address are not usable).

Applying that to the three user VLANs:

- **HQ users:** 60 PCs + 3 HSRP addresses (the virtual IP that PCs use as their
  gateway, plus the real interface address on each of the two core switches)
  = **63 hosts needed**. A /26 gives only 62 usable → too small by one. So the
  HQ user VLAN is a **/25** (126 usable). This is the classic trap in the whole
  plan: counting only the PCs would have given a /26 that fails the day HSRP is
  configured.
- **Douala users:** 30 PCs + 1 gateway = **31 hosts needed**. A /27 gives 30
  usable → one short. So Douala is a **/26** (62 usable).
- **Bafoussam users:** 20 PCs + 1 gateway = **21 hosts needed**. A /27 gives 30
  usable → fits, with room to spare. So Bafoussam is a **/27**.

Two further principles:

- **Each site gets one contiguous block**, so the site can be advertised to the
  rest of the network as a *single summary route* instead of one route per VLAN.
  That keeps routing tables small and is the main reason the blocks are laid out
  in the order below rather than packed as tightly as possible.
- **Growth space is left inside each site block** rather than handed to another
  site, so a new VLAN at HQ does not break the summary.

## Allocation table

| Site | Subnet | Purpose | Usable |
|---|---|---|---|
| HQ (172.16.0.0/24) | 172.16.0.0/25 | Users VLAN | 126 |
| | 172.16.0.128/28 | Servers VLAN | 14 |
| | 172.16.0.144/28 | Management VLAN | 14 |
| | 172.16.0.160/29 | DMZ (public web) | 6 |
| | 172.16.0.168–.255 | Reserved for growth | — |
| Douala (172.16.1.0/25) | 172.16.1.0/26 | Users VLAN | 62 |
| | 172.16.1.64/28 | Management VLAN | 14 |
| Bafoussam (172.16.1.128/25) | 172.16.1.128/27 | Users VLAN | 30 |
| | 172.16.1.160/28 | Management VLAN | 14 |
| Infrastructure | 172.16.2.0/24 | Tunnels /30, HQ links /30, loopbacks /32 | — |
| Future branch | 172.16.3.0/24 | Reserved | — |

Public / ISP space is **not** taken from this block. The ISP side uses the
documentation ranges 203.0.113.0/24 and 198.51.100.0/24 (see
docs/02-design-decisions.md).

## VLAN IDs

> TO FILL IN — one row per VLAN: ID, name, site, subnet, gateway.

| VLAN ID | Name | Site | Subnet | Gateway |
|---|---|---|---|---|
| | | | | |

## Per-interface assignments

> TO FILL IN — one row per device interface that carries an IP address:
> device, interface, IP/mask, role (HSRP active/standby, trunk, WAN link…).

| Device | Interface | IP / mask | Role / notes |
|---|---|---|---|
| | | | |

## Infrastructure breakdown (172.16.2.0/24)

> TO FILL IN. Point-to-point links get /30 (2 usable: one per end); loopbacks
> get /32. Suggested split to be confirmed:
> - /30s for the HQ internal router↔core links
> - /30s for the GRE/IPsec tunnel endpoints to each branch
> - /32s for router loopbacks (router IDs, management targets)

| Purpose | Subnet / address | A end | B end |
|---|---|---|---|
| | | | |
