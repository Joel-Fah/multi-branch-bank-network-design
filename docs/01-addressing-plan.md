# Addressing plan — DRAFT

> Status: draft. Nothing here is final until the sizing is checked against the
> final device count. This file is the **single source of truth** for every
> address used in the project: no address goes on a device unless it is written
> down here first.

## Base block

Private block allocated to the bank: **172.16.0.0/22**
(= 172.16.0.0 – 172.16.3.255, four /24s worth of space.)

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
