# Multi-Branch Bank Network: Design and Implementation Report

**Course:** Network Design and Implementation  
**Tool:** Cisco Packet Tracer 9.0.1

---

# Part I — Addressing

*Sections 1 to 8 are our subnetting report. They cover how we read the
problem and how we divided the address space. Part II continues from the
plan into the network we actually built.*

## 1. Understanding the problem

We had to design the network of a bank with three sites, and our main
learning goal was subnetting. Since most details were not given, we made
our own decisions and justify them below.

### Problem statement

The bank has a headquarters in Yaoundé (60 computers, plus web, database
and main servers), a branch in Douala (30 computers) and a branch in
Bafoussam (20 computers). The branches use a banking application hosted at
the headquarters. The network must provide secure communication between
sites, access to the central banking services, automatic IP (Internet
Protocol) addressing, secure remote connectivity, and redundant
connectivity at the headquarters.

### How we interpreted the requirements

| Requirement | What we decided |
|---|---|
| Secure communication between sites | Encrypted Virtual Private Network (VPN) tunnels, using Generic Routing Encapsulation (GRE) over Internet Protocol Security (IPsec), between each branch and the headquarters (HQ) |
| Access to central services | All servers at HQ; branches reach them through the tunnels |
| Automatic IP addressing | Dynamic Host Configuration Protocol (DHCP) for all user personal computers (PCs) |
| Secure remote connectivity | Secure Shell (SSH)-only management from an admin subnet; an address pool reserved for teleworkers |
| Redundancy at HQ | Two edge routers, two internet providers, two core switches with Hot Standby Router Protocol (HSRP) |

### Assumptions

- Every subnet gets 20% extra room for future growth.
- About 10 staff may work remotely at the same time.
- There are no network printers.
- The internet providers are simulated with routers in Packet Tracer.

### Methodology

We worked top-down: first understand the requirements, then design the
whole network — addressing, topology, services and security — and only
then build it in Packet Tracer, layer by layer, testing each layer before
starting the next. For the addressing, our steps were: count the addresses
each subnet needs, divide our address block with Variable Length Subnet
Masking (VLSM), give every interface its address, and cross-check
everything for overlaps and mistakes.

## 2. Addressing fundamentals

We chose the private block 172.16.0.0/22 (1,024 addresses) for the whole
bank, and we divide it with VLSM.

**Why 172.16 and not 192.168?** All three private ranges (10.x, 172.16.x
and 192.168.x) work the same way for subnetting. We avoided 192.168
because most home routers use 192.168.0.x or 192.168.1.x. If a
teleworker's home network used the same addresses as a bank subnet, their
VPN connection would break.

**Why not one /24 per subnet?** A /24 gives 254 usable addresses.
Bafoussam needs about 25, and a link between two routers needs only 2, so
most addresses would be wasted. Above all, giving every network a /24
involves no subnetting at all, which is the point of this exercise.

**Why a /22?** Everything does not fit in a single /24. The user subnets
alone need 128 + 64 + 32 = 224 addresses, and adding the other subnets
goes well past 256. A /23 would barely fit with no room to grow, so we
took a /22. This leaves a full spare /24 for a future branch.

**Classless Inter-Domain Routing (CIDR) vs classful addressing.** The old
classes (A, B, C) had fixed masks of /8, /16 and /24. They were replaced
by CIDR in 1993. With CIDR, the mask can end at any bit, and the /26
notation is just how we write it.

### The basic formula

An IPv4 (Internet Protocol version 4) address has 32 bits. The prefix is
the number of network bits, so the host bits are h = 32 − prefix. Every
subnet loses two addresses: the network address (all host bits 0) and the
broadcast address (all host bits 1). So:

**usable = 2^h − 2**

| Prefix | Mask | Host bits | Block size | Usable |
|---|---|---|---|---|
| /24 | 255.255.255.0 | 8 | 256 | 254 |
| /25 | 255.255.255.128 | 7 | 128 | 126 |
| /26 | 255.255.255.192 | 6 | 64 | 62 |
| /27 | 255.255.255.224 | 5 | 32 | 30 |
| /28 | 255.255.255.240 | 4 | 16 | 14 |
| /29 | 255.255.255.248 | 3 | 8 | 6 |
| /30 | 255.255.255.252 | 2 | 4 | 2 |

Example in binary: a /26 mask is 26 ones followed by 6 zeros,
11111111.11111111.11111111.11000000, which is 255.255.255.192.

Packet Tracer trap: when you type an IP address, it fills in the old
classful mask (255.255.0.0 for 172.16.x.x). We always overwrote it with
our real mask.

## 3. Host count

Before dividing the block, we counted how many addresses each subnet
needs, using the same method every time:

1. Count the devices in the subnet.
2. Add 20% for growth: multiply by 1.2 and round up (we can't have 3.6 servers).
3. Add the gateway addresses: 1 for a single router, 3 where HSRP is used.
4. Choose the smallest subnet where 2^h − 2 is at least the total.

**Why HSRP costs 3 addresses.** At HQ, two core switches share the gateway
job so the network survives if one fails. Each switch keeps its own real
address, and they share a third, virtual address. The PCs use the virtual
one as their gateway, so the subnet needs 3 gateway addresses instead of 1.

| Subnet | Devices | With growth | Gateway | Total | Prefix | Usable | Spare |
|---|---|---|---|---|---|---|---|
| HQ OPERATIONS (VLAN 10) | 30 PCs | 36 | 3 | 39 | /26 | 62 | 23 |
| HQ HR-ADMIN (VLAN 11) | 15 PCs | 18 | 3 | 21 | /27 | 30 | 9 |
| HQ IT (VLAN 12) | 15 PCs | 18 | 3 | 21 | /27 | 30 | 9 |
| HQ servers | 3 servers | 4 | 3 | 7 | /28 | 14 | 7 |
| HQ DMZ (demilitarized zone) | 1 web server | 2 | 3 | 5 | /29 | 6 | 1 |
| HQ management | 5 switches | 6 | 3 | 9 | /28 | 14 | 5 |
| Douala OPERATIONS | 18 PCs | 22 | 1 | 23 | /27 | 30 | 7 |
| Douala HR-ADMIN | 6 PCs | 8 | 1 | 9 | /28 | 14 | 5 |
| Douala IT | 6 PCs | 8 | 1 | 9 | /28 | 14 | 5 |
| Douala management | 2 switches | 3 | 1 | 4 | /29 | 6 | 2 |
| Bafoussam OPERATIONS | 14 PCs | 17 | 1 | 18 | /27 | 30 | 12 |
| Bafoussam HR-ADMIN | 3 PCs | 4 | 1 | 5 | /29 | 6 | 1 |
| Bafoussam IT | 3 PCs | 4 | 1 | 5 | /29 | 6 | 1 |
| Bafoussam management | 1 switch | 2 | 1 | 3 | /29 | 6 | 3 |
| Teleworker VPN pool | 10 users | 12 | 0 | 12 | /28 | 14 | 2 |

The three HQ servers are the banking application server (our reading of
"main server"), the database server, and a network services server running
the Domain Name System (DNS), DHCP and logging. The web server sits in a
separate DMZ. Switch counts come from port counts: a 2960 switch has 24
ports, so HQ needs 3 access switches, Douala 2 and Bafoussam 1. HQ also
has 2 core switches. Later we added an admin PC to the HQ management
subnet, which still leaves 4 spare addresses.

### Observations

- HQ users need a /25: even without growth, 60 PCs + 3 HSRP addresses = 63,
  one more than a /26 can hold.
- Douala users need a /26, not a /27: 30 PCs + 1 gateway = 31, one more
  than a /27 can hold.
- Without growth, the HQ servers subnet would fit a /29 with zero spare;
  growth pushes it to a /28.
- **The growth allowance was not decoration.** We sized the HQ servers
  subnet for 3 servers + 20% = 4. Later, while writing this report, we
  realised the bank also needs an **email server** — an obvious part of
  "central banking services" that we had missed. It became the fourth
  server, 172.16.0.135, and it fitted without changing a single subnet,
  mask or DHCP range.
- Branch management subnets only need a /29. Our first draft gave them a
  /28, which we corrected.

## 4. VLSM allocation

We placed every subnet inside 172.16.0.0/22 by following three rules, with
each site in its own contiguous block.

### The three rules

1. A subnet must start on a multiple of its block size. A /28 (16
   addresses) can only start at .0, .16, .32 and so on.
2. Allocate the biggest subnets first. This way every subnet lands on a
   valid boundary with no gaps.
3. Give each site one contiguous block. The rest of the network can then
   reach the whole site with one summary route.

To fill a row: first usable = network + 1, broadcast = next network − 1,
last usable = broadcast − 1. The gateway is always the first usable
address; with HSRP, the first three go to the virtual IP, core 1 and core 2.

### Site blocks

| Block | Site | Needs | Why this size |
|---|---|---|---|
| 172.16.0.0/24 | HQ | 184 | 128 + 16 + 16 + 16 + 8 |
| 172.16.1.0/25 | Douala | 72 | 64 + 8 |
| 172.16.1.128/25 | Bafoussam | 40 | Needs only a /26, but both branches get the same /25 for consistency and growth |
| 172.16.2.0/24 | Infrastructure | — | Router links, tunnels, loopbacks |
| 172.16.3.0/24 | Future branches | — | Reserved |

### HQ: 172.16.0.0/24

| Subnet | Network | Mask | Usable range | Broadcast | Gateway |
|---|---|---|---|---|---|
| OPERATIONS (VLAN 10) | 172.16.0.0/26 | 255.255.255.192 | .1 – .62 | .63 | .1 (HSRP) |
| HR-ADMIN (VLAN 11) | 172.16.0.64/27 | 255.255.255.224 | .65 – .94 | .95 | .65 (HSRP) |
| IT (VLAN 12) | 172.16.0.96/27 | 255.255.255.224 | .97 – .126 | .127 | .97 (HSRP) |
| Servers | 172.16.0.128/28 | 255.255.255.240 | .129 – .142 | .143 | .129 (HSRP) |
| Management | 172.16.0.144/28 | 255.255.255.240 | .145 – .158 | .159 | .145 (HSRP) |
| VPN pool | 172.16.0.160/28 | 255.255.255.240 | .161 – .174 | .175 | none |
| DMZ | 172.16.0.176/29 | 255.255.255.248 | .177 – .182 | .183 | .177 (HSRP) |
| Free | 172.16.0.184 – .255 | | | | |

The DMZ was at .160 in our first draft. When we added the VPN pool and
applied "largest first", the /28 pool took .160 and the smaller /29 DMZ
moved to .176.

### Douala: 172.16.1.0/25

| Subnet | Network | Mask | Usable range | Broadcast | Gateway |
|---|---|---|---|---|---|
| OPERATIONS | 172.16.1.0/27 | 255.255.255.224 | .1 – .30 | .31 | .1 |
| HR-ADMIN | 172.16.1.32/28 | 255.255.255.240 | .33 – .46 | .47 | .33 |
| IT | 172.16.1.48/28 | 255.255.255.240 | .49 – .62 | .63 | .49 |
| Management | 172.16.1.64/29 | 255.255.255.248 | .65 – .70 | .71 | .65 |
| Free | 172.16.1.72 – .127 | | | | |

### Bafoussam: 172.16.1.128/25

| Subnet | Network | Mask | Usable range | Broadcast | Gateway |
|---|---|---|---|---|---|
| OPERATIONS | 172.16.1.128/27 | 255.255.255.224 | .129 – .158 | .159 | .129 |
| Management | 172.16.1.160/29 | 255.255.255.248 | .161 – .166 | .167 | .161 |
| HR-ADMIN | 172.16.1.168/29 | 255.255.255.248 | .169 – .174 | .175 | .169 |
| IT | 172.16.1.176/29 | 255.255.255.248 | .177 – .182 | .183 | .177 |
| Free | 172.16.1.184 – .255 | | | | |

**Two sites cost nothing; one cost real complexity.** At HQ the three
departments are /26 + /27 + /27 = 64 + 32 + 32 = **128** — exactly the
single /25 they replaced, ending on the same boundary, so the servers
still start at .128. Douala is the same story: /27 + /28 + /28 = 32 + 16 +
16 = **64**, exactly its old /26. Nothing after them moved, and **every
access-list line naming those sites still covers all three departments
without being touched**.

Bafoussam could not do that. Three departments do not fit in its old /27:
OPERATIONS alone needs 18 of the 30 usable addresses, and the remainder
cannot be cut into two subnets that each still survive losing a network
and a broadcast address. So OPERATIONS kept the /27 and the two new
departments were taken from the **free space further down the /25**, at
.168 and .176, past the management subnet.

That free space existed only because we gave **both** branches a /25 in
the table above, even though Bafoussam's original needs fitted a /26 — a
decision taken at the time for symmetry. It is the reason this change was
possible without renumbering anything.

**The bill arrives in the access lists.** Because those two subnets sit
outside the /27 that the old wildcard matched, every rule permitting a
Bafoussam department to reach a server needs **two extra lines**, where HQ
and Douala needed none. Growing *inside* an allocated block is free;
growing *outside* it costs a rule everywhere that block is named — which
is the most practical argument for contiguous allocation in the whole
project.

**And the growth margin paid out again.** The servers subnet was sized for
3 servers + 20% = 4. When the mail server turned out to be needed it
became exactly that fourth server, 172.16.0.135, and fitted without
changing a subnet, a mask or a DHCP range.

Check of rule 1: 176 is a multiple of 8, so the DMZ /29 is valid; 160 is a
multiple of 16, so the VPN pool /28 is valid.

### Summary routes

| Summary | Covers |
|---|---|
| 172.16.0.0/24 | All of HQ |
| 172.16.1.0/25 | All of Douala |
| 172.16.1.128/25 | All of Bafoussam |
| 172.16.0.0/22 | The whole bank |

## 5. Infrastructure and public addressing

Links between two routers use /30s (exactly 2 usable addresses, one per
end), and loopbacks use /32s, all from 172.16.2.0/24; the loopbacks are
172.16.2.241–.246, one per routing device. Devices are named by site and
role: HQ, DLA (Douala) and BAF (Bafoussam); R is a router, CORE a core
switch, ACC an access switch, SW a switch, SRV a server. The internet
links use 203.0.113.0/24 and 198.51.100.0/24, two ranges reserved for
documentation, so we never borrow anyone's real addresses; five /30s carry
the ISP links and all start on multiples of 4, as rule 1 requires. Each
branch has two tunnels, one to each HQ edge router, so it can still reach
HQ if one router fails. **The complete per-device interface table is in
`docs/06-interface-addressing.md`;** the point-to-point allocation is:

| Link | Network | Addresses |
|---|---|---|
| HQ-R1 ↔ Core 1 | 172.16.2.0/30 | .1 HQ-R1, .2 Core 1 |
| HQ-R2 ↔ Core 2 | 172.16.2.4/30 | .5 HQ-R2, .6 Core 2 |
| Tunnel Douala ↔ HQ-R1 | 172.16.2.8/30 | .9 HQ-R1, .10 Douala |
| Tunnel Douala ↔ HQ-R2 | 172.16.2.12/30 | .13 HQ-R2, .14 Douala |
| Tunnel Bafoussam ↔ HQ-R1 | 172.16.2.16/30 | .17 HQ-R1, .18 Bafoussam |
| Tunnel Bafoussam ↔ HQ-R2 | 172.16.2.20/30 | .21 HQ-R2, .22 Bafoussam |
| ISP-A ↔ HQ-R1 / ISP-B ↔ HQ-R2 | 203.0.113.0/30, .4/30 | .2 HQ-R1, .6 HQ-R2 |
| ISP-A ↔ Douala / ISP-B ↔ Bafoussam | 203.0.113.8/30, .12/30 | .10 DLA-R1, .14 BAF-R1 |

## 6. Interface addressing and DHCP ranges

Devices that others need to find get static addresses (gateways, servers,
switches); PCs get theirs from DHCP. In each users subnet we kept the
first 5 usable addresses out of DHCP for gateways and future static
devices. At HQ the first three addresses of each subnet go to the HSRP
virtual IP, then CORE1, then CORE2 — so the PC gateway is 172.16.0.1, not
either switch. At the branches, router sub-interfaces are written G0/1.10,
meaning GigabitEthernet 0/1, sub-interface 10, one per VLAN. Every device
in a subnet must use the same mask: if the router used /29 and a switch
used /28 they would disagree about where the subnet ends and which address
is the broadcast. **The full table is in
`docs/06-interface-addressing.md`.** The capacity check is the part that
matters here:

| Site | Department | Pool | Addresses | PCs today | Fits? |
|---|---|---|---|---|---|
| HQ | OPERATIONS | .6 – .62 | 57 | 30 | Yes |
| HQ | HR-ADMIN | .68 – .94 | 27 | 15 | Yes |
| HQ | IT | .100 – .126 | 27 | 15 | Yes |
| Douala | OPERATIONS | .6 – .30 | 25 | 18 | Yes |
| Douala | HR-ADMIN | .34 – .46 | 13 | 6 | Yes |
| Douala | IT | .50 – .62 | 13 | 6 | Yes |
| Bafoussam | OPERATIONS | .134 – .158 | 25 | 14 | Yes |
| Bafoussam | HR-ADMIN | .170 – .174 | **5** | 3 | **Yes, by two** |
| Bafoussam | IT | .178 – .182 | **5** | 3 | **Yes, by two** |

**The five-address reserve could not stay a blanket rule.** In a /29 a
gateway plus a five-address reserve leaves the pool empty — six usable
addresses, all spoken for. So the reserve applies only to the OPERATIONS
subnets, which are large enough to afford it; the small department subnets
reserve the gateway and nothing else. The rule became "reserve what you
can afford", and writing it down as "always five" would have been wrong
the moment a /29 appeared.

**Nine pools where there were three, and each smaller than the one it
replaced.** The old Bafoussam pool held 25 addresses for every PC at the
site; the three department pools hold 25, 5 and 5, and a free address in
IT is no use to an HR machine. That is the real cost of separation: it
trades flexibility for isolation, and the smallest departments pay most.
A /29 with 3 PCs is not "half empty" — it is two machines from full.

**At HQ, the server picks the pool from the relay address, not from the
client.** A PC says nothing about its department. The core switch relaying
the DHCP broadcast inserts the address of the interface it arrived on —
.66 or .67 for VLAN 11, .98 or .99 for VLAN 12 — and the server matches
that against its pools. Get an SVI's address wrong and a PC is handed the
wrong department's addressing, which looks like a DHCP fault and is
actually an addressing one. Test D4 checks exactly this.

## 6b. CIDR, borrowed bits and the number of networks

Section 2 said CIDR lets a mask end at any bit. This section is what that
actually bought us, in numbers.

### The hierarchy, one borrow at a time

Each step down takes bits from the host part and gives them to the network
part. Every bit borrowed **doubles** the number of networks and **halves**
the size of each.

| Prefix | What it is | Bits borrowed from the step above | Networks it yields | Size of each |
|---|---|---|---|---|
| 172.16.0.0/12 | The whole RFC 1918 private range (172.16 – 172.31) | — | — | 1,048,576 |
| 172.16.0.0/16 | The old classful "Class B" view of 172.16 | 4 | 16 | 65,536 |
| **172.16.0.0/22** | **Our block** | **6** | **64** possible /22s inside the /16 | **1,024** |
| 172.16.x.0/24 | A site block (HQ, infrastructure, reserve) | 2 | 4 inside our /22 | 256 |
| 172.16.1.x/25 | A branch block (Douala, Bafoussam) | 1 | 2 inside that /24 | 128 |
| /26 … /29 | The department and service subnets | 1–4 more | 2–16 each | 64 … 8 |

The bank's whole addressing is six borrows deep and no more. That is the
practical meaning of "classless": nothing above forced the /22, and
nothing below forced where we stopped.

### How many subnets a /22 could hold

A /22 is 1,024 addresses. Divided evenly, it yields:

| If every subnet were | Number of subnets | Usable hosts each |
|---|---|---|
| /23 | 2 | 510 |
| /24 | 4 | 254 |
| /25 | 8 | 126 |
| /26 | 16 | 62 |
| /27 | 32 | 30 |
| /28 | 64 | 14 |
| /29 | 128 | 6 |
| /30 | 256 | 2 |

We did not pick one row. We used **seven different prefix lengths at once**
— /26, /27, /28, /29 and /30 for subnets, plus /32 loopbacks — which is
the entire point of VLSM.

### The 21 subnets we actually built

| Site | Subnets |
|---|---|
| HQ | OPERATIONS /26, HR-ADMIN /27, IT /27, servers /28, management /28, VPN pool /28, DMZ /29 — **7** |
| Douala | OPERATIONS /27, HR-ADMIN /28, IT /28, management /29 — **4** |
| Bafoussam | OPERATIONS /27, management /29, HR-ADMIN /29, IT /29 — **4** |
| Infrastructure | two core links /30, four tunnels /30 — **6** |
| | **21 subnets**, plus six /32 loopbacks |

### What VLSM saved: 336 against 1,344

Fixed-length subnetting (FLSM) gives every subnet the same mask, and that
mask has to be big enough for the **largest** one. Our largest is HQ
OPERATIONS, which needs a /26 — 64 addresses.

| Approach | Arithmetic | Addresses consumed |
|---|---|---|
| **FLSM**, every subnet a /26 | 21 × 64 | **1,344** |
| **VLSM**, each subnet sized to its need | 184 + 72 + 56 + 24 | **336** |

**FLSM does not merely waste space here — it does not fit at all.** 1,344
is larger than the 1,024 addresses the /22 contains, so a fixed-mask design
would have needed a bigger block for a bank with 110 computers. The two
router-to-router links show why: each needs exactly 2 usable addresses, and
FLSM would hand each of them 64.

### Utilisation, honestly

| | Addresses | Share of the /22 |
|---|---|---|
| Assigned to a real device today | ~162 | 16% |
| Allocated to subnets | 336 | 33% |
| Free and unallocated | 688 | 67% |

Two-thirds of the block is untouched, including a whole spare /24
(172.16.3.0/24) for a fourth branch. That is deliberate: the growth
allowance and the reserve exist precisely so the next change does not
require renumbering — which is exactly what happened when the mail server
and then three departments per site arrived.

### The cost of many small subnets

Subnetting is not free, and the bill is paid twice.

**Two addresses per subnet, always.** Every subnet loses its network and
broadcast address. Across 21 subnets that is **42 addresses** — 4% of the
block — spent on nothing but structure. The /30 links are the extreme
case: 4 addresses each, 2 usable, **50% efficiency**. We accept that
because the alternative is worse: a larger subnet on a link that will only
ever have two routers on it wastes far more.

**And more places to be wrong.** Each subnet is another mask to type, another
wildcard to derive, another DHCP pool to get right. Nine DHCP pools where
there were three; eleven source blocks in the server ACL where there were
five.

**What it buys.** Smaller broadcast domains, so a broadcast storm in one
department cannot touch another. Per-zone access control, because a
department is one clean wildcard and so can be permitted or denied as a
unit. And troubleshooting by address: 172.16.1.170 says *Bafoussam,
HR-ADMIN* on sight, with no lookup.

### Why not a /23?

A /23 is 512 addresses and our subnets only total 336, so on a pure count
it fits. It still fails, because of **rule 3** — each site contiguous.

HQ needs 184 addresses, which must come from a /24 to stay contiguous. The
two branches need a /25 each, which together are another /24. That is the
entire /23 used, with **nothing left for the infrastructure** — the six
/30 links, the tunnels and the loopbacks all live in 172.16.2.0/24, a
third /24. A /23 cannot hold three /24s.

So the /22 is not generosity. It is the smallest block that holds three
site blocks plus infrastructure on valid boundaries, and it leaves a
fourth /24 spare as a consequence rather than as a luxury.

## 7. Wildcard masks

Access lists don't use subnet masks; they use wildcard masks, which are
the subnet mask turned inside out. In a wildcard, 0 means "this bit must
match" and 1 means "don't care".

**wildcard = 255.255.255.255 − subnet mask**

| Prefix | Subnet mask | Wildcard | Used for |
|---|---|---|---|
| /22 | 255.255.252.0 | 0.0.3.255 | The whole bank |
| /25 | 255.255.255.128 | 0.0.0.127 | All three HQ departments together |
| /26 | 255.255.255.192 | 0.0.0.63 | HQ OPERATIONS; all three Douala departments together |
| /27 | 255.255.255.224 | 0.0.0.31 | HQ HR-ADMIN and IT; Douala and Bafoussam OPERATIONS |
| /28 | 255.255.255.240 | 0.0.0.15 | Douala HR-ADMIN and IT; HQ servers, management, VPN pool |
| /29 | 255.255.255.248 | 0.0.0.7 | Bafoussam HR-ADMIN and IT; DMZ; branch management |

Example: to allow only Douala's users to reach the banking app, the access
list names 172.16.1.0 with wildcard 0.0.0.63. That covers .0 to .63,
exactly the block we calculated in section 4 — and it still covers all
three Douala departments after the split, because together they occupy
exactly those 64 addresses.

### ⚠ The wildcard trap we caught at review

Bafoussam's HR-ADMIN (172.16.1.168/29) and IT (172.16.1.176/29) are
adjacent, so one line looked like it could cover both:

```
172.16.1.168 0.0.0.15      ← wrong
```

It appears to match .168–.183, exactly the two subnets. **It does not.** A
wildcard of `0.0.0.15` tells the router to ignore the low four bits, so it
masks the address down first: 172.16.1.168 AND 255.255.255.240 =
172.16.1.**160**. The rule actually matches **.160–.175** — which swallows
the **management subnet** at 172.16.1.160/29 and still misses half of IT.
One line, and it both grants more than intended and delivers less.

The rule is that the address in a wildcard statement must sit on a
boundary of the block size the wildcard implies. 168 is a multiple of 8
but not of 16, so it can anchor a `0.0.0.7` but never a `0.0.0.15`. We use
two exact lines:

```
172.16.1.168 0.0.0.7
172.16.1.176 0.0.0.7
```

This was in the first draft of the department plan and was caught by
checking the arithmetic before anything was configured. It is the clearest
example in the project of why a wildcard is not simply "the range I meant".

## 8. Verification and lessons learned

Before building anything we cross-checked every address against the plan:
no overlaps, every IP inside its own subnet, and no network or broadcast
address given to a device. It found five inconsistencies — our addressing
plan still held the first draft (DMZ at .160, branch management as /28)
while the interface table had the corrected values. Two of them, the
branch management masks, would have caused a real misconfiguration.

- Count everything that needs an address, not just the PCs. The gateway
  alone pushed Douala from a /27 to a /26, and HSRP pushed HQ from a /26
  to a /25.
- Growth and reserves matter as much as today's count: without them the HQ
  servers subnet would have had zero spare, and Bafoussam's pool fits by
  one.
- "Largest first" keeps every subnet on a valid boundary with no gaps, and
  one contiguous block per site gives one summary route per site.
- Subnetting doesn't end with the plan. The same numbers return as
  wildcard masks and DHCP ranges, so an early mistake spreads everywhere.
- Documents drift. Only a deliberate cross-check caught it, and it caught
  it before any of it reached a router.

---

# Part II — Design and implementation

## 9. Methodology

**Design first, then build.** Before touching Packet Tracer we wrote the
addressing plan, the topology and cabling, the services plan and the
security plan. Each build step was allowed to start only once the document
it depended on was finished, which stopped us inventing addresses at the
keyboard.

**Layer by layer, testing as we went:** devices and cabling → VLANs and
trunks → inter-VLAN routing → HSRP and Spanning Tree → ISP links and WAN
addressing → OSPF → GRE then IPsec → DHCP and server services → NAT and
access lists → SSH and hardening → email. The value of this order is that
when something broke, only one layer had changed. When we skipped ahead
once — testing a VPN before routing was stable — we lost more time finding
the cause than the ordering would have cost.

**Expected results written before the test.** For every test we wrote down
what we expected *before* running it. It is very easy to run a test, see
something, and decide afterwards that it is what you wanted. Twice, this
is what showed us a test was not testing what we thought (sections 15, 16).

**Documentation as we went.** We kept a build log written at the time
rather than afterwards; most of section 16 comes from it.

## 10. Constraints and how we handled them

The brief gave three sites and five requirements and little else, so we
decided the switch counts, VLAN layout, routing protocol, service
placement and what "secure" means — each recorded with the alternatives we
rejected. Where the brief was genuinely ambiguous, such as "main servers",
we wrote down our reading rather than pretending it was clear.

Packet Tracer is a simulator, and some things simply do not exist in it:

| Limitation | What we did |
|---|---|
| **No database service** | SRV-DB is a host at a known address with every service off. Its isolation is *proved by test* (A2, A3) rather than claimed |
| **No banking application** | SRV-APP serves a web page standing in for it — the closest honest approximation |
| **The securityk9 licence needs an interactive agreement** | Enabled by hand in the Packet Tracer interface on all four routers, then verified |
| **`crypto key generate rsa modulus 2048` rejected as one line** | Only the interactive form works; 2048 bits then worked on all twelve devices |
| **`keepalive` rejected on tunnel interfaces** | Tunnel failure detection falls to OSPF's dead timer — which is why it takes ~30–35 s (section 14.5) |
| **No `clear crypto` command of any kind** | A stale IPsec association cannot be reset from the command line; the only recovery we found was a reload (section 16) |
| **Spanning-tree state changes are not logged** | STP timing cannot be measured from logs, only HSRP and OSPF can |
| **Servers have one network card** | No server can be dual-homed to both cores. Our own F2b test exposed what that costs (section 14.5) |

Two techniques we designed were **not built**: port security, and parking
unused ports in an unused VLAN. They are specified in our security plan
and listed in section 17 as not done, rather than quietly dropped.

## 11. Design overview

![Final topology](../../screenshots/01-topology-final.png)

**Figure 1 — the finished network.** The amber markers are the most
important thing in this picture, and they are easy to mistake for faults.
They are ports Spanning Tree has deliberately **blocked**: each access
switch's second uplink, to HQ-CORE2, and one of the two links between the
cores. Every one is a cable that is plugged in, powered, and carrying
nothing. That is the point — each access switch has two paths into the
core, and if both forwarded there would be a loop. The amber ports are not
wasted cable; they are **the spare paths**, held ready, and they turn
green and start forwarding when the active path fails (test H5, measured
in F2b). A reader should see redundancy standing by, not something
switched off.

**At HQ we used a collapsed core.** In a large network there are three
layers — access, distribution and core. For 60 users that is overkill, so
distribution and core are collapsed into one pair of multilayer switches:
HQ-CORE1 and HQ-CORE2 both switch traffic inside each VLAN and route
between VLANs. **Between sites we used hub-and-spoke**, HQ as the hub.
Branch-to-branch traffic goes through HQ. A full mesh would add tunnels
and complexity for traffic that barely exists — the branches talk to the
central servers, not to each other.

We used Cisco 2911 routers (they support the securityk9 licence IPsec
needs, and have the three ports HQ requires), Cisco 3560-24PS multilayer
switches for the core (a plain 2960 cannot route between VLANs),
2960-24TT access switches, and Packet Tracer's generic servers. We
originally chose a 3650 core and changed to the 3560 because the 3650
needs a power supply added by hand before it will switch on — a simulator
quirk with no educational value.

### Why the web server is connected separately

Four servers hang off the core switches; SRV-WEB sits on its own small
switch between the two edge routers. That is deliberate, and it is
probably the single most important security decision in the design.

A **DMZ** is a network for servers that strangers must be able to reach.
The public website is the only thing in the bank the whole internet is
invited to talk to, which also makes it the most likely thing to be broken
into — it is the one service we cannot hide behind a rule saying "staff
only". So we assume it will be compromised one day. The question stops
being "how do we keep attackers out of the web server?" and becomes "when
someone owns the web server, what can they reach next?" If SRV-WEB sat in
VLAN 20 with the application and database, the answer would be:
everything, immediately, with no router in between.

The separation buys three things. The most exposed server is **not on the
internal network at all** — it lives in 172.16.0.176/29 on its own switch.
**Internet traffic never enters the core**: a visitor's packet goes ISP →
edge router → DMZ switch → SRV-WEB and back, never touching either core or
any VLAN where staff live. And **the way back in is a one-way door**: the
DMZ-IN access list lets the web server's replies out and lets the DMZ
reach the internet, but denies DMZ-to-internal otherwise. A compromised
web server can answer requests and talk outward; it cannot start a
conversation with the database. **Test A7** proves it: from SRV-WEB we
tried to reach the database and a core switch's management address, both
failed, and the deny counter incremented by exactly the number of
attempts.

HQ-DMZ-SW has **no IP address at all**, so it cannot be logged into over
the network — it is configured through its console port only. Section 17
notes the cost: that switch's logs stay local, which is unfortunate for
the one device in the most exposed zone.

The DMZ switch links to both edge routers, which share the DMZ gateway
172.16.0.177 using HSRP group 30, so if HQ-R1 or its internet link fails
HQ-R2 takes over in under three seconds (test H7) and the website stays
up. **And that is where the asymmetric address translation comes from.**
Both routers publish SRV-WEB, on 203.0.113.2 and 203.0.113.6, but the web
server has only one default gateway, held by whichever router is HSRP
active. A session arriving on HQ-R2 therefore leaves through HQ-R1, the
translation does not match, and it fails. So we publish only 203.0.113.2;
203.0.113.6 becomes the working address precisely when HQ-R1 fails. The
redundancy is real, but it is failover redundancy, not load sharing, and
we say so rather than claiming both addresses work at once.

**The weakness we accepted:** the DMZ switch is a single point of failure.
If it fails the website is offline even though both routers are fine. We
accepted this because the DMZ holds one server and a second switch would
add spanning-tree complexity to protect it. In a bank whose website took
transactions, that trade would go the other way.

## 12. The techniques

| # | Technique | What it does | Why / which requirement | Where | Evidence |
|---|---|---|---|---|---|
| 12.1 | VLANs and 802.1Q trunks | Splits one switch into separate logical switches; trunks carry many VLANs on one link | Separates users, servers and management | Every switch; VLANs 10, 20, 30, 99, 999 | W1 |
| 12.2 | Inter-VLAN routing | Moves traffic between VLANs | Users in VLAN 10 must reach servers in VLAN 20 | SVIs on the cores; router-on-a-stick at branches | R1, §13 |
| 12.3 | DHCP and relay | Hands PCs address, mask, gateway, DNS | *Automatic IP addressing* | SRV-NET for HQ via relay; router pools at branches | D1–D3 |
| 12.4 | DNS (split-horizon) | Turns names into addresses | Staff type names, not addresses | SRV-NET, zone `bank.internal` | S2 |
| 12.5 | Spanning Tree (PVST+) | Blocks ports to break loops, unblocks on failure | Dual uplinks create physical loops | Every switch; HQ-CORE1 root | H5, F2b |
| 12.6 | HSRP | Two routers share one virtual gateway address | *Redundancy at HQ* | Cores for VLAN 10/20/99; edge routers for DMZ | F2b, H6, H7 |
| 12.7 | OSPF | Routers learn each other's networks and reroute automatically | Redundancy needs automatic rerouting | All six routing devices, single area 0 | R1, V4 |
| 12.8 | GRE tunnels | Wraps a packet in another so private addresses cross the internet | The internet cannot carry 172.16 addresses or OSPF | Four tunnels, each branch to each HQ router | R1 |
| 12.9 | IPsec | Encrypts and authenticates the tunnel packets | *Secure communication between sites* | All four tunnels, on each router's outside interface | V3b, Figs 2–3 |
| 12.10 | NAT / PAT and port forwarding | Private addresses share one public one; publishes the website | Internet access out; website reachable in | All four edge routers | N1–N3 |
| 12.11 | Access control lists | Permit and deny rules, first match wins | Limits who reaches which server and service | Cores (servers), edge routers (DMZ, management) | A1–A7 |
| 12.12 | SSH | Encrypted remote login, restricted by source address | *Secure remote connectivity* | All twelve managed devices | A5, A6 |
| 12.13 | NTP and Syslog | Synchronised clocks and central logging | Timestamps that can be compared across devices | All twelve devices → SRV-NET | S4 |

### 12.1 VLANs and trunks

A VLAN splits one physical switch into several logical ones; devices in
different VLANs cannot talk without a router even on the same switch. We
use **VLAN 10 OPERATIONS, 11 HR-ADMIN and 12 IT** — the three departments
— plus 20 servers, 30 DMZ, 99 management and 999 unused, with the same
numbers at every site — VLAN numbers are only locally
significant, so reusing them makes every switch configuration read the
same way. Access ports carry one VLAN untagged; trunk ports tag each frame
with its VLAN number, except for one **native VLAN** that travels
untagged.

```
interface FastEthernet0/1
 switchport mode access
 switchport access vlan 10
!
interface GigabitEthernet0/1
 switchport trunk native vlan 999
 switchport trunk allowed vlan 10,99,999
 switchport mode trunk
```

**VLAN 999 deserves an explanation**, because it looks like a pointless
empty VLAN. By default the native VLAN is VLAN 1, which is also where
unused ports sit. An attacker on a VLAN-1 access port can send a frame
that already carries a tag; the switch strips its own absent tag and
forwards the frame onto the trunk, where the far end believes the
attacker's tag. That is **VLAN hopping by double tagging**. The defence is
a native VLAN with no ports in it at all, so there is no access port for
the attack to start from. We created VLAN 999, named it NATIVE-UNUSED, and
never assigned a port to it.

**VLAN 99 is not a department.** It is the network's own management VLAN,
holding switch management addresses and the administrator workstation, and
no ordinary staff PC is ever placed in it. The departments are 10, 11 and
12; VLAN 20 and VLAN 30 hold servers, not people. A reader counting VLANs
should not conclude the bank has five departments.

**Departments share switches.** A switch per department would need nine
access switches instead of six and leave most ports idle. The VLAN is a
property of the **port**: each access switch carries ports in several
VLANs and its uplink trunk carries all of them tagged, so two PCs side by
side can be in different departments and unable to reach each other
without passing a router.

### 12.1b How 802.1Q actually tags a frame

This is the mechanism underneath everything above, and it is worth seeing
in the bytes rather than taking on trust.

**The tag is four bytes inserted into the Ethernet header**, after the
source address and before the type field:

| Field | Size | What it holds |
|---|---|---|
| **TPID** | 2 bytes | Always `0x8100`. It is the marker that says "a tag follows" |
| **TCI** | 2 bytes | 3 bits priority, 1 bit drop-eligible, and **12 bits of VLAN ID** |

Twelve bits is why VLAN numbers run 1–4094: 4,096 values, with 0 and 4095
reserved. Our VLAN 11 appears as `0x000b` and VLAN 10 as `0x000a`.

⚠ **Packet Tracer labels this field `TCI`, in hex — not "VLAN ID".** The
first time you look for a decimal "11" you will not find it.

**Access ports versus trunk ports.** An access port belongs to exactly one
VLAN and sends frames **untagged** — the PC plugged into it neither adds
nor understands tags, and does not know VLANs exist. A trunk carries many
VLANs and tags every frame so the far end can tell them apart. One VLAN
per trunk, the **native VLAN**, is the exception and travels untagged;
ours is the empty VLAN 999.

**Two commands, easily confused.** On the 3560 multilayer switches a port
must be told which tagging standard to use before it can be made a trunk:

```
switchport trunk encapsulation dot1q     ! 3560 only
switchport mode trunk
```

The 2960s support only 802.1Q and reject that line — they go straight to
`switchport mode trunk`. On a **router** the keyword appears again but
means something different: it is applied per sub-interface and names the
tag that sub-interface answers to.

```
interface GigabitEthernet0/1.11
 encapsulation dot1Q 11
```

Same word, three contexts: a capability on the 3560, nothing at all on the
2960, and a tag selector on the router.

![The same frame untagged and tagged](../../screenshots/15-16-untagged-vs-tagged.png)

**Figure 2 — the same frame, one hop apart.** Left: DLA-SW1, inbound from
DLA-PC02's access port. The header is plain **Ethernet II** — no tag,
because an access port does not add one. Right: DLA-R1, inbound from the
trunk one hop later. The header is now **Ethernet 802.1q** with
**TPID `0x8100`** and **TCI `0x000b`** — VLAN 11.

It is the same frame in both, which the IP header proves: **ID `0x0007`**
and ICMP **sequence 2** in each. The switch added four bytes and changed
nothing else — same addresses, same TTL 255, same payload. Note also the
destination MAC in the left capture: it is **DLA-R1**, not DLA-PC01. The
PC is sending to its gateway, because it can see from its own mask that
172.16.1.6 is not on its subnet.

### 12.2 Inter-VLAN routing

At HQ the 3560s are multilayer switches, so each VLAN gets a Switched
Virtual Interface with an address and `ip routing` is enabled. At the
branches the switches are layer 2 only, so routing happens on the router:
one trunk link carries every VLAN and the router has a sub-interface per
VLAN, each with `encapsulation dot1Q <id>` telling it which tag to answer
to. The branch router also has a `.999` sub-interface with **no address**,
whose only job is to claim the native VLAN so router and switch agree
about untagged frames. Router-on-a-stick is cheaper but all inter-VLAN
traffic crosses one link twice and the router becomes a single point of
failure — the wrong trade at HQ with 60 users and a redundancy
requirement, the right one at a 30-user branch that has one router anyway.

**The two look different on the topology.** At HQ there is no cable you
can point at and call "the inter-VLAN link" — the routing happens inside
the core switches, between virtual interfaces, and the only visible cables
are the access uplinks. At a branch the routing is a single, very visible
cable from the switch to the router, carrying every VLAN at once. Same
job, one invisible and one unmissable.

![Both tags on one cable](../../screenshots/17-17b-both-tags-one-cable.png)

**Figure 3 — one cable, two VLANs, opposite directions.** Both captures
are on the **same link**, DLA-R1 `G0/1` ↔ DLA-SW1 `Gi0/1`, in the same
exchange. Left: the routed request heading for DLA-PC01, tagged **TCI
`0x000a`** — VLAN 10. Right: the echo reply coming back for DLA-PC02,
tagged **TCI `0x000b`** — VLAN 11.

The tag is not a property of the cable or of the direction. It is decided
by **which VLAN the frame is being delivered into**. That is
router-on-a-stick in one picture.

**What changed between Figure 2 and Figure 3 is what a router does.** Put
the trunk capture in Figure 2 beside the left-hand capture here. The IP
addresses are identical in both — `172.16.1.34 → 172.16.1.6`. Everything
around them changed:

| | Figure 2, up the trunk | Figure 3, back down |
|---|---|---|
| VLAN tag | `0x000b` (11) | **`0x000a`** (10) |
| TTL | 255 | **254** |
| Source MAC | DLA-PC02 | **DLA-R1** |
| Destination MAC | DLA-R1 | **DLA-PC01** |
| Source / destination IP | .34 → .6 | **unchanged** |

The decremented TTL is the clearest single sign a packet was *routed* and
not merely switched. Layer 2 is rewritten at every hop; layer 3 is carried
end to end — and routing never rewrites the addresses, which is precisely
what makes address translation a separate and visible thing.

*(These two captures come from different runs of the same ping — sequence
2 in Figure 2, sequence 21 in Figure 3 — so they are not one packet
followed through. What Figure 3 shows does not depend on that; it is about
what a router does to any packet it routes.)*

![Two tracerts](../../screenshots/18-19-tracert-pair.png)

**Figure 4 — the first hop names the interface that did the work.** Left:
DLA-PC02 traces to DLA-PC01. Both PCs are on **the same switch**, a metre
apart, and the trace still shows a router hop — **172.16.1.33**, the
HR-ADMIN sub-interface. Right: the same journey at HQ, where routing is
done by an SVI rather than a sub-interface.

**The HQ result is the interesting one: hop 1 is 172.16.0.66, not
172.16.0.65.** HQ-PC02's configured gateway *is* `.65` — the HSRP virtual
address. But a router replies from the **real address of the interface it
used**; the virtual address is what clients *address*, not what answers.
Seeing `.65` here would have meant something unexpected was happening. It
is a small thing that makes the difference between knowing HSRP works and
knowing *how* it works.

### 12.3 DHCP and DHCP relay

DHCP gives a PC its address, mask, gateway and DNS server automatically in
four messages — Discover, Offer, Request, Acknowledge. A Discover is a
**broadcast**, and routers do not forward broadcasts, so at HQ (server in
VLAN 20, PCs in VLAN 10) it would never arrive; `ip helper-address
172.16.0.134` on the Vlan10 interface makes the core forward it as a
unicast, adding the receiving interface's address so the server knows
which pool to use. The branches instead run a pool on the router itself,
**deliberately**: a local pool keeps working when the tunnels are down, so
a WAN failure does not also stop people getting addresses. Note the DNS
server is still the central one, so name resolution *does* depend on the
tunnel even though addressing does not. The gateway handed to HQ PCs is
**172.16.0.1**, the HSRP virtual address rather than either core's real
one — which is the entire point of the virtual address, and what test D1
checks.

### 12.4 DNS

SRV-NET serves the zone `bank.internal` with five records: `app` →
172.16.0.132, `db` → .133, `ns` → .134, `mail` → .135 and `www` →
172.16.0.180. **The `www` record is the interesting one**: it points at
the web server's **private** DMZ address, not its public one, so staff
inside the bank reach the website directly across the internal network. If
DNS returned the public address, internal traffic would leave through the
edge router and come back in through address translation to reach a server
a few metres away — a wasteful pattern called NAT hairpinning. People
outside ask public DNS and get the public address. The two audiences get
different answers because they ask different servers: **split-horizon
DNS**. Test S2 confirms `nslookup www.bank.internal` returns 172.16.0.180
from both an HQ and a branch PC.

### 12.5 Spanning Tree

Switches exchange BPDUs and elect a root bridge — the lowest priority
value — then each switch picks its best path to the root and blocks the
rest, leaving exactly one active path between any two points. We set
HQ-CORE1's priority to 4096 and HQ-CORE2's to 8192 so the root is chosen
by us rather than by accident, and so the root is the **same switch** as
the HSRP active gateway; otherwise traffic would cross the inter-core link
unnecessarily on its way out. Read live on HQ-ACC1, `Gi0/1` is Root and
forwarding while `Gi0/2`, the second uplink, is Alternate and blocking —
the amber markers in Figure 1. Priorities appear as 4106 rather than 4096
because the VLAN number is added to the priority (the extended system ID),
letting each VLAN have its own tree. **A problem we hit:** we first used
Rapid PVST+ and the inter-core links would not converge. Switching every
switch to classic PVST+ fixed it, at the cost of slower recovery — classic
STP waits 15 s listening and 15 s learning before a blocked port forwards.

### 12.6 HSRP

Two routers share one virtual IP address; one is active and answers for
it, the other waits and takes over the same address if the active one
fails. A PC has exactly one default gateway address, so without HSRP
losing the gateway cuts off every PC in that VLAN until someone
reconfigures them.

```
interface Vlan10
 standby version 2
 standby 10 ip 172.16.0.1
 standby 10 priority 105
 standby 10 preempt
 standby 10 track GigabitEthernet0/1
```

**Two details we got wrong first and then understood.** *Preempt belongs
on both routers, not just the preferred one.* We first put it only on
HQ-CORE1, reasoning that preempt on both would mean two devices arguing.
That is backwards: preempt only acts on a *strictly higher* priority, so
the standby never steals the role in normal operation — but when tracking
lowers the active router's priority below the standby's, the standby can
only take over **if it has preempt**. Without it the failover simply would
not happen. *Tracking is what makes HSRP useful here:* `track
GigabitEthernet0/1` watches the uplink, because a core that is alive but
has no path onward would black-hole every PC pointed at it. We used
priorities 105 and 100 rather than 110 and 100 because Packet Tracer's
bare `track` decrements by 10, and 110 − 10 = 100 would tie; IOS breaks
ties by the higher IP address, which the wrong switch holds. With 105 the
decrement to 95 is decisive.

### 12.7 OSPF

Routers tell each other which networks they can reach and each builds a
map. Static routes would work but would need editing on several devices
whenever anything changed and, more importantly, would not react when a
link failed — which is exactly what the redundancy requirement needs. We
run a single area 0 on all six routing devices. The `network` statement
takes a **wildcard** mask, the same inside-out mask from Part I section 7.
`passive-interface` stops OSPF sending hellos on interfaces with no router
on the other end, such as user VLANs and the ISP links; sending routing
messages to users would be noise at best and an information leak at worst.
One area is right at this size — with three sites and about twenty routing
devices the recalculation cost is trivial — and section 17 says when we
would split it.

### 12.8 GRE tunnels

GRE wraps a packet inside another, creating a virtual point-to-point link
between two routers across a network in between. Our sites are joined by
the internet, which cannot carry our private 172.16 addresses and cannot
carry OSPF; a tunnel makes the two routers behave as though they had a
direct cable. The tunnel interface takes a private address from our plan
while its source and destination are the **public** addresses, so a packet
entering the tunnel gets a new outer header addressed public-to-public.
`mtu 1476` leaves room for the extra headers. There are four tunnels, each
branch to each HQ edge router.

![GRE packet before IPsec](../../screenshots/04-gre-without-ipsec-pdu-details-dla-r1.png)

**Figure 5 — GRE alone hides nothing.** This capture was taken **before we
added IPsec**, and it is in the report precisely to show what GRE does
*not* do. Every layer is readable: the outer IP header (203.0.113.6 →
203.0.113.10, protocol 47 = GRE), the GRE header, the inner IP header
(172.16.2.13 → 224.0.0.5, protocol 89 = OSPF) and the OSPF Hello itself.
Anyone watching the provider's network could read our internal addressing
and our routing. GRE solves *carriage*, not *secrecy*.

### 12.9 IPsec

IPsec encrypts and authenticates IP packets, negotiating in two phases:
phase 1 builds a secure management channel between the two routers, phase
2 builds the keys that actually protect the data. Four pieces must match
at both ends — the ISAKMP policy, the transform set, the crypto access
list and the crypto map that ties them together:

```
crypto isakmp policy 10            ! phase 1: AES-256, SHA, pre-shared key, DH group 5
 encryption aes 256
 hash sha
 authentication pre-share
 group 5
!
crypto ipsec transform-set BANK-TS esp-aes 256 esp-sha-hmac   ! phase 2
!
ip access-list extended VPN-TO-HQ-R1          ! which traffic to protect
 permit gre host 203.0.113.10 host 203.0.113.2
!
crypto map BANK-MAP 10 ipsec-isakmp
 set peer 203.0.113.2
 set transform-set BANK-TS
 match address VPN-TO-HQ-R1
```

**The access list is the subtle part.** It matches **GRE between the two
public addresses**, not the inner user subnets. Because GRE has already
wrapped everything, protecting the GRE packet protects all of it — one
rule covers every VLAN at the branch, now and in future. The two ends'
lists must be exact mirrors, with source and destination swapped. A
consequence worth stating: because the outer packet is sourced from the
router's own public address and leaves through an interface that address
translation does not treat as "outside", NAT never touches it. A
plain-IPsec design would have needed an explicit exemption; ours does not.

![IPsec decryption at DLA-R1](../../screenshots/09-ipsec-esp-decrypts-dla-r1.png)

**Figure 6 — the same tunnel, after IPsec.** This is deliberately the pair
to Figure 5: same two routers, same direction (HQ-R2 203.0.113.6 → DLA-R1
203.0.113.10), same kind of packet — an OSPF hello for 224.0.0.5 — and the
same tunnel. The only thing that changed is that IPsec is now applied. The
decision log shows it: step 3 `ESP receives a ESP PDU which requires to be
authenticated and decrypted`, step 4 `ESP finds a matching SPI for the
encrypted packet and decrypts it`, then step 7 removes the GRE header and
steps 11–12 find the OSPF hello inside. Steps 3 and 4 do not exist in
Figure 5; there the packet arrived and was simply unwrapped, while here
the router must **decrypt before it can see anything at all**, which is
only possible because the far end encrypted it. The order is worth
following — decrypt, then un-GRE, then OSPF — because that is the stack
being peeled in reverse. There is a quieter clue too: in the pre-IPsec
capture the Layer 3 box reads the addresses **and then `OSPF HELLO`**, the
simulator seeing straight through to the hello as the frame arrived; here
the same box stops at the IP header, because above it is ESP. This capture
is the receiving half; the sending half is its mirror, whose log reads
`The traffic is interesting traffic and needs to be encrypted`, then `ESP
encrypts the received packet`.

### 12.10 NAT and port forwarding

NAT rewrites addresses as packets cross between the private network and
the internet; PAT is the form where many private addresses share one
public address, told apart by port number. Our 172.16 addresses cannot be
routed on the internet, but staff still need access and the bank's website
must be reachable from outside. All four edge routers run PAT outbound
(`ip nat inside source list NAT-INSIDE interface GigabitEthernet0/0
overload`, where the standard list matches 172.16.0.0 0.0.3.255 — the /22
wildcard from Part I section 7, the whole bank). Inbound, the website is
published by **port forwarding** rather than a one-to-one translation, so
only ports 80 and 443 are exposed: if SRV-WEB ever ran another service it
would still be unreachable from outside, because no translation exists for
it. Smallest possible opening. HQ-R1's translation table shows both kinds
at once — a staff PC mapped by PAT, and a live visit to the website mapped
by the static rule.

### 12.11 Access control lists

An ACL is an ordered list of permit and deny rules; the router reads it
top to bottom, acts on the first match, and applies an invisible "deny
everything else" at the end. VLANs separate traffic, but inter-VLAN
routing joins it back together, so without filtering any user PC could
reach the database. We use three lists: **SERVERS-PROTECT** outbound on
VLAN 20 on **both** cores, deciding who may reach which server and on
which port; **DMZ-IN** inbound on the DMZ interface of both edge routers,
stopping a compromised web server reaching the bank; and **MGMT-ONLY** on
the VTY lines of all twelve devices, deciding who may open a management
session.

```
permit tcp 172.16.1.0 0.0.0.63 host 172.16.0.132 eq 80    ! Douala -> app, web only
permit udp 172.16.0.0 0.0.3.255 host 172.16.0.134 eq 53   ! whole bank -> DNS
permit icmp 172.16.0.144 0.0.0.15 172.16.0.128 0.0.0.15   ! admins may ping servers
permit tcp 172.16.1.0 0.0.0.63 host 172.16.0.135 eq 25    ! Douala -> mail, SMTP
deny ip any any
```

Every wildcard here is one we calculated in Part I — this is where the
subnetting comes back: get the /26 wrong and this rule lets in the wrong
people. **Order is the whole design in DMZ-IN.** Its last rule permits the
DMZ to reach *any*, which includes the internal network, and that is only
safe because the rule above it already denies DMZ-to-internal. Swap those
two lines and the list permits a compromised web server to reach the
entire bank, while still looking plausible. We use hit counters as
evidence rather than "it seems to work": each rule is shown carrying its
own traffic.

### 12.12 SSH and management access

SSH is an encrypted remote login; Telnet, the older alternative, sends
everything including passwords in clear text. All twelve devices we
administer use `transport input ssh` (which is what actually disables
Telnet), `login local` with a named account, `ip ssh version 2`, a
2048-bit RSA key, `access-class MGMT-ONLY in` and `exec-timeout 5 0`. The
access class is defence in depth: even a stolen password is useless from
the wrong subnet, because the connection is refused **before** any
password is requested.

### 12.13 NTP and Syslog

NTP keeps clocks synchronised and Syslog sends log messages to a central
collector; all twelve devices point at SRV-NET for both, with `service
timestamps log datetime msec` so every line carries a comparable time.
This is not housekeeping: without it, reconstructing an incident means
lining up logs from several devices that each have their own idea of the
time, and a sequence cannot be established. It is also what made the
failover measurements in section 14.5 possible, since those compare
timestamps across devices. Logs need to survive a reboot and to live
somewhere an attacker who gets into a switch cannot erase them.

## 13. How two PCs communicate

**(a) Two HQ PCs in the same VLAN.** HQ-PC01 applies its mask to both
addresses, finds the destination inside 172.16.0.0/25, and sends the frame
directly — **no router is involved at all**. ARP finds the MAC address,
the switch floods the request within VLAN 10 only, then learns both
addresses. Spanning Tree is silently involved: the second uplink is
blocking, so the broadcast did not loop back through HQ-CORE2. Note what
is *not* used: no routing, no gateway, no ACL. This is why test A3
(SRV-APP reaching SRV-DB) passes trivially — they share VLAN 20, so their
traffic never meets the ACL meant to protect the database. That is a real
weakness, and section 17 says how we would fix it.

**(b) An HQ PC opens the banking application.** DHCP has given the PC its
address, its DNS server and its gateway 172.16.0.1; DNS resolves
`app.bank.internal` to 172.16.0.132; that address is outside the PC's /25,
so the frame goes to the gateway's MAC — answered by whichever core is
HSRP active, which the PC neither knows nor cares about. HQ-CORE1 routes
from Vlan10 to Vlan20, SERVERS-PROTECT permits TCP 80 on the way out, and
the reply comes back the same way. **If the same PC pings instead of
browsing it fails**, because no rule permits ICMP from a user subnet — the
page loads, the ping does not, and that is the design working.

### (c) A Douala PC opens the banking application from a cold start

This is the full journey. DLA-PC01 has just been switched on.

1. **DHCP, locally.** DLA-PC01 broadcasts a Discover. DLA-R1 answers from
   its own pool — no tunnel involved — with 172.16.1.7, mask
   255.255.255.192, gateway 172.16.1.1, DNS 172.16.0.134.
2. **DNS, remotely.** The PC asks 172.16.0.134 for `app.bank.internal`.
   That server is at HQ, so this query already takes the whole journey
   below. It returns 172.16.0.132.
3. **Gateway.** 172.16.0.132 is not in 172.16.1.0/26, so the PC sends the
   frame to DLA-R1 at 172.16.1.1 — reaching it as a tagged VLAN 10 frame
   arriving on sub-interface G0/1.10 (router-on-a-stick).
4. **Routing.** DLA-R1 looks up 172.16.0.132 and finds a route learned by
   **OSPF**, pointing out Tunnel1 (or Tunnel2 — both are valid, equal-cost
   paths to HQ).
5. **GRE.** The packet enters the tunnel and is wrapped in a new IP header
   addressed 203.0.113.10 → 203.0.113.2, public to public.
6. **IPsec.** The crypto ACL matches GRE between those two addresses, so
   the whole GRE packet is encrypted with ESP. On the provider's network
   only the two public addresses are visible — everything else is
   ciphertext. Figure 5 shows what this step prevents.
7. **Across the ISP.** ISP-A forwards it as an ordinary packet. It cannot
   read the contents and does not need to.
8. **Decryption at HQ.** HQ-R1 finds the matching security association,
   decrypts, strips the GRE header, and the original packet reappears
   addressed 172.16.1.7 → 172.16.0.132.
9. **Into the core.** HQ-R1 routes to HQ-CORE1, which routes into VLAN 20.
10. **The ACL,** again on the way out of Vlan20: TCP port 80 from
    172.16.1.0/26 — the rule permits Douala explicitly.
11. **The reply** retraces every step: ACL, routing, GRE, encryption,
    ISP, decryption, routing, and finally the VLAN 10 sub-interface back
    to the PC.

![DLA-PC01 browsing the banking application](../../screenshots/08-douala-browser-app.png)

**Figure 7 — every step above, in one window.** DLA-PC01 asked for
`http://app.bank.internal` by name and the page came back. For that to
happen all eleven steps had to work. A page that loads is not much to look
at, but nothing less than the whole chain produces it.

**(d) An email from Douala to HQ.** DLA-PC01's mail client is configured
with the *name* `mail.bank.internal`, so it asks DNS, gets 172.16.0.135,
and opens an **SMTP** session (TCP 25) to SRV-MAIL — travelling exactly as
in (c), through gateway, OSPF, GRE, IPsec, ISP, decryption and the ACL.
The message then sits in hq.user's mailbox **on the server**, and later
HQ-PC01 opens a **POP3** session (TCP 110) to the same server and collects
it, a separate journey inside HQ only. **The point: DLA-PC01 never talks
to HQ-PC01.** Both talk to SRV-MAIL. That is why one pair of rules, to one
host, covers the whole bank's email — and why the counters in test S5 show
Douala's rule incrementing on one core and HQ's on the other.

![An email sent from Douala and collected at HQ](../../screenshots/14-email-douala-to-hq.png)

**Figure 8 — both halves of the journey.** Left: DLA-PC01 resolves
`mail.bank.internal` to 172.16.0.135 and reports *"Send Success."* Right:
HQ-PC01 runs the same lookup, reports *"Receive Mail Success."*, and the
message appears from `dla.user@bank.internal`. The left window is an SMTP
conversation and the right a POP3 one, with the same server, made later
and from a different site; the two PCs never exchange a packet. The
received timestamp is also quiet evidence that the NTP work took — a real
synchronised time, not the default the devices boot with.

## 14. Meeting the requirements

| Requirement | How it is met | Evidence |
|---|---|---|
| Secure communication between sites | Four GRE-over-IPsec tunnels, AES-256 / SHA / DH group 5, each branch to both HQ routers | **V3b** — `ESP ... decrypts it` for real traffic; Figures 5 and 6 |
| Access to the central banking services | All servers in one HQ subnet, reached through the tunnels, filtered per service | **S1** — application loads from all three sites; **S5** — email both ways |
| Automatic IP addressing | Server pool at HQ via relay; local router pools at branches | **D1–D3** — right range and mask; HQ PCs get the **HSRP virtual IP** |
| Secure remote connectivity | SSH v2 only, 2048-bit keys, named accounts, Telnet disabled, sessions limited to the management subnet | **A5** — admin in; user refused with no password prompt |
| Redundancy at HQ | Two edge routers on two ISPs, two cores with HSRP and tracking, dual-homed access switches, two tunnels per branch | **F2b** — ~7 s; **H6/H7** — tracking; **V4** — ~30–35 s |

The services behind the second row are SRV-APP (the banking application,
172.16.0.132), SRV-DB (the database, .133 — Packet Tracer has no database
service, so this is a host with **every service off** whose isolation is
proved by tests A2 and A3), SRV-NET (.134, DHCP/DNS/NTP/Syslog), SRV-MAIL
(.135) and SRV-WEB (.180, in the DMZ). "Main servers" in the brief we read
as the application server plus the network services server — the two that
the business and the network respectively cannot run without.

### Secure communication between sites

The honest comparison is Figure 5 against Figure 6 — the same tunnel,
before and after. Before: outer IP, GRE header, inner IP and the OSPF
hello, all readable. After: the router cannot reach the hello until ESP
has decrypted the packet for it.

**Measured tunnel failover (test V4).** Shutting HQ-R1's internet link,
twice: the branch detected the loss at **+30.6 s** and **+34.6 s**, and
the adjacency returned **+10.0 s** after the link was restored. A GRE
tunnel does **not** notice its far end has gone, because the router still
has a route to the tunnel destination through its default route. The
failure is only detected when OSPF's dead timer expires — 40 seconds, less
whatever had elapsed since the last hello, which is why we measured 30–35.
We tried tunnel keepalives to make it faster; Packet Tracer rejects them.
So this number is a property of the design, and we can explain it rather
than apologise for it.

**An unplanned test.** Mid-project we had to power off ISP-A to install a
module. That cut Douala off completely and took one of Bafoussam's tunnels
down. On power-up all four adjacencies returned and **both branches' IPsec
associations renegotiated themselves** with no intervention. A provider
outage we did not plan tested the design better than one we would have
designed.

### Demonstrating encryption

"The network is encrypted" is the kind of claim that sounds complete and
proves nothing. It is worth separating what is actually protected, because
the bank has **two different kinds of protection doing two different
jobs**.

**Layer one: protecting access to the devices.** Passwords, SSH instead of
Telnet, named accounts and the `access-class` restricting management to
one subnet. This stops someone *operating* the equipment. Figure 12 shows
the contrast — an administrator logs in, an ordinary user is refused
before any password is requested — and test A6 shows Telnet dropped while
SSH succeeds.

![An SSH packet in flight](../../screenshots/22-ssh-packet-encrypted.png)

**Figure 9 — the management session itself is unreadable.** HQ-ADMIN
(172.16.0.151) to HQ-ACC1 (172.16.0.148), TCP destination port **22**.
Everything needed to deliver the packet is visible — Ethernet header, IP
addresses, port numbers — and the SSH section contains only **ENCRYPTED
DATA**. The username and password that went into this session are in there
and cannot be read. Had this been Telnet, they would be plain text in this
same window.

**Layer two: protecting the data itself.** SSH protects *administration*.
It does nothing for a teller's transaction, an email, or a file crossing
between sites — that is what IPsec is for, and it applies to **all** user
traffic between the sites, not just to anything marked sensitive.

The clearest way to show it is to follow one entirely ordinary packet: a
ping from a Douala PC to an HQ PC. Nothing special, no security feature
involved, just two computers in a bank.

| Where | What an observer sees | Figure |
|---|---|---|
| On the Douala LAN | Everything: source, destination, ICMP type, payload | 2 |
| Entering DLA-R1 | Still everything — it arrives tagged from the trunk | 10 (left) |
| Leaving DLA-R1 | **Only `203.0.113.10 → 203.0.113.2`.** GRE has wrapped it, ESP has encrypted it | 10 (left) |
| At the provider | The outer header and nothing else — "an IPSEC (ESP/AH) message" | 10 (right) |
| At the HQ router | Decrypted, un-wrapped, original packet reappears | 6 |
| On the HQ LAN | Everything again, readable | — |

![Encrypted at the router, opaque at the provider](../../screenshots/20-21-encrypted-then-opaque.png)

**Figure 10 — the same packet, before and after it leaves the bank.**
Left, at **DLA-R1**: the *In* column is the original packet, `172.16.1.6 →
172.16.0.9`, ICMP type 8, readable, and it arrived carrying a **Dot1q**
header because it came up the router-on-a-stick trunk from VLAN 10. The
*Out* column is `203.0.113.10 → 203.0.113.2` and nothing else, on plain
**Ethernet II** — G0/0 faces the provider and is not a trunk. In between,
the decision log does the work: steps 4–5 wrap it in GRE, step 7 decides
"interesting traffic … needs to be encrypted", and step 9 is
**"ESP encrypts the received packet"**.

Right, at **ISP-A**: the provider's view of that same traffic. A CEF
lookup, a decremented TTL, and "An IPSEC (ESP/AH) message is sending out".
**No ICMP. No 172.16 addresses.** The provider can route it and can see
that two public addresses are talking; it cannot see who inside the bank,
or about what.

That one frame carries both halves of this project's story: a VLAN tag
from the department work on the way in, and ESP from the security work on
the way out.

**The honest limits.** Three things are *not* hidden, by design:

- **The Ethernet and outer IP headers stay readable.** They have to — a
  router cannot deliver a packet whose destination it cannot read.
  Encryption hides the contents, not the envelope.
- **Traffic analysis still works.** An observer learns that 203.0.113.10
  and 203.0.113.2 exchange traffic, and how much and when. Hiding that is
  a much harder problem and we have not attempted it.
- **Traffic inside a site is not encrypted.** A PC talking to a server at
  the same site never crosses the tunnel and is protected by VLANs and
  access lists, not by IPsec. That is the normal trade: encrypting every
  internal frame would cost far more than it is worth on a cable you
  already control.

**And the contrast that makes it evidence.** Figure 5 is this same tunnel
**before IPsec was applied**, and every layer is readable — outer header,
GRE header, inner addresses and the routing protocol inside. Put Figure 5
and Figure 10 side by side and the difference is the whole of section
12.9. GRE solved carriage; only IPsec solved secrecy.

### Redundancy at HQ

This requirement got the most attention, because it is the one with
measurable answers. **Redundancy here is two cooperating layers, not one.**

*A spare path, provided by Spanning Tree.* Every access switch is cabled
to both cores, but only one uplink forwards — the other is held blocked,
and those are the amber ports in Figure 1. If the forwarding uplink dies
the blocked one must take over. This is about **reaching the core at all**.

*A spare gateway, provided by HSRP.* The two cores share one virtual
address and PCs point at it; if the core owning it dies, the other claims
it. This is about **having something to send to** once you get there.

Neither is sufficient alone. A spare path to a core with no gateway is
useless, and a spare gateway you cannot reach is equally useless. The
failover below needed both.

![Continuous ping during the core failure](../../screenshots/05-f2b-hq-admin-continuous-ping-core1-failure.png)

**Figure 11 — six replies lost, then steady (test F2b).** We shut every
port on HQ-CORE1 while a continuous ping ran from HQ-ADMIN to a server on
the *other* core. Two independent measurements agree: **6 lost replies**
(about 6–7 seconds) and the HSRP state change logged at **+7.0 s**. The
log figure is the precise one — a timed-out ping line can last longer than
the one-second send interval, so a lost-reply count is a **lower bound**,
not a stopwatch.

**What had to happen in those seven seconds — and why the number is
suspiciously good.** We first explained this figure by saying the access
switches' blocked uplinks never had to move, so only HSRP's timers
mattered. **That explanation was wrong**, and the switch's own log says
so. HQ-ADMIN reaches the network through HQ-ACC1, whose **root port** for
VLAN 99 is `Gi0/1`, the uplink to HQ-CORE1 — the very switch being failed
— while `Gi0/2` to HQ-CORE2 sits as the **alternate port in Blocking**.
HQ-ACC1 logged `GigabitEthernet0/1, changed state to down` at `18:05:16`,
the exact instant the test began, and up again at `18:06:40` on restore.
The root port did not survive the test; the alternate had to take over,
and test H5 observed precisely that transition.

So both layers acted. The honest problem is the timing. We run **classic
PVST+** (`protocol ieee`, `Forward Delay 15 sec`), under which a port
moving to forwarding should spend 15 seconds listening and 15 learning —
about **30 seconds**, not seven. Packet Tracer moved it far faster than
its own advertised timers predict. We therefore report ~7 s as
**observed**, and decline to present it as what our design would achieve
on real equipment: on real classic-PVST+ switches this failover should
cost **30 seconds or more**, dominated by spanning-tree forward delay
rather than by HSRP. The protocol that genuinely converges in a few
seconds is **Rapid PVST+** — which is exactly the thing that would not
converge in our build (section 16), forcing us back to the classic
version. The uncomfortable summary is that the simulator gave us the
number Rapid PVST+ would have earned, using a protocol that should not
have produced it.

**Restoring the switch cost nothing at all** — no lost replies, only two
slower ones. Failing over costs seven seconds; failing back costs nothing,
because either core can reach the server and only ownership of the virtual
address changes.

**Tracking (tests H6 and H7).** Shutting a core's uplink dropped its HSRP
priority from 105 to 95, the other core took over, and the first reclaimed
the role when the link returned. The same mechanism on the edge routers
moves the DMZ gateway from HQ-R1 to HQ-R2 in **under three seconds**. Note
that one link failure produces two failovers at very different speeds:
shutting HQ-R1's internet link moves the DMZ gateway in ~2 s (HSRP) while
the branches take ~30 s to notice (OSPF dead timer). Same event, two
mechanisms, two orders of magnitude.

**What the redundancy does not cover — found by our own test.** Our first
version of the core-failure test pinged SRV-APP, which is cabled to
HQ-CORE1, the very switch being failed. So we measured how long the server
was unplugged, not how long failover took. Re-run against a server on the
other core, it gave the real figure. The flawed test exposed a real
weakness: **HSRP protects the gateway, not the server's cable.** Losing
HQ-CORE1 takes SRV-APP and SRV-DB with it regardless of how good the
gateway redundancy is.

### Do we have internet access?

Yes, and it is worth being precise. **Outbound**, every site reaches the
internet through its own edge router using PAT — the branches browse
through their own provider link rather than being carried to HQ first,
since only bank-to-bank traffic goes through the tunnels. **Inbound**,
only the website is reachable, and only on ports 80 and 443. **What "the
internet" is in our build:** Packet Tracer has no real internet. ISP-A and
ISP-B are two routers simulating providers and INTERNET-PC
(198.51.100.10) stands in for "somewhere outside". That is honest rather
than ideal — we can prove translation works and that private addresses are
unreachable from outside, but we cannot prove anything about real internet
behaviour. Test N3: a staff PC at HQ and one at Douala each ping
INTERNET-PC, and the translation tables show their private addresses
mapped to the routers' public addresses on different ports. Test N2 shows
the reverse is blocked. **What a real bank would add:** unfiltered staff
browsing is not something a bank would allow — a proxy or stateful
firewall would control which sites are reachable and inspect what returns.

![SSH from the management subnet, and from a user PC](../../screenshots/12-13-ssh-pair.png)

**Figure 12 — the same command, two different answers.** Left: HQ-ADMIN
(172.16.0.151, in the management block) runs `ssh -l admin 172.16.0.148`,
gets a `Password:` prompt, the warning banner, and the `HQ-ACC1#` prompt;
`show privilege` returns **level 15**. Right: HQ-PC01, in the user VLAN,
runs the identical command and gets `% Connection refused by remote host`.
HQ-ADMIN gets a password prompt; the user PC never does. That difference
is `access-class` acting **before** authentication. Note also what the
right-hand window shows above the refusal: the same PC had resolved
`www.bank.internal` a moment earlier, so it has working DNS and routing.
It is not cut off from the network; it is cut off from *managing* it.

![Douala PC refused when pinging SRV-APP](../../screenshots/10-acl-ping-blocked-douala.png)

**Figure 13 — the same PC, the same server, a different service.**
DLA-PC01 (172.16.1.7/26, gateway 172.16.1.1 — a branch address from the
local router pool) pings SRV-APP at 172.16.0.132 and gets four refusals
and 100% loss. Put this next to Figure 7, where the *same PC* loads the
application from the *same server*: the ACL permits TCP port 80 from
Douala and nothing else, so the browser works and ping does not. That is
the rule being selective rather than the link being broken. **The address
in the refusal is the interesting part**: the replies come from
**172.16.2.6**, HQ-CORE2's routed link, not HQ-CORE1's. On this run the
traffic reached HQ through the standby core, and it was **HQ-CORE2's copy
of SERVERS-PROTECT** that dropped it — the fix from section 16 working,
since with the ACL on one core only a failover would have removed the
protection silently.

![ipconfig /all on HQ-PC01](../../screenshots/06-dhcp-ipconfig-hq-pc01.png)

**Figure 14 — four numbers, none of them typed in.** HQ-PC01 received
172.16.0.11 with mask 255.255.255.128, the `/25` from our plan; DHCP and
DNS server both 172.16.0.134; and default gateway **172.16.0.1**. That
last one is the point. 172.16.0.1 is not the address of either core switch
— it is the HSRP virtual address. The PC has a gateway that survives a
switch failing and will never know which core answers for it. The request
also crossed a router to get here, via `ip helper-address`, since the
server is in VLAN 20 and the PC in VLAN 10.

## 15. Testing

Three rules shaped our testing. **Write the expected result first** —
before running a test we wrote down what should happen, which is what
caught two tests that were not testing what we assumed. **Test negatives
as well as positives**: "the application loads" is half the story, "the
database does not" is the other half, and a security control never tested
against the thing it should block has not been tested. **Test failures,
not just the happy path**: redundancy that has never been made to fail is
a claim, not a feature. The full plan, with every test's expected and
actual result, is in `docs/04-test-plan.md`.

| ID | Test | Expected | Result |
|---|---|---|---|
| R1 | OSPF adjacencies over all four tunnels | all FULL | Pass |
| D1 | HQ PC gets DHCP address | /25, gateway **172.16.0.1** | Pass |
| S1 | Application reachable by name from all three sites | page loads | Pass |
| S2 | `www.bank.internal` resolves internally | **private** address .180 | Pass |
| S5 | Email between sites, ACL permits 25/110 only | delivered both ways; counters increment | Pass |
| V3b | Real user traffic is encrypted | ESP step in the decision log | Pass |
| A1 | Branch PC: ping blocked, browser works | ping fails, page loads | Pass |
| A5 | SSH from admin only | admin in; user refused, no prompt | Pass |
| A7 | DMZ cannot reach the internal network | blocked | Pass |
| N1/N2 | Website reachable from outside; private addresses are not | loads via .2; all others fail | Pass |
| F2b | Core failure: gateway failover | ~7 s, PC keeps working | Pass |
| V4 | Tunnel failover | ~30–35 s (dead timer) | Pass |

**Three results that prove less than they appear to.** We record these
because overstating evidence would be worse than having less of it.
*A2's browse half:* the database server runs no web service at all, so
browsing to it would fail with or without the ACL — the **ping** half is
the meaningful evidence. *A6 (Telnet disabled):* Telnet to a hardened
device is accepted at the TCP level and then dropped, which looked
identical *before* hardening when no password was set; only the **pair**
of results, Telnet dropped and SSH succeeding, shows the setting is doing
the work. *Lost-ping counts:* these are lower bounds, for the reason in
section 14; where we quote a duration, the log timestamp is the figure we
trust.

## 16. Problems encountered

The four most instructive. The rest, with the full diagnosis of each, are
in `docs/03-implementation-log.md`.

**The IPsec licence could not be enabled from our workflow.** Every crypto
command was rejected; the commands appeared to succeed but nothing
appeared in the configuration. The securityk9 licence requires accepting
an agreement interactively, so we enabled it by hand in the Packet Tracer
interface on all four routers and reloaded. *Lesson: a command that
returns no error has not necessarily been applied — read the configuration
back.*

**Rapid Spanning Tree would not converge.** The two links between the
cores formed a loop: ports that should have been blocking were forwarding
for one VLAN, and traffic between the cores died. We first blamed
EtherChannel and spent time testing combinations of it; the real cause was
the Spanning Tree variant, and switching every switch to classic PVST+
fixed it. *Lesson: we changed two things at once and then could not tell
which had helped. Testing a matrix of combinations is what eventually
isolated it — and the answer was the one we had not suspected.*

**The encrypted tunnels stopped, with nothing in the configuration
wrong.** Both tunnels on one HQ router stopped carrying traffic while the
configuration was unchanged and the tunnels showed as up. Phase 1 still
read `ACTIVE`, but phase 2 — the keys that actually protect data — had
reached the end of its one-hour lifetime and had **not** been renegotiated
(`current outbound spi: 0x0(0)`, no ESP associations). Traffic did not
trigger a rebuild, because both routers still believed their phase-1
channel was usable; Packet Tracer has no `clear crypto` command of any
kind, and restarting the tunnel interfaces does not touch a stale phase-1
association. **What fixed it was a reload**, which forces both phases to
negotiate from nothing — fresh associations, counters climbing, every
adjacency back during boot. We then raised the phase-2 lifetime to 86,400
seconds on all four routers as a lab compromise, documented as such:
shorter lifetimes are more secure, and this only avoids a failed rekey
during a demonstration. Doing so taught us something else — Packet Tracer
does **not** negotiate the lifetime down to the lower of the two ends. The
same association reported 86,350 s at the HQ end and 3,576 s at the branch
end, so every router at both ends of a tunnel had to be reloaded, not just
one. It recurred on a cold start, not a rekey: a branch router failed phase 1
to both peers while an HQ router held a **one-sided** association to it —
ACTIVE, counters climbing, at one end of a tunnel whose other end had
nothing. A different router each time, so it is not tied to one device,
and a reload cleared it — but not always the obvious router: the branch
reload cleared one HQ router's stale association as a side effect, while
the other's `(deleted)` session survived it with the same connection id
and went only when that router was itself reloaded. *Lesson: a
security association is state, not configuration, and state can be wrong
while the configuration is right. We had been checking phase 1 as our
health check; climbing `encaps`/`decaps` counters at **both** ends are the
real evidence that a tunnel works.* **What saved us:** nothing actually
stopped. Both branches kept reaching HQ through their second tunnels for
the whole period — the third time in this project that the redundancy
absorbed a failure we had not planned.

**Two security controls that were present but incomplete.** These are the
findings we would most want a reader to notice, because in both cases
**every test passed**. First, we applied the server-protection ACL to
HQ-CORE1 and tested it there; HQ-CORE2 had no copy, so the protection
lasted exactly as long as HQ-CORE1 stayed active and the first failover
would have removed it silently. Second, reading the saved configurations
at the very end, we found the management access rule was on VTY lines 0–4
but not 5–15 on the four routers — and sessions are allocated
lowest-first, so anyone who opened five sessions would have landed on line
5 with **no source restriction at all**. Our own SSH test passed
throughout, because it only ever used line 0. *Lesson, and it is the one
we would underline: testing proves a control works where you tested it;
only reading the configuration proves it is complete.*

## 17. Limitations and future improvements

| Improvement | Why |
|---|---|
| **Port security and parked ports** | Designed but not built. Unused ports should sit in an unused VLAN and be shut down, and active ports should accept one MAC each. An unused live port is an open door |
| **Dual-homed servers** | Each server has one cable to one switch, so a core failure takes its servers with it regardless of HSRP. The fix is two cards per server, one to each core. Splitting the application and database across the cores would **not** help, since the service needs both |
| **Console login** | Specified in our security plan but not applied: the console was how we reached every device during the build, and a mistake there would have locked us out of all twelve at once |
| **A stateful firewall at the edge** | Our ACLs judge each packet alone and cannot tell a reply from an unsolicited packet — which is why the DMZ rule must permit traffic *from* port 80 back in, a crude approximation of "this is a reply" |
| **Multi-area OSPF** | One area is correct at this size. At four or five times the size, each site would be its own area with HQ as area 0, advertised as the summary route we already calculated in Part I |
| **A separate VLAN for the database** | SRV-APP and SRV-DB share VLAN 20, so traffic between them is switched and never meets an ACL — which is why test A3 passes trivially. Its own VLAN would force that traffic through a router where it could be filtered |
| **Per-department access policy** | The departments are separate broadcast domains and separate subnets, but routing between them is still allowed by default — the server ACL names whole sites, not departments. Making HR-ADMIN's records unreachable from an OPERATIONS counter PC is a few more lines, and it is *easy* precisely because of how the subnets were cut: each department is one clean wildcard. The addressing work is done; only the policy is outstanding |
| **The teleworker VPN** | Designed, pool reserved and already permitted to the application, but not built. If built it will also need SMTP and POP3 permissions to the mail server, or remote staff would reach the app but not their email |
| **Central authentication** | Named local accounts on twelve devices means twelve places to change a password. RADIUS or TACACS+ would centralise that and record which administrator ran which command |

## 18. Key takeaways

**Subnetting is not a separate exercise.** The same numbers we calculated
in Part I came back as wildcard masks in every access list and as DHCP
ranges in every pool. A mistake in the plan would have spread into the
security configuration without ever looking like an addressing error.

**The growth allowance paid for itself.** We added 20% to every subnet
slightly grudgingly. Then we realised we had missed the email server — and
it fitted as the fourth server in a subnet sized for four, with nothing to
redo.

**Redundancy has to be measured, not claimed.** "We have two cores" means
nothing until you switch one off and count. Doing so gave us seven
seconds, and it also showed that our redundancy did not protect the
servers' own cables — something we would never have found by reading our
own design.

**Write down what you expect before you test.** Twice, this revealed that
a test was not testing what we thought. It is uncomfortable to find that a
result you were pleased with proves less than you assumed, but much better
than finding out later.

**A passing test is not proof that a control is complete.** Both of our
late security findings were invisible to tests that passed. Reading the
configuration found them.

**Order matters more than we expected.** In an access list, moving one
line changes who can reach the bank. In a configuration file, the order
things are applied in changed whether the tunnels worked after a restart.

**Simulators have edges, and saying so is part of the work.** Packet
Tracer could not give us a database, tunnel keepalives, or a way to reset
an IPsec association. Each time the honest answer was to record the limit
and the workaround rather than quietly design around it and hope nobody
asked.

---

# Appendix — Abbreviations

| | |
|---|---|
| **ACL** | Access Control List |
| **ARP** | Address Resolution Protocol |
| **BPDU** | Bridge Protocol Data Unit |
| **CIDR** | Classless Inter-Domain Routing |
| **DHCP** | Dynamic Host Configuration Protocol |
| **DMZ** | Demilitarized Zone |
| **DNS** | Domain Name System |
| **ESP** | Encapsulating Security Payload (the IPsec part that encrypts) |
| **GRE** | Generic Routing Encapsulation |
| **HSRP** | Hot Standby Router Protocol |
| **ICMP** | Internet Control Message Protocol (what ping uses) |
| **IPsec** | Internet Protocol Security |
| **ISP** | Internet Service Provider |
| **MAC** | Media Access Control (a hardware address) |
| **MTU** | Maximum Transmission Unit |
| **NAT** | Network Address Translation |
| **NTP** | Network Time Protocol |
| **OSPF** | Open Shortest Path First |
| **PAT** | Port Address Translation |
| **POP3** | Post Office Protocol version 3 (collects email) |
| **PVST+** | Per-VLAN Spanning Tree Plus |
| **SMTP** | Simple Mail Transfer Protocol (sends email) |
| **SSH** | Secure Shell |
| **STP** | Spanning Tree Protocol |
| **SVI** | Switched Virtual Interface |
| **VLAN** | Virtual Local Area Network |
| **VLSM** | Variable Length Subnet Masking |
| **VPN** | Virtual Private Network |
| **VTY** | Virtual Teletype (a remote login session line) |

The finished network is `pkt/phase-12-sa-lifetime.pkt`; the earlier files
in that folder are the build phases in order. The device and port list is
in `docs/05-topology-and-cabling.md`, the full addressing and per-device
interface tables are in `docs/01-addressing-plan.md` and
`docs/06-interface-addressing.md`, every device's configuration as read
back from the equipment is in `configs/backup/`, and the build log with
every problem and its diagnosis is `docs/03-implementation-log.md`.
