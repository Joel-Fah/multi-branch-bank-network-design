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
everything for overlaps and mistakes. This part of the report covers those
subnetting steps; Part II covers the rest of the design and the build.

## 2. Addressing fundamentals

We chose the private block 172.16.0.0/22 (1,024 addresses) for the whole
bank, and we divide it with VLSM.

### Why 172.16 and not 192.168?

All three private ranges (10.x, 172.16.x and 192.168.x) work the same way
for subnetting. We avoided 192.168 because most home routers use
192.168.0.x or 192.168.1.x. If a teleworker's home network used the same
addresses as a bank subnet, their VPN connection would break.

### Why not one /24 per subnet?

A /24 gives 254 usable addresses. Bafoussam needs about 25, and a link
between two routers needs only 2, so most addresses would be wasted. Above
all, giving every network a /24 involves no subnetting at all, which is
the point of this exercise.

### Why a /22?

Everything does not fit in a single /24. The user subnets alone need
128 + 64 + 32 = 224 addresses, and adding the other subnets goes well past
256. A /23 would barely fit with no room to grow, so we took a /22. This
leaves a full spare /24 for a future branch.

### Classless Inter-Domain Routing (CIDR) vs classful addressing

The old classes (A, B, C) had fixed masks of /8, /16 and /24. They were
replaced by CIDR in 1993. With CIDR, the mask can end at any bit, and the
/26 notation is just how we write it.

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
needs. We used the same method for every subnet:

1. Count the devices in the subnet.
2. Add 20% for growth: multiply by 1.2 and round up (we can't have 3.6 servers).
3. Add the gateway addresses: 1 for a single router, 3 where HSRP is used.
4. Choose the smallest subnet where 2^h − 2 is at least the total.

### Why HSRP costs 3 addresses

At HQ, two core switches share the gateway job so the network survives if
one fails. Each switch keeps its own real address, and they share a third,
virtual address. The PCs use the virtual one as their gateway, so the
subnet needs 3 gateway addresses instead of 1.

### Results

| Subnet | Devices | With growth | Gateway | Total | Prefix | Usable | Spare |
|---|---|---|---|---|---|---|---|
| HQ users | 60 PCs | 72 | 3 | 75 | /25 | 126 | 51 |
| HQ servers | 3 servers | 4 | 3 | 7 | /28 | 14 | 7 |
| HQ DMZ (demilitarized zone) | 1 web server | 2 | 3 | 5 | /29 | 6 | 1 |
| HQ management | 5 switches | 6 | 3 | 9 | /28 | 14 | 5 |
| Douala users | 30 PCs | 36 | 1 | 37 | /26 | 62 | 25 |
| Douala management | 2 switches | 3 | 1 | 4 | /29 | 6 | 2 |
| Bafoussam users | 20 PCs | 24 | 1 | 25 | /27 | 30 | 5 |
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
  mask or DHCP range. This is the clearest return on the growth rule in
  the whole project: the allowance absorbed a real requirement we had
  not foreseen.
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
| Users | 172.16.0.0/25 | 255.255.255.128 | .1 – .126 | .127 | .1 (HSRP) |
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
| Users | 172.16.1.0/26 | 255.255.255.192 | .1 – .62 | .63 | .1 |
| Management | 172.16.1.64/29 | 255.255.255.248 | .65 – .70 | .71 | .65 |
| Free | 172.16.1.72 – .127 | | | | |

### Bafoussam: 172.16.1.128/25

| Subnet | Network | Mask | Usable range | Broadcast | Gateway |
|---|---|---|---|---|---|
| Users | 172.16.1.128/27 | 255.255.255.224 | .129 – .158 | .159 | .129 |
| Management | 172.16.1.160/29 | 255.255.255.248 | .161 – .166 | .167 | .161 |
| Free | 172.16.1.168 – .255 | | | | |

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
end), and loopbacks use /32s (one address per router). They all come from
172.16.2.0/24. Devices are named by site and role: HQ is headquarters, DLA
is Douala, BAF is Bafoussam; R is a router, CORE a core switch, ACC an
access switch, SW a switch and SRV a server (APP for the application, DB
for the database, NET for network services, WEB for the website, MAIL for
email).

### How the devices meet the requirements

We used Cisco 2911 routers, Cisco 3560-24PS multilayer switches at the HQ
core, Cisco 2960-24TT access switches and Packet Tracer's generic servers.
Each requirement from section 1 maps to specific devices:

| Requirement | Devices | How |
|---|---|---|
| Secure communication between sites | HQ-R1, HQ-R2, DLA-R1, BAF-R1 | Each branch router builds two encrypted tunnels, one to each HQ edge router, addressed from the tunnel /30s below |
| Access to central services | SRV-APP, SRV-DB, SRV-NET, SRV-MAIL | All servers sit in one HQ subnet (172.16.0.128/28); branches reach them through the tunnels |
| Automatic IP addressing | SRV-NET, DLA-R1, BAF-R1 | SRV-NET hands out HQ addresses; each branch router runs its own DHCP pool, so branches keep working if the tunnels fail |
| Secure remote connectivity | HQ-ADMIN, all routers and switches | Devices accept only SSH logins, and only from the HQ management subnet (172.16.0.144/28) where HQ-ADMIN sits; a VPN pool is reserved for teleworkers |
| Redundancy at HQ | HQ-R1, HQ-R2, HQ-CORE1, HQ-CORE2, ISP-A, ISP-B | Two edge routers on two different providers, two core switches sharing the gateways with HSRP, and every access switch connected to both cores |
| Public website (web server in the brief) | SRV-WEB, HQ-DMZ-SW | The web server is isolated in the DMZ (172.16.0.176/29), reachable through both edge routers |

### Point-to-point links and tunnels (mask 255.255.255.252)

| Link | Network | Addresses |
|---|---|---|
| HQ-R1 ↔ Core 1 | 172.16.2.0/30 | .1 HQ-R1, .2 Core 1 |
| HQ-R2 ↔ Core 2 | 172.16.2.4/30 | .5 HQ-R2, .6 Core 2 |
| Tunnel Douala ↔ HQ-R1 | 172.16.2.8/30 | .9 HQ-R1, .10 Douala |
| Tunnel Douala ↔ HQ-R2 | 172.16.2.12/30 | .13 HQ-R2, .14 Douala |
| Tunnel Bafoussam ↔ HQ-R1 | 172.16.2.16/30 | .17 HQ-R1, .18 Bafoussam |
| Tunnel Bafoussam ↔ HQ-R2 | 172.16.2.20/30 | .21 HQ-R2, .22 Bafoussam |
| Free | 172.16.2.24 – .239 | |

Each branch has two tunnels, one to each HQ edge router, so it can still
reach HQ if one router fails.

### Loopbacks (mask 255.255.255.255), from 172.16.2.240/28

| Device | Loopback 0 |
|---|---|
| HQ-R1 | 172.16.2.241 |
| HQ-R2 | 172.16.2.242 |
| HQ-CORE1 | 172.16.2.243 |
| HQ-CORE2 | 172.16.2.244 |
| DLA-R1 | 172.16.2.245 |
| BAF-R1 | 172.16.2.246 |

### Simulated internet (outside our plan)

The internet links use public addresses, which don't come from our private
block. We used 203.0.113.0/24 and 198.51.100.0/24, two ranges reserved for
documentation, so we never borrow someone's real addresses. We simulate
two Internet Service Providers (ISPs), ISP-A and ISP-B, so HQ has two
independent internet links.

| Link | Network | Addresses |
|---|---|---|
| ISP-A ↔ HQ-R1 | 203.0.113.0/30 | .1 ISP-A, .2 HQ-R1 |
| ISP-B ↔ HQ-R2 | 203.0.113.4/30 | .5 ISP-B, .6 HQ-R2 |
| ISP-A ↔ Douala | 203.0.113.8/30 | .9 ISP-A, .10 DLA-R1 |
| ISP-B ↔ Bafoussam | 203.0.113.12/30 | .13 ISP-B, .14 BAF-R1 |
| ISP-A ↔ ISP-B | 203.0.113.16/30 | .17 ISP-A, .18 ISP-B |
| ISP-A ↔ test PC | 198.51.100.0/24 | .1 ISP-A, .10 INTERNET-PC |

All five /30s start on multiples of 4 (.0, .4, .8, .12, .16), as rule 1
requires.

## 6. Interface addressing and DHCP ranges

Devices that others need to find get static addresses (gateways, servers,
switches); PCs get theirs from DHCP. In each users subnet, we kept the
first 5 usable addresses out of DHCP for gateways and future static
devices. Router interfaces are written like G0/1.10, meaning
GigabitEthernet port 0/1, sub-interface 10; each sub-interface serves one
Virtual Local Area Network (VLAN).

### HQ

| Subnet | Device | IP |
|---|---|---|
| Users /25 | HSRP virtual IP (PC gateway) | 172.16.0.1 |
| Users /25 | HQ-CORE1 / HQ-CORE2 | .2 / .3 |
| Users /25 | PCs (DHCP) | .6 – .126 |
| Servers /28 | HSRP virtual IP / CORE1 / CORE2 | .129 / .130 / .131 |
| Servers /28 | SRV-APP / SRV-DB / SRV-NET / SRV-MAIL | .132 / .133 / .134 / .135 |
| Management /28 | HSRP virtual IP / CORE1 / CORE2 | .145 / .146 / .147 |
| Management /28 | HQ-ACC1 / ACC2 / ACC3 | .148 / .149 / .150 |
| Management /28 | HQ-ADMIN (admin PC) | .151 |
| DMZ /29 | HSRP virtual IP / HQ-R1 / HQ-R2 | .177 / .178 / .179 |
| DMZ /29 | SRV-WEB | .180 |

### Branches

| Site | Device | Interface | IP | Mask |
|---|---|---|---|---|
| Douala | DLA-R1 (users gateway) | G0/1.10 | 172.16.1.1 | 255.255.255.192 |
| Douala | DLA-R1 (management gateway) | G0/1.99 | 172.16.1.65 | 255.255.255.248 |
| Douala | DLA-SW1 / DLA-SW2 | VLAN 99 | .66 / .67 | 255.255.255.248 |
| Douala | PCs (DHCP) | | .6 – .62 | 255.255.255.192 |
| Bafoussam | BAF-R1 (users gateway) | G0/1.10 | 172.16.1.129 | 255.255.255.224 |
| Bafoussam | BAF-R1 (management gateway) | G0/1.99 | 172.16.1.161 | 255.255.255.248 |
| Bafoussam | BAF-SW1 | VLAN 99 | .162 | 255.255.255.248 |
| Bafoussam | PCs (DHCP) | | .134 – .158 | 255.255.255.224 |

Every device in a subnet must use the same mask. If the router used /29
and a switch used /28, they would disagree about where the subnet ends and
which address is the broadcast.

### DHCP capacity check

| Pool | Range | Addresses | Needed with growth | Fits? |
|---|---|---|---|---|
| HQ users | 172.16.0.6 – .126 | 121 | 72 | Yes |
| Douala users | 172.16.1.6 – .62 | 57 | 36 | Yes |
| Bafoussam users | 172.16.1.134 – .158 | 25 | 24 | Yes, by one |

Bafoussam is the tight one. The /27 looked roomy for 20 PCs, but the
gateway and the 5-address reserve eat the margin. A second switch there
would force the subnet up to a /26.

## 7. Wildcard masks

Access lists don't use subnet masks; they use wildcard masks, which are
the subnet mask turned inside out. In a wildcard, 0 means "this bit must
match" and 1 means "don't care".

**wildcard = 255.255.255.255 − subnet mask**

| Prefix | Subnet mask | Wildcard | Used for |
|---|---|---|---|
| /22 | 255.255.252.0 | 0.0.3.255 | The whole bank |
| /25 | 255.255.255.128 | 0.0.0.127 | HQ users |
| /26 | 255.255.255.192 | 0.0.0.63 | Douala users |
| /27 | 255.255.255.224 | 0.0.0.31 | Bafoussam users |
| /28 | 255.255.255.240 | 0.0.0.15 | HQ servers, HQ management, VPN pool |
| /29 | 255.255.255.248 | 0.0.0.7 | DMZ |

Example: to allow only Douala's users to reach the banking app, the access
list names 172.16.1.0 with wildcard 0.0.0.63. That covers .0 to .63,
exactly the /26 we calculated in section 4. A wrong subnet calculation
would give a wrong wildcard, and the access list would let in too much or
too little.

## 8. Verification and lessons learned

Before building anything, we cross-checked every address against the plan:
no overlaps, every IP inside its own subnet, and no network or broadcast
address given to a device.

### What the cross-check caught

Our documents drifted apart once. The addressing plan still held our first
draft, with the DMZ at .160 and branch management as /28, while the
interface table used the corrected values. The cross-check found five
inconsistencies before any of them reached a router. Two of them (the
branch management masks) would have caused a real misconfiguration, since
the router and switches would have disagreed on the mask.

### What we learned

- Count everything that needs an address, not just the PCs. The gateway
  alone pushed Douala from a /27 to a /26, and HSRP pushed HQ from a /26
  to a /25.
- Growth and reserves matter as much as today's count. Without them, the
  HQ servers subnet would have had zero spare addresses, and Bafoussam's
  pool fits by only one.
- "Largest first" keeps every subnet on a valid boundary with no gaps.
- One contiguous block per site makes routing simpler: one summary route
  per site.
- Subnetting doesn't end with the plan. The same numbers come back as
  wildcard masks in the access lists and as DHCP ranges, so a mistake
  early on spreads everywhere.

---

*Part I ends here. Everything above was decided before we built anything.
Part II describes the network we then built from that plan, the techniques
we used, and the tests that show they work.*

---

# Part II — Design and implementation

## 9. Methodology

Part I section 1 describes how we worked top-down. This section adds the
parts that only apply to the build.

**Design first, then build.** Before touching Packet Tracer we wrote the
addressing plan, the topology and cabling, the services plan and the
security plan. Each build step was allowed to start only once the document
it depended on was finished. This stopped us inventing addresses at the
keyboard, which is where most of our early mistakes would have come from.

**Layer by layer, testing as we went.** We built in this order, and did
not start a layer until the previous one was verified:

1. devices and cabling
2. VLANs and trunks
3. inter-VLAN routing
4. HSRP, Spanning Tree
5. ISP links and WAN addressing
6. routing (OSPF)
7. VPN tunnels (GRE, then IPsec)
8. DHCP and server services
9. NAT and access lists
10. SSH and device hardening
11. email

The value of this order is that when something broke, only one layer had
changed, so the cause was never far away. When we skipped ahead once —
testing a VPN before checking that routing was stable — we lost more time
finding the cause than the ordering would have cost.

**Expected results written before the test.** For every test we wrote down
what we expected to see *before* running it. This matters more than it
sounds: it is very easy to run a test, see something, and decide
afterwards that it is what you wanted. Twice, writing the expectation
first is what showed us a test was not testing what we thought (sections
15 and 16).

**Documentation as we went.** We kept a build log with what we did, what
broke, and how we fixed it, written at the time rather than afterwards.
Most of section 16 comes from that log.

## 10. Constraints and how we handled them

### Details the brief did not give

The brief gave us three sites and a list of requirements, and little else.
We had to decide the number of switches, the VLAN layout, the routing
protocol, which services run where, and what "secure" means in practice.
Every one of those decisions is recorded with the alternatives we
considered and why we rejected them. Where the brief was genuinely
ambiguous — for example "main servers" — we wrote down our reading rather
than pretending the brief was clear.

### Packet Tracer limitations

Packet Tracer is a simulator, not a real network. Some things simply do
not exist in it, and we had to say so rather than pretend:

| Limitation | What we did |
|---|---|
| **No database service.** PT has no database server | SRV-DB is a host at a known address with every service switched off. Its isolation is *proved by test* (A2, A3) rather than claimed |
| **No banking application.** PT cannot run one | SRV-APP serves a web page standing in for the application — the closest honest approximation |
| **The securityk9 licence needs an interactive agreement** that our workflow could not answer | Enabled by hand in the Packet Tracer interface on all four routers, then verified |
| **`crypto key generate rsa modulus 2048` is rejected as one line** | Only the interactive form works; we answered the key-size question separately. 2048 bits worked on all twelve devices |
| **`keepalive` is rejected on tunnel interfaces** | Tunnel failure detection falls to the routing protocol's dead timer — which is exactly why it takes ~30–35 s instead of seconds (section 14) |
| **No `clear crypto` command** | IPsec security associations cannot be reset from the command line; recovery needs the crypto map re-applied to the interface |
| **Spanning-tree state changes are not logged** | Spanning Tree timing cannot be measured from logs, only HSRP and routing can |

### Hardware constraints

**The 2911 router has only three Gigabit ports.** At HQ this is exactly
enough: one to the ISP, one to the core switch, one to the DMZ switch,
with nothing spare. On ISP-A we needed a fourth port for the test PC and
had to add an expansion module — and the module we had planned turned out
not to work, which changed the cable type as well (section 16).

**Packet Tracer servers have one network card.** This is not a detail. It
means a server can be connected to one switch only, so no server can be
dual-homed to both cores. Our F2b test exposed exactly what that costs
(section 14), and it is the first thing we would change with real hardware.

**Time.** Two techniques that we designed were not built: port security
and parking unused ports in an unused VLAN. They are specified in our
security plan and listed honestly in section 17 as not done, rather than
quietly dropped.

## 11. Design overview

![Final topology](../../screenshots/01-topology-final.png)

**Figure 1 — the finished network.** The amber markers are the most
important thing in this picture, and they are easy to mistake for faults.
They are ports that Spanning Tree has deliberately **blocked**: each
access switch's second uplink — the one going to HQ-CORE2 — and one of the
two links between the cores. Every one of them is a cable that is plugged
in, powered, and carrying nothing.

That is the point. Each access switch has two paths up into the core, and
if both forwarded at once the network would have a loop. Spanning Tree
picks one, keeps the other idle, and watches it. The amber ports are
therefore not wasted cable — they are **the spare paths**, held ready. When
the active path fails they turn green and start forwarding, which is
exactly what we observed in test H5 and measured in F2b (section 14.5).
A reader looking at this diagram should see redundancy standing by, not
something switched off.

### The shape of the network

**At HQ we used a collapsed-core design.** In a large network there are
three layers — access (where PCs plug in), distribution (which groups
them) and core (which moves traffic fast between groups). For a 60-user
site that is overkill, so the distribution and core layers are collapsed
into one pair of multilayer switches. HQ-CORE1 and HQ-CORE2 therefore do
two jobs at once: they switch traffic inside each VLAN, and they route
between VLANs.

**Between sites we used hub-and-spoke.** HQ is the hub; Douala and
Bafoussam are spokes. Each branch has two tunnels, both to HQ, and none to
each other. Branch-to-branch traffic goes through HQ. A full mesh would
give branches a direct path, but with three sites it would add tunnels and
complexity for traffic that barely exists — the branches talk to the
central servers, not to each other. Hub-and-spoke also matches where the
servers actually are.

### Device choices

| Device | Model | Why this model |
|---|---|---|
| HQ-R1, HQ-R2, DLA-R1, BAF-R1 | Cisco 2911 | It supports the securityk9 licence that IPsec needs. The smaller 1941 has fewer ports and we needed three at HQ |
| HQ-CORE1, HQ-CORE2 | Cisco 3560-24PS | A **multilayer** switch: it can switch *and* route, which is what a collapsed core needs. A plain 2960 cannot route between VLANs |
| Access switches (6) | Cisco 2960-24TT | 24 access ports, which is what set our switch counts in Part I section 3. No routing needed at the access layer |
| HQ-DMZ-SW | Cisco 2960-24TT | A small separate switch so the DMZ is physically separate from the internal network |
| Servers (5) | Server-PT | Packet Tracer's generic server, which provides HTTP, DNS, DHCP, email, syslog and NTP services |

We originally chose a 3650 for the core and changed to the 3560 because
the 3650 in Packet Tracer needs a power supply added by hand before it
will switch on at all — a simulator quirk with no educational value.

### Why the web server is connected separately

Looking at Figure 1, four servers hang off the core switches and one —
SRV-WEB — sits on its own little switch between the two edge routers.
That is deliberate, and it is probably the single most important security
decision in the design.

**The idea: a DMZ.** A DMZ (demilitarized zone) is a network for servers
that **strangers must be able to reach**. The public website is the only
thing in our bank that the whole internet is invited to talk to. That also
makes it the most likely thing to be broken into: it is the one service we
cannot hide behind a firewall rule saying "staff only".

**So we assume it will be compromised one day, and plan for that.** The
question stops being "how do we keep attackers out of the web server?" and
becomes "when someone owns the web server, what can they reach next?" If
SRV-WEB sat in VLAN 20 with the application and database servers, the
answer would be: everything, immediately, because they would already be
inside the servers subnet with no router between them and the database.

**What the separation buys us.**

- **The most exposed server is not on the internal network at all.** It
  lives in 172.16.0.176/29, its own subnet on its own switch.
- **Internet traffic never enters the core.** A visitor's packet goes
  ISP → edge router → DMZ switch → SRV-WEB and back. It never touches
  HQ-CORE1, HQ-CORE2, or any VLAN where staff or servers live.
- **The way back in is a one-way door.** The DMZ-IN access list on each
  edge router lets the web server's *replies* reach staff browsers, and
  lets the DMZ reach the internet, but **denies DMZ-to-internal** for
  everything else. A compromised web server can answer requests and talk
  outward; it cannot start a conversation with the database.

**Evidence (test A7).** From SRV-WEB we tried to reach the database server
and a core switch's management address. Both failed, and the access list's
deny counter incremented by exactly the number of attempts. The web server
is contained, and we measured it rather than assuming it.

**No management address on the DMZ switch.** HQ-DMZ-SW has no IP address
at all. It cannot be logged into over the network, because there is
nothing to log in to — it is configured through its console port only. An
attacker who owns SRV-WEB cannot attack the switch it is plugged into.
Section 17 notes the cost of this: that switch's logs stay local, which is
unfortunate for the one device in the most exposed zone.

**Why it connects to both edge routers.** The DMZ switch links to HQ-R1
*and* HQ-R2, which share the DMZ gateway 172.16.0.177 using HSRP group 30
— the same technique as the user VLANs, applied here. If HQ-R1 or its
internet link fails, HQ-R2 takes over the gateway in under three seconds
(test H7), and the website stays up.

**And that is where the asymmetric address translation comes from.** Both
edge routers publish SRV-WEB, on 203.0.113.2 and 203.0.113.6. But the web
server has only **one** default gateway, held by whichever router is HSRP
active. A session arriving on HQ-R2 therefore leaves through HQ-R1, the
translation does not match, and it fails. So we publish only 203.0.113.2
as the website address; 203.0.113.6 becomes the working address precisely
when HQ-R1 fails and HQ-R2 inherits the gateway. The redundancy is real,
but it is failover redundancy, not load sharing — and we say so rather
than claiming both addresses work at once.

**The weakness we accepted.** The DMZ switch itself is a single point of
failure: one switch, no second path. If it fails, the public website is
offline, even though both routers are fine. We accepted this because the
DMZ holds one server and the alternative — a second DMZ switch with
redundant links — would cost a switch and add spanning-tree complexity to
protect a single web server. In a bank where the website took
transactions rather than showing information, that trade would go the
other way.

## 12. The techniques

Each technique below is described the same way: **what** it is, **why** we
needed it, **where** we used it, **how** it works, and **evidence** that it
works. Commands are shown as one or two short samples only; the full
configurations are in `configs/backup/`.

### 12.1 VLANs and trunks

**What.** A VLAN (Virtual Local Area Network) splits one physical switch
into several separate logical switches. Devices in different VLANs cannot
talk to each other without a router, even if they are plugged into the same
switch.

**Why.** The bank needs its servers separated from its users, and its
management interfaces separated from both. Without VLANs we would need a
separate physical switch per group.

**Where.** VLAN 10 users, 20 servers, 30 DMZ, 99 management, 999 unused —
the same numbers at every site. VLAN numbers are only locally significant,
so reusing them is safe, and it means every switch configuration reads the
same way.

**How.** Access ports carry one VLAN and send frames untagged. Trunk ports
carry several VLANs and tag each frame with its VLAN number using 802.1Q.
One VLAN per trunk, the **native VLAN**, travels untagged.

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

**The native VLAN 999 deserves an explanation**, because it looks like a
pointless empty VLAN. By default the native VLAN is VLAN 1, which is also
where unused ports sit. An attacker on a VLAN-1 access port can send a
frame that already carries a VLAN tag; the switch strips its own (absent)
tag and forwards the frame onto the trunk, where the far end believes the
attacker's tag. That is **VLAN hopping** by double tagging. The defence is
to make the native VLAN one that has no ports in it at all, so there is no
access port for the attack to start from. We created VLAN 999, named it
NATIVE-UNUSED, and never assigned a port to it.

**Evidence.** Test W1: every trunk shows native VLAN 999 and the expected
allowed list; every access port is in its designed VLAN.

### 12.2 Inter-VLAN routing

**What.** Moving traffic between VLANs, which needs a router or a
multilayer switch.

**Why.** Users in VLAN 10 must reach servers in VLAN 20.

**Where.** Two different methods, for two different situations.

**How — at HQ, Switched Virtual Interfaces.** The 3560 is a multilayer
switch, so it can route internally. We give each VLAN a virtual interface
with an IP address, and turn on routing:

```
ip routing
!
interface Vlan10
 ip address 172.16.0.2 255.255.255.128
```

**How — at the branches, router-on-a-stick.** The branches have only
layer-2 switches, so routing must happen on the router. One physical link
carries all VLANs as a trunk, and the router has a sub-interface per VLAN:

```
interface GigabitEthernet0/1.10
 encapsulation dot1Q 10
 ip address 172.16.1.1 255.255.255.192
```

`encapsulation dot1Q 10` tells the sub-interface which tag to answer to.
The branch router also has a `.999` sub-interface with **no IP address**,
whose only job is to claim the native VLAN so the router and switch agree
about untagged frames.

**Why two methods.** Router-on-a-stick is cheaper but all inter-VLAN
traffic crosses one link twice, and the router becomes a single point of
failure. At HQ, with 60 users and redundancy required, that is the wrong
trade; at a 30-user branch with one router anyway, it is the right one.

**Evidence.** Test R1 and the walkthroughs in section 13.

### 12.3 DHCP and DHCP relay

**What.** DHCP (Dynamic Host Configuration Protocol) gives a PC its
address, mask, gateway and DNS server automatically. The exchange is four
messages — Discover, Offer, Request, Acknowledge.

**Why.** The brief asks for automatic IP addressing. With 110 PCs, manual
addressing would be slow and error-prone.

**Where.** HQ is served by SRV-NET; each branch router serves its own site.

**How — and why the two are different.** A DHCP Discover is a *broadcast*,
and routers do not forward broadcasts. At HQ the server is in VLAN 20 and
the PCs are in VLAN 10, so the broadcast would never arrive. `ip
helper-address` makes the core switch pick up the broadcast and forward it
to the server as a unicast, adding the receiving interface's address so
the server knows which pool to use:

```
interface Vlan10
 ip helper-address 172.16.0.134
```

The branches instead run a pool on the router itself:

```
ip dhcp excluded-address 172.16.1.1 172.16.1.5
ip dhcp pool DLA-USERS
 network 172.16.1.0 255.255.255.192
 default-router 172.16.1.1
 dns-server 172.16.0.134
```

**We did this deliberately.** A branch pool keeps working when the tunnels
to HQ are down, so a WAN failure does not also stop people getting
addresses. Note the DNS server is still the central one, so name
resolution *does* depend on the tunnel even though addressing does not.

**One detail worth noticing.** The gateway handed to HQ PCs is
**172.16.0.1** — the HSRP virtual address, not either core's real address.
That is the entire point of the virtual address, and it is what test D1
actually checks.

**Evidence.** Tests D1–D3. Every PC received an address in the planned
range with the right mask and gateway; Douala's first lease was
172.16.1.6, proving the five-address reserve took effect.

### 12.4 DNS

**What.** DNS (Domain Name System) turns a name into an address.

**Why.** Staff should type `app.bank.internal`, not `172.16.0.132`. Names
also mean a server can move without reconfiguring every PC.

**Where.** SRV-NET, serving the zone `bank.internal`.

**How.** Four records at first, five after the mail server was added:

| Name | Address |
|---|---|
| app.bank.internal | 172.16.0.132 |
| db.bank.internal | 172.16.0.133 |
| ns.bank.internal | 172.16.0.134 |
| mail.bank.internal | 172.16.0.135 |
| www.bank.internal | 172.16.0.180 |

**The `www` record is the interesting one.** It points at the web server's
**private** DMZ address, not its public address. Staff inside the bank
therefore reach the website directly across the internal network. If our
DNS returned the public address instead, internal traffic would have to
leave through the edge router and come back in through address
translation to reach a server a few metres away — a wasteful pattern
called NAT hairpinning. People outside the bank ask public DNS and get the
public address. The two audiences get different answers because they ask
different servers; this is called **split-horizon DNS**.

**Evidence.** Test S2: `nslookup www.bank.internal` returns 172.16.0.180
from both an HQ and a branch PC.

### 12.5 Spanning Tree

**What.** Spanning Tree Protocol stops loops in a switched network by
blocking some ports, leaving exactly one active path between any two
points. If an active link fails, a blocked port takes over.

**Why.** Our access switches each have two uplinks, one to each core, and
the cores have two links to each other. That redundancy creates physical
loops, and a loop in a switched network is catastrophic: broadcast frames
circulate forever, multiply, and the network stops.

**Where.** Every switch. HQ-CORE1 is the root for all HQ VLANs; DLA-SW1 is
the root at Douala.

**How.** Switches exchange BPDUs (Bridge Protocol Data Units) and elect a
root bridge — the switch with the lowest priority value. Each other switch
picks its best path to the root and blocks the rest. We set HQ-CORE1's
priority to 4096 and HQ-CORE2's to 8192 so the root is chosen by us rather
than by accident, and so the Spanning Tree root is the **same switch** as
the HSRP active gateway — otherwise traffic would cross the inter-core
link unnecessarily on its way out.

```
spanning-tree vlan 1,10,20,99,999 priority 4096
```

![BPDU received by DLA-SW2](../../screenshots/02-stp-bpdu-dla-sw2-root-dla-sw1.png)

**Figure 2 — a BPDU, which is how switches agree on the root.** DLA-SW2
has received this frame from DLA-SW1. The Root ID is 4106, which is
DLA-SW1's priority 4096 plus the VLAN number 10, and the TCI field reads
0x000a — VLAN 10. This is the extended system ID: the VLAN number is added
to the priority so each VLAN can have its own tree.

**Evidence.** From HQ-ACC1, read live:

```
HQ-ACC1# show spanning-tree vlan 10
  Root ID    Priority    4106
             Address     0009.7C39.8858
             Port        25(GigabitEthernet0/1)

Interface        Role Sts
Gi0/1            Root FWD
Gi0/2            Altn BLK
```

`Gi0/1` is the path to the root and forwards; `Gi0/2`, the second uplink,
is Alternate and **blocking** — held in reserve. Those are the amber
markers in Figure 1.

**A problem we hit.** We first used Rapid PVST+, the faster variant, and
the inter-core links would not converge — we had a loop. Switching every
switch to classic PVST+ fixed it. The cost is slower recovery: classic
Spanning Tree waits 15 seconds in listening and 15 in learning before a
blocked port forwards. That is why the inter-core test takes ~30–50 s while
HSRP failover takes 7 (section 14).

### 12.6 HSRP

**What.** HSRP (Hot Standby Router Protocol) lets two routers share one
virtual IP address. One is active and answers for it; the other waits. If
the active one fails, the standby takes over the same address.

**Why.** The brief requires redundancy at HQ. A PC has exactly one default
gateway address, so without HSRP, losing the gateway means every PC in
that VLAN is cut off until someone reconfigures them.

**Where.** HQ-CORE1 and HQ-CORE2 for VLANs 10, 20 and 99; HQ-R1 and HQ-R2
for the DMZ.

**How.**

```
interface Vlan10
 standby version 2
 standby 10 ip 172.16.0.1
 standby 10 priority 105
 standby 10 preempt
 standby 10 track GigabitEthernet0/1
```

The virtual IP `172.16.0.1` is what DHCP hands to every PC. Priority
decides who is active; **preempt** lets a recovered router take the role
back.

**Two details we got wrong first and then understood.**

*Preempt belongs on both routers, not just the preferred one.* We first
put it only on HQ-CORE1, reasoning that preempt on both would mean two
devices arguing. That is backwards: preempt only acts on a *strictly
higher* priority, so the standby never steals the role in normal
operation. But when tracking lowers the active router's priority below the
standby's, the standby can only take over **if it has preempt**. Without
it, the failover simply would not happen.

*Tracking is what makes HSRP useful here.* `track GigabitEthernet0/1`
watches the uplink. If that link dies, the core is still alive but has no
path onward — a PC pointed at it would be black-holed. Tracking lowers the
priority so the other core takes over. We used 105 and 100 rather than 110
and 100 because Packet Tracer's bare `track` decrements by 10, and
110 − 10 = 100 would tie; IOS breaks ties by the higher IP address, which
the wrong switch holds. With 105, the decrement to 95 is decisive.

**Evidence.** Live, with the network healthy:

```
HQ-CORE1# show standby brief
Interface   Grp  Pri P State    Active    Standby       Virtual IP
Vl10        10   105 P Active   local     172.16.0.3    172.16.0.1
Vl20        20   105 P Active   local     172.16.0.131  172.16.0.129
Vl99        99   105 P Active   local     172.16.0.147  172.16.0.145
```

Measured failover is in section 14.

### 12.7 OSPF

**What.** OSPF (Open Shortest Path First) is a routing protocol. Routers
tell each other which networks they can reach, and each builds a map and
calculates the best path.

**Why.** We have six routing devices and a dozen subnets. Static routes
would work but would need editing on several devices every time anything
changed — and, more importantly, they would not react when a link failed.
OSPF reroutes automatically, which is what the redundancy requirement
needs.

**Where.** Every router and both cores, in a single area 0.

**How.**

```
router ospf 1
 router-id 172.16.2.241
 passive-interface GigabitEthernet0/0
 network 172.16.2.0 0.0.0.3 area 0
```

Note the `network` statement takes a **wildcard** mask, the same inside-out
mask from Part I section 7. `passive-interface` tells OSPF not to send
hellos on an interface — we use it on every interface that has no router
on the other end, such as those facing user VLANs or the ISP. Sending
routing messages to users would be noise at best and an information leak
at worst.

**Why one area.** Areas divide a large OSPF network so that instability in
one part does not force every router to recalculate. With three sites and
about twenty routing devices, one area is simpler and the recalculation
cost is trivial. Section 17 says when we would split it.

**Evidence.** Each branch router holds adjacencies to both HQ routers, and
HQ learns the branch subnets through the tunnels:

```
DLA-R1# show ip ospf neighbor
Neighbor ID     Pri   State      Dead Time   Address       Interface
172.16.2.241      0   FULL/  -   00:00:33    172.16.2.9    Tunnel1
172.16.2.242      0   FULL/  -   00:00:35    172.16.2.13   Tunnel2
```

### 12.8 GRE tunnels

**What.** GRE (Generic Routing Encapsulation) wraps a packet inside
another packet, creating a virtual point-to-point link between two routers
across a network that sits in between.

**Why.** Our sites are joined by the internet, which cannot carry our
private 172.16 addresses and cannot carry OSPF. A tunnel makes the two
routers behave as though they had a direct cable, so private addressing
and routing work across it.

**Where.** Four tunnels: each branch to each HQ edge router.

**How.**

```
interface Tunnel1
 ip address 172.16.2.10 255.255.255.252
 mtu 1476
 tunnel source GigabitEthernet0/0
 tunnel destination 203.0.113.2
```

The tunnel interface has a private address from our plan; the source and
destination are the **public** addresses. A packet entering Tunnel1 gets a
new outer IP header addressed public-to-public, so the internet can carry
it. `mtu 1476` leaves room for the extra headers.

![GRE packet, OSI view](../../screenshots/03-gre-without-ipsec-osi-dla-r1.png)

![GRE packet, details](../../screenshots/04-gre-without-ipsec-pdu-details-dla-r1.png)

**Figures 3 and 4 — GRE alone hides nothing.** These two captures were
taken **before we added IPsec**, and they are in the report precisely to
show what GRE does *not* do. Every layer is readable: the outer IP header
(203.0.113.6 → 203.0.113.10, protocol 47 = GRE), the GRE header, the inner
IP header (172.16.2.13 → 224.0.0.5, protocol 89 = OSPF) and the OSPF Hello
itself. Anyone watching the provider's network could read our internal
addressing and our routing. GRE solves *carriage*, not *secrecy*. That is
why section 12.9 exists.

**Evidence.** Test R1: with the tunnels up, each branch router has two
FULL OSPF adjacencies and HQ learns the branch subnets through them.

### 12.9 IPsec

**What.** IPsec (Internet Protocol Security) encrypts and authenticates IP
packets. It negotiates in two phases: phase 1 builds a secure management
channel between the two routers; phase 2 builds the keys that actually
protect the data.

**Why.** This is the "secure communication between sites" requirement.
Figures 3 and 4 show exactly what we are fixing.

**Where.** On all four tunnels, applied to each router's outside
interface.

**How.** Four pieces must match at both ends:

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
crypto map BANK-MAP 10 ipsec-isakmp           ! tie them together
 set peer 203.0.113.2
 set transform-set BANK-TS
 match address VPN-TO-HQ-R1
```

**The access list is the subtle part.** It matches **GRE between the two
public addresses**, not the inner user subnets. Because GRE has already
wrapped everything, protecting the GRE packet protects all of it — one
rule covers every VLAN at the branch, now and in future. The two ends'
lists must be exact mirrors, with source and destination swapped.

**A consequence worth stating:** because the tunnel traffic leaves through
an interface that address translation does not treat as "outside", and
because the outer packet is sourced from the router's own public address,
NAT never touches it. A plain-IPsec design would have needed an explicit
exemption; ours does not.

**Evidence.**

```
DLA-R1# show crypto isakmp sa
dst             src             state     conn-id status
203.0.113.6     203.0.113.10    QM_IDLE      1074  ACTIVE
203.0.113.2     203.0.113.10    QM_IDLE      1086  ACTIVE
```

`QM_IDLE` means phase 1 finished and is idle, ready to build data keys —
the healthy state, not a stuck one.

![IPsec decryption at DLA-R1](../../screenshots/09-ipsec-esp-decrypts-dla-r1.png)

**Figure 5 — the same tunnel, after IPsec.** This is deliberately the pair
to Figures 3 and 4. Same two routers, same direction (HQ-R2 203.0.113.6 →
DLA-R1 203.0.113.10), same kind of packet — an OSPF hello for 224.0.0.5 —
and the same tunnel, Tunnel2. The only thing that changed between the two
captures is that IPsec is now applied.

The decision log is where the difference shows:

```
3. ESP receives a ESP PDU which requires to be authenticated and decrypted.
4. ESP finds a matching SPI for the encrypted packet and decrypts it.
...
7. The GRE header of the packet is removed and sent to port Tunnel2.
...
11. The device receives an OSPF packet.
12. The OSPF packet is a Hello packet.
```

Steps 3 and 4 do not exist in Figures 3 and 4. There the packet arrived
and was simply unwrapped; here the router has to **decrypt it before it
can see anything at all**, which is only possible because the far end
encrypted it. The order is worth following: decrypt first (3–4), *then*
remove the GRE header (7), *then* find an OSPF hello inside (11–12). That
is the GRE-inside-IPsec stack being peeled in reverse.

There is a quieter clue in the layer panel too. In Figure 3 the Layer 3
box reads `IP Header Src. IP: 203.0.113.6, Dest. IP: 203.0.113.10` **and
then `OSPF HELLO`** — the simulator could see straight through to the
hello as the frame arrived. In Figure 5 the same box stops at the IP
header. There is nothing to report above it, because above it is ESP.

One note about this figure: it is the *receiving* half. The sending half
is its mirror, and the sender's log states it just as plainly: `The
traffic is interesting traffic and needs to be encrypted`, then `ESP
encrypts the received packet`, then `An IPSEC (ESP/AH) message is sending
out of GigabitEthernet0/0`.

### 12.10 NAT and port forwarding

**What.** NAT (Network Address Translation) rewrites addresses as packets
cross between the private network and the internet. PAT (Port Address
Translation) is the form where many private addresses share one public
address, told apart by port number.

**Why.** Our 172.16 addresses are private and cannot be routed on the
internet. Staff still need internet access, and the bank's website must be
reachable from outside.

**Where.** All four edge routers run PAT outbound; HQ-R1 and HQ-R2
additionally publish the web server.

**How — outbound.**

```
ip access-list standard NAT-INSIDE
 permit 172.16.0.0 0.0.3.255
!
ip nat inside source list NAT-INSIDE interface GigabitEthernet0/0 overload
!
interface GigabitEthernet0/0
 ip nat outside
interface GigabitEthernet0/1
 ip nat inside
```

`overload` is Cisco's word for PAT. The wildcard `0.0.3.255` is the /22
from Part I section 7 — the whole bank.

**How — inbound.** The website is published with *port forwarding* rather
than a one-to-one translation, so only ports 80 and 443 are exposed:

```
ip nat inside source static tcp 172.16.0.180 80  203.0.113.2 80
ip nat inside source static tcp 172.16.0.180 443 203.0.113.2 443
```

If SRV-WEB ever ran another service, it would still be unreachable from
outside, because no translation exists for it. Smallest possible opening.

**Evidence.** HQ-R1's translation table shows both kinds at once:

```
Pro  Inside global     Inside local       Outside local
icmp 203.0.113.2:25    172.16.0.11:25     198.51.100.10:25    <- PAT, a staff PC
tcp  203.0.113.2:80    172.16.0.180:80    198.51.100.10:1025  <- a live visit to the website
```

![INTERNET-PC loading the bank's public site](../../screenshots/11-internet-pc-website.png)

**Figure 6 — the public side of the static translation.** INTERNET-PC sits
outside the bank entirely, on the simulated internet, and asks for
`http://203.0.113.2`. It has no route to 172.16.0.180 and no way to learn
one; the only reason a page comes back is the static translation on HQ-R1
rewriting the destination to SRV-WEB. The page itself is Packet Tracer's
default web page, which is the simulator's stand-in for a real site — what
matters here is that the request crossed from a public address into the
DMZ and the reply found its way back.

### 12.11 Access control lists

**What.** An ACL (Access Control List) is an ordered list of permit and
deny rules. The router reads it top to bottom, acts on the first match,
and applies an invisible "deny everything else" at the end.

**Why.** VLANs separate traffic, but inter-VLAN routing then joins it back
together. Without filtering, any user PC could reach the database server.
"Access to central banking services" has to mean *the services*, not
unrestricted access to the machines.

**Where.** Three lists:

| ACL | Where applied | Purpose |
|---|---|---|
| SERVERS-PROTECT | outbound on VLAN 20 on **both** cores | Who may reach which server, and on which port |
| DMZ-IN | inbound on the DMZ interface of both edge routers | Stop a compromised web server reaching the bank |
| MGMT-ONLY | on the VTY lines of all twelve managed devices | Who may open a management session |

**How — a sample from SERVERS-PROTECT:**

```
 permit tcp 172.16.1.0 0.0.0.63 host 172.16.0.132 eq 80     ! Douala -> app, web only
 permit udp 172.16.0.0 0.0.3.255 host 172.16.0.134 eq 53    ! whole bank -> DNS
 permit icmp 172.16.0.144 0.0.0.15 172.16.0.128 0.0.0.15    ! admins may ping servers
 permit tcp 172.16.1.0 0.0.0.63 host 172.16.0.135 eq 25     ! Douala -> mail, SMTP
 deny ip any any
```

Every wildcard here is one we calculated in Part I section 7. The ACL is
where the subnetting work comes back: get the /26 wrong and this rule lets
in the wrong people.

**Order is the whole design in DMZ-IN.** Its last rule permits the DMZ to
reach `any`, which includes the internal network — and it is only safe
because the rule above it already denies DMZ-to-internal. Swap those two
lines and the ACL permits a compromised web server to reach the entire
bank, while still looking plausible.

**Evidence.** Hit counters prove each rule carries its own traffic:

```
HQ-CORE1# show access-lists SERVERS-PROTECT
 permit tcp 172.16.0.0 0.0.0.127 host 172.16.0.132 eq www (5 match(es))
 permit tcp 172.16.1.0 0.0.0.63  host 172.16.0.132 eq www (8 match(es))
 permit udp 172.16.0.0 0.0.3.255 host 172.16.0.134 eq 123 (4699 match(es))
 permit tcp 172.16.0.0 0.0.0.127 host 172.16.0.135 eq smtp (5 match(es))
 deny ip any any
```

![Douala PC refused when pinging SRV-APP](../../screenshots/10-acl-ping-blocked-douala.png)

**Figure 7 — the same PC, the same server, a different service.** DLA-PC01
(172.16.1.7/26, gateway 172.16.1.1 — a branch address from the local
router pool) pings SRV-APP at 172.16.0.132 and gets four refusals and 100%
loss. Put this next to Figure 10, where the *same PC* loads the
application from the *same server*: the ACL permits TCP port 80 from
Douala and nothing else, so the browser works and ping does not. That is
the rule being selective rather than the link being broken.

**The address in the refusal is the interesting part.** The replies come
from **172.16.2.6** — HQ-CORE2's routed link, not HQ-CORE1's. So on this
run the traffic reached HQ through the standby core, and it was
**HQ-CORE2's copy of SERVERS-PROTECT** that dropped it. That is the fix
from section 16 working: when the ACL existed on one core only, a failover
would have removed the protection silently. Here the second copy is doing
the filtering in its own right, and the proof is simply which router
bothered to answer.

Tests A1–A3 and A7 are in section 15.

### 12.12 SSH and management access

**What.** SSH (Secure Shell) is an encrypted remote login. Telnet, the
older alternative, sends everything including passwords in clear text.

**Why.** "Secure remote connectivity". An administrator must be able to
log in to a switch in Bafoussam from HQ without the password crossing the
network readable.

**Where.** All twelve devices we administer. Not the two ISP routers,
which are not ours, and not HQ-DMZ-SW, which has no IP address at all.

**How.** Four things together, and all four matter:

```
username admin privilege 15 secret BankAdmin2026   ! named account, hashed
ip domain-name bank.internal                       ! needed before the key
crypto key generate rsa                            ! 2048-bit key pair
ip ssh version 2
!
line vty 0 4
 transport input ssh          ! this is what actually disables Telnet
 login local                  ! use the named account
 access-class MGMT-ONLY in    ! and only from the management subnet
 exec-timeout 5 0
```

`transport input ssh` disables Telnet. `access-class` is defence in depth:
even a stolen password is useless from the wrong subnet, because the
connection is refused before any password is requested.

**Evidence.** The contrast is the proof:

![SSH from HQ-ADMIN succeeds](../../screenshots/12-ssh-admin-success.png)

**Figure 8 — from the management subnet.** HQ-ADMIN is 172.16.0.151 with
gateway 172.16.0.145, both inside the management block. `ssh -l admin
172.16.0.148` reaches HQ-ACC1: a `Password:` prompt appears, then the
warning banner, then the `HQ-ACC1#` prompt. `show privilege` returns
**level 15**, so the named account carries full rights without anyone
having typed a second `enable` password.

![SSH from a user PC is refused](../../screenshots/13-ssh-user-refused.png)

**Figure 9 — the identical command from a user PC.** HQ-PC01 is in VLAN
10. The command is character-for-character the same, and the answer is
`% Connection refused by remote host`.

HQ-ADMIN gets a password prompt; the user PC never does. That difference
is `access-class` acting **before** authentication — the switch decides
from the source address alone, so a stolen password would buy nothing from
the wrong subnet. Note also what Figure 9 shows just above the refusal:
the same PC had resolved `www.bank.internal` a moment earlier. It has
working DNS and working routing. It is not cut off from the network; it is
cut off from *managing* the network, which is exactly the line we wanted
to draw.

### 12.13 NTP and Syslog

**What.** NTP (Network Time Protocol) keeps clocks synchronised. Syslog
sends log messages to a central collector.

**Why.** When something goes wrong, the only way to reconstruct it is to
line up log entries from several devices. If each device has its own idea
of the time, the sequence cannot be established — and for a bank
investigating a possible fraud, that is the difference between an answer
and a shrug. Logs also need to survive a reboot and to live somewhere an
attacker who gets into a switch cannot erase them.

**Where.** All twelve managed devices, pointed at SRV-NET.

**How.**

```
service timestamps log datetime msec
ntp server 172.16.0.134
logging host 172.16.0.134
```

**Evidence, and why it convinced us.** Before the clocks synchronised, our
collector held this:

```
01:32:05  172.16.2.10   (DLA-R1)
04:17:07  172.16.2.5    (HQ-R2)
06:47:48  172.16.0.130  (HQ-CORE1)
```

Those events were seconds apart in reality. The devices disagreed by
**hours**. After NTP converged, every device reported
`Clock is synchronized, stratum 2, reference is 172.16.0.134` with offsets
of a few milliseconds — and the failover timeline in section 14 could be
correlated across four devices to the millisecond. We did not have to be
told why NTP matters; the broken version showed us.

**One exception, stated honestly.** HQ-DMZ-SW has no IP address by design,
and both NTP and Syslog are IP services. So the switch in the **most
exposed zone** of our network is the one switch whose logs stay local. We
accepted that to keep the DMZ switch unreachable from the network, but it
is a real cost and section 17 says what we would do instead.

## 13. How two PCs communicate

The techniques above are easier to believe when you follow one packet.
Here are four journeys, from the simplest to the longest.

### (a) Two HQ PCs in the same VLAN — switching only

HQ-PC01 (172.16.0.11) pings HQ-PC02 (172.16.0.8). Both are in VLAN 10 on
HQ-ACC1.

1. **Same subnet?** HQ-PC01 applies its mask, 255.255.255.128, to both
   addresses. Both are in 172.16.0.0/25, so the destination is local —
   **no router is involved at all**.
2. **ARP.** HQ-PC01 does not know HQ-PC02's MAC address, so it broadcasts
   "who has 172.16.0.8?". The switch floods this within VLAN 10 only.
3. **Switching.** HQ-PC02 replies; the switch learns both MAC addresses
   and from now on forwards frames only out the correct port.
4. **Spanning Tree** is silently involved: HQ-ACC1's second uplink is
   blocking, so the broadcast in step 2 did not loop back round through
   HQ-CORE2.

*Techniques used: VLANs, switching, Spanning Tree.* Note what is **not**
used: no routing, no gateway, no ACL. This is why test A3 (SRV-APP
reaching SRV-DB) passes trivially — they are in the same VLAN, so their
traffic never meets the ACL that is supposed to protect the database.
That is a real weakness, and section 17 says how we would fix it.

### (b) An HQ PC opens the banking application

HQ-PC01 opens `http://app.bank.internal`, hosted on SRV-APP
(172.16.0.132) in VLAN 20.

1. **DHCP** gave HQ-PC01 its address, its DNS server (172.16.0.134) and
   its gateway — **172.16.0.1**, the HSRP virtual address.
2. **DNS.** HQ-PC01 asks SRV-NET for `app.bank.internal` and gets
   172.16.0.132.
3. **Different subnet.** 172.16.0.132 is outside 172.16.0.0/25, so the PC
   sends the frame to its gateway's MAC address.
4. **HSRP.** That virtual address is answered by whichever core is
   active — normally HQ-CORE1. The PC neither knows nor cares which.
5. **Inter-VLAN routing.** HQ-CORE1 routes from its Vlan10 interface to
   its Vlan20 interface.
6. **The ACL.** On the way *out* of Vlan20, SERVERS-PROTECT checks the
   packet. It is TCP port 80 from 172.16.0.0/25 to 172.16.0.132 — rule 1
   permits it.
7. **Switching** delivers the frame to SRV-APP, and the reply comes back
   the same way.

*Techniques: DHCP, DNS, HSRP, inter-VLAN routing, ACLs, switching.*

**If the same PC pings instead of browsing, step 6 fails.** No rule
permits ICMP from a user subnet, so the invisible deny catches it and the
core returns "destination host unreachable". The page loads, the ping does
not — and that is the design working, not a fault.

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
   that arrives on sub-interface G0/1.10 (router-on-a-stick).
4. **Routing.** DLA-R1 looks up 172.16.0.132 and finds a route learned by
   **OSPF**, pointing out Tunnel1 (or Tunnel2 — both are valid, equal-cost
   paths to HQ).
5. **GRE.** The packet enters the tunnel and is wrapped in a new IP header
   addressed 203.0.113.10 → 203.0.113.2, public to public.
6. **IPsec.** The crypto ACL matches GRE between those two addresses, so
   the whole GRE packet is encrypted with ESP. On the provider's network
   only the two public addresses are visible — everything else is
   ciphertext. Figures 3 and 4 show what this step prevents.
7. **Across the ISP.** ISP-A forwards it as an ordinary packet. It cannot
   read the contents and does not need to.
8. **Decryption at HQ.** HQ-R1 finds the matching security association,
   decrypts, strips the GRE header, and the original packet reappears
   addressed 172.16.1.7 → 172.16.0.132.
9. **Into the core.** HQ-R1 routes to HQ-CORE1, which routes into VLAN 20.
10. **The ACL,** again on the way out of Vlan20: TCP port 80 from
    172.16.1.0/26 — rule 1 permits Douala explicitly.
11. **The reply** retraces every step: ACL, routing, GRE, encryption,
    ISP, decryption, routing, and finally the VLAN 10 sub-interface back
    to the PC.

*Techniques: DHCP, DNS, router-on-a-stick, OSPF, GRE, IPsec, ACLs.*

![DLA-PC01 browsing the banking application](../../screenshots/08-douala-browser-app.png)

**Figure 10 — every step above, in one window.** DLA-PC01 asked for
`http://app.bank.internal` by name and the page came back. For that to
happen, all eleven steps had to work: DHCP gave the PC its address, DNS at
HQ resolved the name to 172.16.0.132, OSPF provided the route, GRE carried
the packet, IPsec encrypted it, the ISP forwarded it blind, HQ decrypted
it and the ACL let TCP port 80 through. A page that loads is not much to
look at, but nothing less than the whole chain produces it.

### (d) An email from Douala to HQ

Short, because it reuses most of (c) — but the shape is different in a way
worth noticing.

1. DLA-PC01's mail client is configured with the **name**
   `mail.bank.internal`, so it first asks **DNS**, which returns
   172.16.0.135.
2. It opens an **SMTP** session (TCP port 25) to SRV-MAIL and hands over
   the message. The packet travels exactly as in (c): gateway, OSPF,
   **GRE, IPsec**, ISP, decryption, core.
3. **The ACL** permits it: `permit tcp 172.16.1.0 0.0.0.63 host
   172.16.0.135 eq 25`.
4. The message now sits in hq.user's mailbox **on the server**.
5. Later, HQ-PC01 opens a **POP3** session (TCP port 110) to the same
   server and collects it — a separate journey, inside HQ only, through
   HQ-CORE1's Vlan20 interface and its copy of the ACL.

**The point:** DLA-PC01 never talks to HQ-PC01. Both talk to SRV-MAIL.
That is why one pair of rules, to one host, covers the whole bank's email,
and why the counters in test S5 show Douala's rule incrementing on one
core and HQ's on the other.

![An email sent from Douala and collected at HQ](../../screenshots/14-email-douala-to-hq.png)

**Figure 11 — both halves of the journey, side by side.** On the left,
DLA-PC01 sends to `hq.user@bank.internal`. Its status line shows the DNS
step first — *"Resolving name: mail.bank.internal by querying to DNS
Server: 172.16.0.134"*, answered with 172.16.0.135 — and then *"Send
Success."* On the right, HQ-PC01 runs the same name lookup and then
*"Receive Mail Success."*, and the message appears in its inbox: from
`dla.user@bank.internal`, subject *Test from Douala Branch*.

This is the figure that shows the shape described above. The left window
is an SMTP conversation with the server; the right window is a POP3
conversation with the same server, made later and from a different site.
The two PCs never exchange a packet. The received timestamp —
`Tue Dec 1 2026 18:12:05` — is also quiet evidence that the NTP work in
section 12.13 took: the clock is a real synchronised time, not the 1993
default the devices boot with.

## 14. Meeting the requirements

### 14.1 Secure communication between sites

**Design.** Four GRE-over-IPsec tunnels, each branch to both HQ routers,
with AES-256 encryption, SHA authentication and Diffie-Hellman group 5.
GRE carries our private addresses and our routing protocol; IPsec makes
the result unreadable.

**Demonstration.** The honest comparison is Figures 3 and 4 against
Figure 5 — the same tunnel, before and after. Before: outer IP, GRE
header, inner IP and the OSPF hello, all readable. After: the router
cannot reach the hello until ESP has decrypted the packet for it.

**Measured failover (test V4).** Shutting HQ-R1's internet link, twice:

| | Run 1 | Run 2 |
|---|---|---|
| Branch detects the loss | **+30.6 s** | **+34.6 s** |
| Adjacency back to FULL after restore | **+10.0 s** | **+10.0 s** |

**Why ~30 s and not instant.** A GRE tunnel does **not** notice its far
end has gone, because the router still has a route to the tunnel
destination through its default route. The failure is only detected when
OSPF's dead timer expires — 40 seconds, less whatever had already elapsed
since the last hello, which is why we measured 30–35. We tried to make it
faster with tunnel keepalives; Packet Tracer rejects them. So this number
is a property of the design, and we can explain it rather than apologise
for it.

**An unplanned test.** Mid-project we had to power off ISP-A to install a
module. That cut Douala off completely and took one of Bafoussam's tunnels
down. On power-up, all four adjacencies returned and **both branches'
IPsec associations renegotiated themselves** with no intervention. A
provider outage we did not plan tested the design better than one we
would have designed.

### 14.2 Access to the central banking services

**Design.** All servers in one HQ subnet, reachable from every site
through the tunnels, with the ACL limiting each site to the services it
needs. The HQ services are:

| Service | Server | Notes |
|---|---|---|
| **Web** — public site | SRV-WEB, 172.16.0.180, in the DMZ | Published to the internet by port forwarding |
| **Web** — banking application | SRV-APP, 172.16.0.132 | Internal only; stands in for the real application |
| **Database** | SRV-DB, 172.16.0.133 | Packet Tracer has no database service, so this is a host at a known address with **every service off**. Its isolation is proved by tests A2 and A3, not asserted |
| **Email** | SRV-MAIL, 172.16.0.135 | SMTP and POP3 for the whole bank |
| **Network services** | SRV-NET, 172.16.0.134 | DHCP, DNS, NTP, Syslog |

"Main servers" in the brief we read as the application server plus the
network services server — the two that the business and the network
respectively cannot run without.

**Demonstration.** Test S1: `http://app.bank.internal` loads from HQ,
Douala and Bafoussam. Test S5: mail sent from Douala arrives at HQ and the
reply comes back.

### 14.3 Automatic IP addressing

**Design.** A server pool for HQ reached through a relay, and local router
pools at the branches so a WAN failure cannot stop addressing.

**Demonstration.** Tests D1–D3. Every PC received an address in its
planned range with the correct mask, and HQ PCs received **172.16.0.1** as
their gateway — the virtual address, which is the part that matters.

![ipconfig /all on HQ-PC01](../../screenshots/06-dhcp-ipconfig-hq-pc01.png)

**Figure 12 — four numbers, none of them typed in.** HQ-PC01 received
172.16.0.11 with mask 255.255.255.128, which is the `/25` from our plan;
DHCP server and DNS server both 172.16.0.134, which is SRV-NET; and
default gateway **172.16.0.1**. That last one is the point of the figure.
172.16.0.1 is not the address of either core switch — it is the HSRP
virtual address. The PC has been handed a gateway that survives a switch
failing, and it will never know which core is actually answering for it.
The request also crossed a router to get here, via `ip helper-address`,
since the server is in VLAN 20 and the PC is in VLAN 10.

![nslookup resolving www.bank.internal](../../screenshots/07-dns-nslookup.png)

**Figure 13 — the private answer.** `nslookup www.bank.internal` asks
172.16.0.134 and gets back **172.16.0.180**, SRV-WEB's address in the DMZ.
An internal client is told the private address and reaches the web server
directly through the core. Figure 6 showed the same server being reached
from outside as 203.0.113.2. One name, two answers depending on who is
asking — that is the split-horizon arrangement in section 12.4, and it is
what lets internal users avoid bouncing out to the edge router and back
just to read their own website.

### 14.4 Secure remote connectivity

**Design.** SSH version 2 with 2048-bit keys, named accounts, Telnet
disabled, and `access-class` limiting sessions to the management subnet.

**Demonstration.** Test A5, where the contrast is the evidence: from
HQ-ADMIN the login succeeds and shows the banner; from a user PC it is
**refused with no password prompt at all**, because the source check
happens before authentication.

**What is not built.** The teleworker VPN is designed and its address pool
is reserved (172.16.0.160/28, already permitted to the banking application
in the ACL), but we did not build it. We say so plainly rather than let
"secure remote connectivity" imply more than we delivered.

### 14.5 Redundancy at HQ

This requirement got the most attention, because it is the one with
measurable answers.

**Design.** Two edge routers on two providers; two core switches sharing
every gateway with HSRP; every access switch cabled to both cores; two
links between the cores; and two tunnels from each branch.

**Redundancy here is two cooperating layers, not one.** It is worth
separating them before looking at the measurement, because they solve
different problems and work at different speeds.

*A spare path, provided by Spanning Tree.* Every access switch is cabled
to both cores, but only one uplink forwards — the other is held blocked,
and those are the amber ports in Figure 1. If the forwarding uplink dies,
the blocked one has to take over. This is about **reaching the core at
all**.

*A spare gateway, provided by HSRP.* The two cores share one virtual
address, and PCs point at it. If the core that currently owns the address
dies, the other claims it. This is about **having something to send to**
once you get there.

Neither is sufficient alone. A spare path to a core with no gateway is
useless, and a spare gateway you cannot reach is equally useless. The
failover below needed both.

**Demonstration 1 — gateway failover (tests F2 and F2b).** We shut every
port on HQ-CORE1 while a continuous ping ran from HQ-ADMIN to a server on
the *other* core, and counted lost replies.

![Continuous ping during the core failure](../../screenshots/05-f2b-hq-admin-continuous-ping-core1-failure.png)

**Figure 14 — six replies lost, then steady.** Two independent measurements
agree:

| Method | Result |
|---|---|
| Lost replies on the continuous ping | **6** (about 6–7 seconds) |
| HSRP state change in the logs | **+7.0 s** (`Vlan99 Standby -> Active`) |

The log figure is the precise one — a timed-out ping line can last longer
than the one-second send interval, so a lost-reply count is a **lower
bound**, not a stopwatch. The two agree within a second, which is what
makes the pair convincing. The same +7.0 s appeared in an earlier run on a
different day.

**What had to happen in those seven seconds — and why the number is
suspiciously good.** We first explained this figure by saying the access
switches' blocked uplinks never had to move, so only HSRP's timers
mattered. **That explanation was wrong**, and the switch's own log says
so. HQ-ADMIN reaches the network through HQ-ACC1, whose **root port** for
VLAN 99 is `Gi0/1`, the uplink to HQ-CORE1 — the very switch being failed.
Its other uplink, `Gi0/2` to HQ-CORE2, sits as the **alternate port in
Blocking**. HQ-ACC1 logged `GigabitEthernet0/1, changed state to down` at
`18:05:16`, the exact instant the test began, and `changed state to up`
again at `18:06:40` when the switch was restored. The root port did not
survive the test. The alternate had to take over, and test H5 observed
precisely that transition.

So both layers acted: `Gi0/2` became the forwarding root port, and
HQ-CORE2 took the virtual address. The honest problem is the timing. We
run **classic PVST+** (`show spanning-tree` reports `protocol ieee`, with
`Forward Delay 15 sec`), under which a port moving to forwarding should
spend 15 seconds listening and 15 learning — about **30 seconds**, not
seven. Packet Tracer moved it far faster than its own advertised timers
predict.

We therefore report the ~7 s as **observed**, and decline to present it as
what our design would achieve on real equipment. On real classic-PVST+
switches this failover should cost **30 seconds or more**, dominated by
spanning-tree forward delay rather than by HSRP. The protocol that
genuinely converges in a few seconds is **Rapid PVST+**, which proposes
and agrees a transition instead of waiting out timers — and which is
exactly the thing that would not converge in our Packet Tracer build
(section 16), forcing us back to the classic version. The uncomfortable
summary is that the simulator gave us the number Rapid PVST+ would have
earned, using a protocol that should not have produced it.

**Restoring the switch cost nothing at all** — no lost replies, only two
slower ones. Failing over costs seven seconds; failing back costs nothing,
because either core can reach the server and only the ownership of the
virtual address changes.

**Demonstration 2 — tracking (tests H6 and H7).** Shutting a core's uplink
dropped its HSRP priority from 105 to 95, the other core took over, and
the first reclaimed the role when the link returned. The same mechanism on
the edge routers moves the DMZ gateway from HQ-R1 to HQ-R2 in **under
three seconds**.

**One link failure, two failovers, at very different speeds.** Shutting
HQ-R1's internet link moves the DMZ gateway in ~2 s (HSRP) while the
branches take ~30 s to notice (OSPF dead timer). Same event, two
mechanisms, two orders of magnitude.

**What the redundancy does not cover — found by our own test.** Our first
version of the core-failure test pinged SRV-APP, which is cabled to
HQ-CORE1 — the very switch being failed. So we measured how long the
server was unplugged, not how long failover took. Re-run against a server
on the other core, it gave the real figure. The flawed test exposed a real
weakness: **HSRP protects the gateway, not the server's cable.** Losing
HQ-CORE1 takes SRV-APP and SRV-DB with it regardless of how good the
gateway redundancy is. Packet Tracer's servers have one network card, so
we could not fix it here; section 17 says what we would do.

### 14.6 Do we have internet access?

Yes, and it is worth being precise about what that means here.

**Outbound.** Every site reaches the internet through its own edge router
using PAT. The branches browse through **their own** provider link rather
than being carried to HQ first — only bank-to-bank traffic goes through
the tunnels. Each router has a default route to its ISP.

**Inbound.** Only the website is reachable from outside, and only on ports
80 and 443, through the port forwarding in section 12.10.

**What "the internet" is in our build.** Packet Tracer has no real
internet. ISP-A and ISP-B are two routers simulating providers, and
**INTERNET-PC (198.51.100.10)** stands in for "somewhere outside". That is
honest rather than ideal: we can prove translation works and that private
addresses are unreachable from outside, but we cannot prove anything about
real internet behaviour.

**Evidence (test N3).** A staff PC at HQ and one at Douala each ping
INTERNET-PC successfully, and the translation tables on HQ-R1 and DLA-R1
show their private addresses mapped to the routers' public addresses on
different ports. Test N2 shows the reverse is blocked: from INTERNET-PC,
every private address is unreachable.

**What a real bank would add.** Unfiltered staff browsing is not something
a bank would allow. A proxy or a stateful firewall would control which
sites are reachable and inspect what returns. Our ACLs cannot do this —
they are stateless, and section 17 explains why that matters.

## 15. Testing

### Approach

Three rules shaped our testing:

1. **Write the expected result first.** Before running a test we wrote
   down what should happen. This is what caught two tests that were not
   testing what we assumed.
2. **Test negatives as well as positives.** "The application loads" is
   half the story; "the database does not" is the other half. A security
   control that is never tested against the thing it should block has not
   been tested.
3. **Test failures, not just the happy path.** Redundancy that has never
   been made to fail is a claim, not a feature.

### Key results

| ID | Test | Expected | Result |
|---|---|---|---|
| W1 | Trunks carry the right VLANs, native 999 | as designed | Pass |
| R1 | OSPF adjacencies over all four tunnels | all FULL | Pass |
| D1 | HQ PC gets DHCP address | /25, gateway **172.16.0.1** | Pass |
| D2/D3 | Branch PCs get DHCP from their own router | correct range and mask | Pass |
| S1 | Application reachable by name from all three sites | page loads | Pass |
| S2 | `www.bank.internal` resolves internally | **private** address .180 | Pass |
| S4 | Clocks synchronised | stratum 2, offsets in ms | Pass |
| S5 | Email between sites, ACL permits 25/110 only | delivered both ways; counters increment | Pass |
| V3b | Real user traffic is encrypted | `ESP encrypts` in the decision log | Pass |
| A1 | Branch PC: ping blocked, browser works | ping fails, page loads | Pass |
| A2 | Users cannot reach the database | blocked | Pass |
| A4 | Admin PC *can* ping the servers | succeeds | Pass |
| A5 | SSH from admin only | admin in; user refused, no prompt | Pass |
| A7 | DMZ cannot reach the internal network | blocked | Pass |
| N1 | Public website reachable from outside | loads via 203.0.113.2 | Pass |
| N2 | Private addresses unreachable from outside | all fail | Pass |
| F2b | Core failure: gateway failover | ~7 s, PC keeps working | Pass |
| V4 | Tunnel failover | ~30–35 s (dead timer) | Pass |

The full plan, with every test's expected and actual result, is in
`docs/04-test-plan.md`.

### Three results that prove less than they appear to

We record these because overstating evidence would be worse than having
less of it.

- **A2's browse half.** The database server runs no web service at all, so
  browsing to it would fail with or without the ACL. The **ping** half is
  the meaningful evidence.
- **A6 (Telnet disabled).** Telnet to a hardened device is accepted at the
  TCP level and then dropped — which looked identical *before* hardening,
  when no password was set. Only the **pair** of results, Telnet dropped
  and SSH succeeding, shows the setting is doing the work.
- **Lost-ping counts.** These are lower bounds, for the reason in section
  14.5. Where we quote a duration, the log timestamp is the figure we
  trust.

## 16. Problems encountered

### The IPsec licence could not be enabled from our workflow

**Problem.** Every crypto command was rejected on the routers.
**How we found it.** The commands appeared to succeed but nothing appeared
in the configuration, and `show version` still listed security as disabled.
**Fix.** The securityk9 licence requires accepting an agreement
interactively. We enabled it by hand in the Packet Tracer interface on all
four routers and reloaded.
**Lesson.** A command that returns no error has not necessarily been
applied. Read the configuration back.

### Rapid Spanning Tree would not converge

**Problem.** The two links between the cores formed a loop.
**How we found it.** Ports that should have been blocking were forwarding
for one VLAN, and traffic between the cores died.
**Fix.** We first blamed EtherChannel and spent time testing combinations
of it. The real cause was the Spanning Tree variant. Switching every
switch to classic PVST+ fixed it.
**Lesson.** We changed two things at once and then could not tell which
had helped. Testing a matrix of combinations is what eventually isolated
it — and the answer was the one we had not suspected.

### VLAN 999 does not converge in Packet Tracer

**Problem.** For the native VLAN only, two ports forward that should
block — a loop.
**How we found it.** A port in the topology view showed amber where we
expected green.
**Fix.** The standard fix is to remove the native VLAN from the trunks. We
tried it; in this simulator it fixed VLAN 999 and **broke VLANs 10 and
20**, so we reverted.
**Lesson.** We accepted and documented it instead. The residual risk is
theoretical here: no host and no access port is in VLAN 999, so nothing
can inject traffic into the loop. In a real network we would prune the
native VLAN, and we say so rather than claiming our workaround is best
practice.

### The VPN tunnels died, but only after a restart

**Problem.** The tunnels worked when configured, then every adjacency was
down after reopening the file.
**How we found it.** Nothing in the configuration had changed, which was
the clue.
**Fix.** `passive-interface default` stops a router sending routing
messages on interfaces added later — but only when the configuration is
**replayed** from storage, where the routing section is read before the
tunnels exist. Typed live, the tunnels escaped it. We replaced the blanket
setting with an explicit list of interfaces.
**Lesson.** A configuration can behave differently depending on the order
it was applied in. A live test cannot catch that; only a restart can.

### The website is reachable on one public address but not the other

**Problem.** `http://203.0.113.2` loads; `http://203.0.113.6` does not.
**How we found it.** We predicted it before testing, which is the only
reason we recognised it as correct.
**Fix.** None — it is the design. The web server has one default gateway,
held by HQ-R1. A session arriving via HQ-R2 leaves via HQ-R1, so the
translation does not match and the connection fails. We publish only
203.0.113.2 as the website address; the second address becomes usable when
HQ-R1 fails and HQ-R2 takes over the DMZ gateway.
**Lesson.** Asymmetric routing breaks address translation. This was
predicted during the design and then confirmed, which is the most
satisfying kind of result.

### The encrypted tunnels stopped, with nothing in the configuration wrong

**Problem.** Late in the project, both tunnels on one HQ router stopped
carrying traffic. The configuration was unchanged and the tunnels showed
as up.

**How we found it.** The routing protocol had lost its neighbours over
those two tunnels, while the other HQ router's tunnels were fine.

**The cause.** IPsec negotiates in two phases, and they have separate
lifetimes. Phase 1 — the management channel — still looked perfectly
healthy. Phase 2, the keys that actually protect data, had reached the end
of its one-hour lifetime and had **not** been renegotiated:

```
current outbound spi: 0x0(0)
  inbound esp sas:      (empty)
  outbound esp sas:     (empty)
```

The same lifetime expired on the other HQ router's tunnels at the same
time and *those* rebuilt themselves normally. Same configuration, opposite
outcome, which is why we record this as simulator behaviour rather than a
mistake in our design.

**Why it was awkward to fix.** Normally the next packet across the tunnel
triggers a fresh negotiation. It did not here, because both routers still
believed their phase-1 channel was usable. On real equipment one command,
`clear crypto sa`, resets it — Packet Tracer has no `clear crypto` command
of any kind, in any form we could find. Restarting the tunnel interfaces
did not help either, because that leaves the stale phase-1 association
untouched.

**What actually fixed it.** Reloading the affected router. Saving the
configuration and restarting it forces both phases to be negotiated from
nothing, and the tunnels came back on their own during boot: two fresh
security associations with new keys, counters climbing immediately, and
all three routing adjacencies back without any further intervention. It is
a blunt fix and on production equipment it would be the wrong one — a
reload to clear one stale key would take every service on that router down
with it. In a simulator with no `clear` command available it was the only
lever left.

**What we still cannot explain.** Both HQ routers have exactly the same
configuration and exactly the same number of peers, and the same lifetime
expired on both at the same time. One rebuilt itself and one did not. We
looked for a difference and did not find one, so we record the trigger
(the phase-2 lifetime running out) and the fix (a reload) as things we
established, and the asymmetry as something we observed but cannot
account for. It would be easy to invent a tidier explanation here; it
would not be an honest one.

**Lesson.** A security association is state, not configuration, and state
can be wrong while the configuration is right. We had been checking
`show crypto isakmp sa` as our health check and it said `ACTIVE` the whole
time — it was the phase-2 view, `show crypto ipsec sa`, that showed the
empty association list. We now treat climbing `encaps`/`decaps` counters
as the real evidence that a tunnel is working, not the phase-1 state.

**What saved us.** Nothing actually stopped. Both branches kept reaching
HQ through their second tunnels to the other edge router for the whole
period — the application kept loading and the email test ran over exactly
that path. It is the third time in this project that the redundancy
absorbed a failure we had not planned, and the only one where the failure
was inside the security layer itself.

### Two security controls that were present but incomplete

These are the findings we would most want a reader to notice, because in
both cases **every test passed**.

**The first.** We applied the server-protection ACL to HQ-CORE1 and tested
it there. It worked. But HQ-CORE2 had no copy — so the protection lasted
exactly as long as HQ-CORE1 stayed active, and the first failover would
have removed it silently. We found it by asking "what happens when the
other core is active?", forced the failover, and re-ran the test.

**The second.** At the very end, reading the saved configurations, we
found that the management access rule was on VTY lines 0–4 but not 5–15 on
the four routers. Sessions are allocated lowest-first, so anyone who
opened five sessions would have landed on line 5 with **no source
restriction at all**. Our own SSH test passed throughout, because it only
ever used line 0.

**Lesson, and it is the one we would underline.** Testing proves a control
works *where you tested it*. Only reading the configuration proves it is
**complete**. Both gaps were invisible to a passing test.

## 17. Limitations and future improvements

In the order we would tackle them.

**Port security and parked ports.** Designed but not built. Unused ports
should sit in an unused VLAN and be shut down, and active ports should
accept one MAC address each. An unused live port is an open door: anyone
who can reach the switch physically is on the network.

**Dual-homed servers.** Our test exposed this. Each server has one cable
to one switch, so a core failure takes its servers with it regardless of
HSRP. The fix is two network cards per server, bonded, one to each core.
Packet Tracer's servers have one card, so we could not build it. Splitting
the application and database across the two cores would **not** help,
since the service needs both.

**Console login.** Our security plan specifies a password on the console
port as well. We did not apply it, because the console was how we reached
every device during the build and a mistake there would have locked us out
of all twelve at once. On real equipment, with physical access as a
fallback, it should be applied.

**A stateful firewall at the edge.** Our ACLs are **stateless**: they
judge each packet alone and cannot tell a reply from an unsolicited
packet. That is why the DMZ rule has to permit traffic *from* port 80
back in — a crude approximation of "this is a reply". A stateful firewall
tracks connections and would remove that compromise, and would also let
the bank control staff browsing (section 14.6).

**Multi-area OSPF with summarisation.** One area is correct at this size.
At four or five times the size, we would put each site in its own area
with HQ as area 0, so instability at one branch stays local — and we would
advertise each site as the single summary route we already calculated in
Part I section 4. Those summaries were designed for exactly this.

**A separate VLAN for the database.** SRV-APP and SRV-DB share VLAN 20, so
traffic between them is switched and never meets an ACL — which is why
test A3 passes trivially. Putting the database in its own VLAN would force
that traffic through a router where it could be filtered, turning the
isolation from a convention into something enforced.

**The teleworker VPN.** Designed, with its address pool reserved and
already permitted to the banking application, but not built. If it is
built, the pool will also need SMTP and POP3 permissions to the mail
server, mirroring its existing permission to the application — otherwise
remote staff would reach the banking app but not their email.

**Central authentication.** We use named local accounts on twelve devices,
which means twelve places to change a password. RADIUS or TACACS+ would
centralise that and record which administrator ran which command.

## 18. Key takeaways

**Subnetting is not a separate exercise.** The same numbers we calculated
in Part I came back as wildcard masks in every access list and as DHCP
ranges in every pool. A mistake in the plan would have spread into the
security configuration without ever looking like an addressing error.

**The growth allowance paid for itself.** We added 20% to every subnet as
a rule, slightly grudgingly. Then we realised we had missed the email
server — and it fitted as the fourth server in a subnet sized for four,
with nothing to redo.

**Redundancy has to be measured, not claimed.** "We have two cores" means
nothing until you switch one off and count. Doing so gave us seven
seconds, and it also showed us that our redundancy did not protect the
servers' own cables — something we would never have found by reading our
own design.

**Write down what you expect before you test.** Twice, this is what
revealed that a test was not testing what we thought. It is uncomfortable
to find out that a result you were pleased with proves less than you
assumed, but much better than finding out later.

**A passing test is not proof that a control is complete.** Both of our
late security findings were invisible to tests that passed. Reading the
configuration found them.

**Order matters more than we expected.** In an access list, moving one
line changes who can reach the bank. In a configuration file, the order
things are applied in changed whether the tunnels worked after a restart.

**Simulators have edges, and saying so is part of the work.** Packet
Tracer could not give us a database, tunnel keepalives, or a way to reset
an IPsec association. Each time, the honest answer was to record the limit
and the workaround rather than quietly design around it and hope nobody
asked.

---

# Appendices

## Appendix A — Devices and ports

| Device | Model | Key interfaces | Role |
|---|---|---|---|
| HQ-R1 | 2911 | G0/0 → ISP-A, G0/1 → HQ-CORE1, G0/2 → DMZ, Tunnel1/2 | HQ edge router, primary |
| HQ-R2 | 2911 | G0/0 → ISP-B, G0/1 → HQ-CORE2, G0/2 → DMZ, Tunnel1/2 | HQ edge router, secondary |
| HQ-CORE1 | 3560-24PS | Fa0/1-3 → access, Fa0/10-11 → servers, Fa0/23-24 → CORE2, G0/1 → HQ-R1 | Core switch, STP root, HSRP active |
| HQ-CORE2 | 3560-24PS | Fa0/1-3 → access, Fa0/10-11 → servers, Fa0/23-24 → CORE1, G0/1 → HQ-R2 | Core switch, standby |
| HQ-ACC1 | 2960-24TT | Fa0/1-20 users, Fa0/21 HQ-ADMIN, G0/1-2 uplinks | HQ access |
| HQ-ACC2, HQ-ACC3 | 2960-24TT | Fa0/1-20 users, G0/1-2 uplinks | HQ access |
| HQ-DMZ-SW | 2960-24TT | Fa0/1-2 → routers, Fa0/10 → SRV-WEB | DMZ switch, no IP address |
| DLA-R1 | 2911 | G0/0 → ISP-A, G0/1 trunk, Tunnel1/2 | Douala router |
| DLA-SW1, DLA-SW2 | 2960-24TT | Fa0/1-15 users, G0/1-2 | Douala access |
| BAF-R1 | 2911 | G0/0 → ISP-B, G0/1 trunk, Tunnel1/2 | Bafoussam router |
| BAF-SW1 | 2960-24TT | Fa0/1-20 users, G0/1 | Bafoussam access |
| SRV-APP / SRV-DB | Server-PT | → HQ-CORE1 Fa0/10, Fa0/11 | Application, database |
| SRV-NET / SRV-MAIL | Server-PT | → HQ-CORE2 Fa0/10, Fa0/11 | Network services, email |
| SRV-WEB | Server-PT | → HQ-DMZ-SW Fa0/10 | Public website |
| HQ-ADMIN | PC-PT | → HQ-ACC1 Fa0/21, VLAN 99 | Administrator workstation |
| ISP-A, ISP-B | 2911 | — | Simulated providers (not ours to configure) |
| INTERNET-PC | PC-PT | → ISP-A | Stands in for a host on the internet |

## Appendix B — Abbreviations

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

## Appendix C — The submission folder

| Item | What it contains |
|---|---|
| `REPORT.md` / `REPORT.docx` | This report |
| `final.pkt` | The finished Packet Tracer network |
| `configs/` | The configuration of every device, as read back from the equipment |
| `screenshots/` | The figures used above |
| `docs/` | The full design documents: requirements, addressing plan, design decisions, build log, test plan, topology, interface addressing, services plan and security plan |

The configurations are written so they can be pasted back into a device.
The test plan records every test's expected result alongside what actually
happened, including the ones that proved less than they appeared to.
