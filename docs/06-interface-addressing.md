# Interface addressing

Every interface that carries an IP address, written down before it is typed
into a device. This file and docs/01-addressing-plan.md are the only sources
of addresses for the build (CLAUDE.md rule 2).

> ✅ **This file and docs/01-addressing-plan.md agree.** Five conflicts were
> found when this file was first written and are now resolved — docs/01 was
> the stale one. The history is in section 8 and in docs/01 section 9.

> ⚠ **Packet Tracer will auto-fill 255.255.0.0 for any 172.16 address**,
> because 172.16 is "class B" under the old classful rules. Every mask in this
> file must be typed in by hand over the top of what PT suggests. See the traps
> section in docs/03-implementation-log.md.

---

## 1. Static or DHCP — who gets which

The rule I used: **anything that other devices have to find gets a fixed
address; anything that only starts conversations can be given one
automatically.**

| Gets a static address | Why |
|---|---|
| Router and switch interfaces | They are the gateways. A gateway that changed address would break every host pointing at it. |
| HSRP virtual IPs | The whole point is that the address never changes, even when the active router does. |
| Servers (SRV-APP, SRV-DB, SRV-NET, SRV-WEB) | Clients and DNS records point at them by address. A database server that moved would break the banking application. |
| Switch management SVIs | I need to be able to SSH to a known address, especially when something is broken. |
| HQ-ADMIN, the administrator workstation | it is the only source the MGMT-ONLY ACL permits, so its address has to be predictable and inside 172.16.0.144/28. |
| Tunnel and loopback interfaces | They are referenced by the other end of the tunnel and by the routing protocol. |

| Gets DHCP | Why |
|---|---|
| User PCs | There are 110 of them. Typing addresses by hand would be slow, error-prone and impossible to maintain, and a PC does not need a predictable address because nothing connects *to* it. |

This is also the requirement "automatic IP allocation" being met: it applies to
the user population, not to infrastructure.

## 2. The "first 5 usable reserved" rule

In every user VLAN I leave the **first five usable addresses** out of the DHCP
pool, and start the pool at the sixth.

The first few are already taken by the gateway — and at HQ by three addresses,
because HSRP needs a virtual IP plus a real address on each core switch. The
rest are a deliberate reserve for things that turn up later and need to be
fixed rather than dynamic: a network printer, a time clock, a spare switch, a
test machine. Without a reserve, the only free addresses would be inside the
DHCP range, and handing out a static address from inside a DHCP pool is how you
get two devices with the same IP a month later.

Five is a round number that is big enough to be useful and small enough not to
waste a subnet. Applied consistently:

| VLAN | Gateway | Reserved | DHCP pool starts |
|---|---|---|---|
| HQ users 172.16.0.0/25 | .1 (HSRP VIP) | .2, .3 (cores), .4, .5 | .6 |
| Douala users 172.16.1.0/26 | .1 (router) | .2–.5 | .6 |
| Bafoussam users 172.16.1.128/27 | .129 (router) | .130–.133 | .134 |

### Does each pool actually hold enough?

The number that matters is not how many PCs exist today, but how many devices
could physically be plugged in, because every one of them will ask for an
address.

| Site | Pool | Addresses in pool | Access ports available | Fits? |
|---|---|---|---|---|
| HQ | .6–.126 | 121 | 3 switches × 24 = 72 | yes, comfortably |
| Douala | .6–.62 | 57 | 2 switches × 24 = 48 | yes |
| Bafoussam | .134–.158 | **25** | 1 switch × 24 = **24** | **yes, by one** |

Bafoussam is the one to watch. The /27 gives 30 usable addresses, the gateway
and the reserve take 5, leaving 25 for DHCP — and BAF-SW1 has 24 access ports,
so in the worst case 24 devices ask for an address at once. 25 ≥ 24, so it
fits, with exactly one address to spare.

That is tight, and it is tight *because the /27 was the right size*. Sizing it
by the 20 PCs we have today (21 addresses needed, /27 gives 30) looked roomy,
but once the reserve is taken out the margin is almost gone. If Bafoussam ever
adds a second switch, the subnet has to grow to a /26 — it cannot absorb it.
Worth saying out loud in the report rather than discovering it later.

## 3. Why the layer-2 switches need a VLAN 99 SVI and a default gateway

HQ-ACC1–3, DLA-SW1, DLA-SW2 and BAF-SW1 are plain layer-2 switches. They
forward frames perfectly well with no IP address at all — switching happens at
layer 2 and does not need one.

The address is for **managing** the switch, not for moving traffic. Without it
there is no way to SSH in: I would have to be physically in front of the device
with a console cable every time. So each switch gets one **SVI** (Switched
Virtual Interface) — a virtual interface representing a VLAN — in VLAN 99, the
management VLAN, holding the switch's management address.

They also need a **default gateway**, and this is the part that is easy to miss.
The SVI only lets the switch talk to devices *inside* VLAN 99. If I SSH from a
PC in a different subnet, the switch receives the packets fine but has no idea
how to send the replies back, because a layer-2 switch has no routing table. A
default gateway (`ip default-gateway`) tells it "anything not on my own subnet,
send to here".

The core switches are different. HQ-CORE1 and HQ-CORE2 are **multilayer**
switches doing the inter-VLAN routing, so they have a real routing table and
already know how to reach every subnet. They do not get a default gateway —
`ip default-gateway` is for devices that cannot route, and setting it on a
switch that *can* route does nothing useful.

## 4. How a tunnel is addressed

A tunnel interface confused me at first, because it has two completely
different sets of addresses doing two different jobs.

- The **tunnel source and destination** are the *public* addresses of the two
  routers (the 203.0.113.x addresses on G0/0). These say where the encrypted
  packets are actually sent across the internet. They are the outside of the
  envelope.
- The **tunnel's own IP address** is a *private* address from our own
  172.16.2.x infrastructure block, on a /30 shared with the other end. This is
  the address the tunnel interface answers on, and it is what the routing
  protocol uses to form a neighbour relationship and what a traceroute inside
  the tunnel would show. It is the inside of the envelope.

So a packet from a Douala PC to an HQ server goes: original private packet →
wrapped by GRE with the tunnel /30 addresses → encrypted by IPsec → wrapped
again with the public 203.0.113.x addresses → out to the ISP. The ISP only ever
sees the public outer addresses and has no idea our private network exists.

Each branch gets **two** tunnels, one to HQ-R1 and one to HQ-R2, so losing one
HQ edge router does not cut the branch off. That is four tunnels in total and
four /30s out of the infrastructure block.

---

## 5. HQ Yaoundé

### VLAN 10 — Users (172.16.0.0/25)

| Device | Interface | VLAN | IP | Mask | Gateway | Notes |
|---|---|---|---|---|---|---|
| HSRP virtual | — | 10 | 172.16.0.1 | 255.255.255.128 (/25) | — | VIP, group gateway for all HQ user PCs |
| HQ-CORE1 | SVI Vlan10 | 10 | 172.16.0.2 | 255.255.255.128 | — | HSRP active (intended) |
| HQ-CORE2 | SVI Vlan10 | 10 | 172.16.0.3 | 255.255.255.128 | — | HSRP standby |
| — | — | 10 | 172.16.0.4 – .5 | — | — | reserved for future static devices |
| HQ PCs | Fa0 | 10 | DHCP 172.16.0.6 – .126 | 255.255.255.128 | 172.16.0.1 | 121 addresses; served by SRV-NET |

### VLAN 20 — Servers (172.16.0.128/28)

| Device | Interface | VLAN | IP | Mask | Gateway | Notes |
|---|---|---|---|---|---|---|
| HSRP virtual | — | 20 | 172.16.0.129 | 255.255.255.240 (/28) | — | VIP, gateway for all servers |
| HQ-CORE1 | SVI Vlan20 | 20 | 172.16.0.130 | 255.255.255.240 | — | HSRP active (intended) |
| HQ-CORE2 | SVI Vlan20 | 20 | 172.16.0.131 | 255.255.255.240 | — | HSRP standby |
| SRV-APP | Fa0 | 20 | 172.16.0.132 | 255.255.255.240 | 172.16.0.129 | banking application; DNS 172.16.0.134 |
| SRV-DB | Fa0 | 20 | 172.16.0.133 | 255.255.255.240 | 172.16.0.129 | database; DNS 172.16.0.134 |
| SRV-NET | Fa0 | 20 | 172.16.0.134 | 255.255.255.240 | 172.16.0.129 | DHCP + DNS server; DNS 172.16.0.134 (itself) |

All servers are static. Note SRV-NET is physically on HQ-CORE2 (see docs/05
section 7) but logically in VLAN 20 like the others.

### VLAN 99 — Management (172.16.0.144/28)

| Device | Interface | VLAN | IP | Mask | Gateway | Notes |
|---|---|---|---|---|---|---|
| HSRP virtual | — | 99 | 172.16.0.145 | 255.255.255.240 (/28) | — | VIP, gateway for the access switches |
| HQ-CORE1 | SVI Vlan99 | 99 | 172.16.0.146 | 255.255.255.240 | — | multilayer, routes — **no** default gateway |
| HQ-CORE2 | SVI Vlan99 | 99 | 172.16.0.147 | 255.255.255.240 | — | multilayer, routes — **no** default gateway |
| HQ-ACC1 | SVI Vlan99 | 99 | 172.16.0.148 | 255.255.255.240 | 172.16.0.145 | L2 switch, needs `ip default-gateway` |
| HQ-ACC2 | SVI Vlan99 | 99 | 172.16.0.149 | 255.255.255.240 | 172.16.0.145 | L2 switch, needs `ip default-gateway` |
| HQ-ACC3 | SVI Vlan99 | 99 | 172.16.0.150 | 255.255.255.240 | 172.16.0.145 | L2 switch, needs `ip default-gateway` |
| HQ-ADMIN | Fa0 | 99 | 172.16.0.151 | 255.255.255.240 | 172.16.0.145 | administrator workstation, static — on HQ-ACC1 Fa0/21 (D-18) |
| HQ-DMZ-SW | — | — | **none — console only** | — | — | Deliberate: no management path into the DMZ. See D-13 in docs/02-design-decisions.md |

### VLAN 30 — DMZ (172.16.0.176/29)

| Device | Interface | VLAN | IP | Mask | Gateway | Notes |
|---|---|---|---|---|---|---|
| HSRP virtual | — | 30 | 172.16.0.177 | 255.255.255.248 (/29) | — | VIP, gateway for SRV-WEB |
| HQ-R1 | G0/2 | 30 | 172.16.0.178 | 255.255.255.248 | — | routed port, HSRP active (intended) |
| HQ-R2 | G0/2 | 30 | 172.16.0.179 | 255.255.255.248 | — | routed port, HSRP standby |
| SRV-WEB | Fa0 | 30 | 172.16.0.180 | 255.255.255.248 | 172.16.0.177 | public web server; reached from outside by static NAT |

The DMZ is 172.16.0.176/29 (usable .177–.182, broadcast .183). It moved up
from .160 when the VPN pool /28 was added — see docs/01 section 6.

### Remote-access VPN pool (paper only)

| Purpose | Range | Notes |
|---|---|---|
| Teleworker VPN pool | 172.16.0.161 – .174 | = 172.16.0.160/28. Paper only — not configured, pending the D-07 decision |

This is the /28 whose arrival pushed the DMZ up to .176.

### HQ internal routed links (172.16.2.0/24)

| Device | Interface | VLAN | IP | Mask | Gateway | Notes |
|---|---|---|---|---|---|---|
| HQ-R1 | G0/1 | — | 172.16.2.1 | 255.255.255.252 (/30) | — | routed, towards HQ-CORE1 |
| HQ-CORE1 | Gi0/1 | — | 172.16.2.2 | 255.255.255.252 | — | **routed port** (`no switchport`) |
| HQ-R2 | G0/1 | — | 172.16.2.5 | 255.255.255.252 | — | routed, towards HQ-CORE2 |
| HQ-CORE2 | Gi0/1 | — | 172.16.2.6 | 255.255.255.252 | — | **routed port** (`no switchport`) |

### HQ public interfaces

| Device | Interface | VLAN | IP | Mask | Gateway | Notes |
|---|---|---|---|---|---|---|
| HQ-R1 | G0/0 | — | 203.0.113.2 | 255.255.255.252 (/30) | 203.0.113.1 | towards ISP-A; tunnel source |
| HQ-R2 | G0/0 | — | 203.0.113.6 | 255.255.255.252 | 203.0.113.5 | towards ISP-B; tunnel source |

---

## 6. Douala

| Device | Interface | VLAN | IP | Mask | Gateway | Notes |
|---|---|---|---|---|---|---|
| DLA-R1 | G0/0 | — | 203.0.113.10 | 255.255.255.252 (/30) | 203.0.113.9 | towards ISP-A; tunnel source |
| DLA-R1 | G0/1.10 | 10 | 172.16.1.1 | 255.255.255.192 (/26) | — | subinterface, users gateway (router-on-a-stick) |
| DLA-R1 | G0/1.99 | 99 | 172.16.1.65 | 255.255.255.248 (/29) | — | subinterface, management gateway |
| DLA-R1 | G0/1.999 | 999 | — | — | — | native VLAN, no address (see D-11) |
| DLA-SW1 | SVI Vlan99 | 99 | 172.16.1.66 | 255.255.255.248 | 172.16.1.65 | L2 switch, needs `ip default-gateway` |
| DLA-SW2 | SVI Vlan99 | 99 | 172.16.1.67 | 255.255.255.248 | 172.16.1.65 | L2 switch, needs `ip default-gateway` |
| Douala PCs | Fa0 | 10 | DHCP 172.16.1.6 – .62 | 255.255.255.192 | 172.16.1.1 | 57 addresses; pool on DLA-R1 (see D-05) |

Douala management is 172.16.1.64/29: usable .65–.70, broadcast .71. The /29
mask must be identical on DLA-R1 G0/1.99 and on both switch SVIs — see docs/01
section 9 for why a mismatch here is so hard to spot.

---

## 7. Bafoussam

| Device | Interface | VLAN | IP | Mask | Gateway | Notes |
|---|---|---|---|---|---|---|
| BAF-R1 | G0/0 | — | 203.0.113.14 | 255.255.255.252 (/30) | 203.0.113.13 | towards ISP-B; tunnel source |
| BAF-R1 | G0/1.10 | 10 | 172.16.1.129 | 255.255.255.224 (/27) | — | subinterface, users gateway (router-on-a-stick) |
| BAF-R1 | G0/1.99 | 99 | 172.16.1.161 | 255.255.255.248 (/29) | — | subinterface, management gateway |
| BAF-R1 | G0/1.999 | 999 | — | — | — | native VLAN, no address (see D-11) |
| BAF-SW1 | SVI Vlan99 | 99 | 172.16.1.162 | 255.255.255.248 | 172.16.1.161 | L2 switch, needs `ip default-gateway` |
| Bafoussam PCs | Fa0 | 10 | DHCP 172.16.1.134 – .158 | 255.255.255.224 | 172.16.1.129 | **25 addresses for up to 24 ports** — see section 2 |

Bafoussam management is 172.16.1.160/29: usable .161–.166, broadcast .167.
Same rule — the mask must match on BAF-R1 G0/1.99 and on BAF-SW1's SVI.

---

## 8. Conflicts that were found and resolved

When this file was first written, cross-checking it against
docs/01-addressing-plan.md turned up five disagreements. docs/01 still held an
early draft; the addresses here are the tutor-verified ones. All five are now
fixed in docs/01, and the two files agree.

| # | What the docs/01 draft said | What is correct | Resolution |
|---|---|---|---|
| 1 | DMZ = 172.16.0.160/29 | DMZ = 172.16.0.**176**/29 | docs/01 updated. The VPN pool /28 took .160–.175 under largest-first allocation. |
| 2 | nothing recorded at .160–.175 | VPN pool = 172.16.0.160/28 (.161–.174) | docs/01 updated; the pool now appears in the HQ table. |
| 3 | Douala management /28 | 172.16.1.64/**29** (.65–.70, bcast .71) | docs/01 corrected to /29. |
| 4 | Bafoussam management /28 | 172.16.1.160/**29** (.161–.166, bcast .167) | docs/01 corrected to /29. |
| 5 | HQ-DMZ-SW had no management address, unexplained | **Deliberate — console only** | Recorded as D-13 in docs/02-design-decisions.md. |

The lesson is in docs/03-implementation-log.md: two documents describing the
same addresses drifted apart, and the only reason it was caught is that they
were compared line by line before anything was configured. Items 3 and 4 in
particular would have produced a mask mismatch that pings would not have
revealed.

## 9. Checks that passed

For the record, everything else cross-checks clean:

- Every address falls inside its own subnet.
- No address is a network address or a broadcast address.
- No overlaps anywhere in 172.16.0.0/22 or in 203.0.113.0/24.
- All five 203.0.113.x /30s are correctly paired on valid /30 boundaries
  (.0, .4, .8, .12, .16), each with exactly two usable addresses, and every
  router's gateway is the ISP address at the other end of its own /30.
- All four tunnel /30s (172.16.2.8, .12, .16, .20) pair correctly, and each
  tunnel's destination is the real public address of the router at the other
  end — HQ-R1 Tu1 .9 ↔ DLA-R1 Tu1 .10, HQ-R2 Tu1 .13 ↔ DLA-R1 Tu2 .14,
  HQ-R1 Tu2 .17 ↔ BAF-R1 Tu1 .18, HQ-R2 Tu2 .21 ↔ BAF-R1 Tu2 .22.
- The six /32 loopbacks (172.16.2.241–.246) are inside the infrastructure
  block and clash with nothing.
- The "first 5 usable reserved" rule is applied identically at all three sites.

## 10. Loopbacks

| Device | Interface | VLAN | IP | Mask | Gateway | Notes |
|---|---|---|---|---|---|---|
| HQ-R1 | Loopback0 | — | 172.16.2.241 | 255.255.255.255 (/32) | — | router ID / management target |
| HQ-R2 | Loopback0 | — | 172.16.2.242 | 255.255.255.255 | — | router ID / management target |
| HQ-CORE1 | Loopback0 | — | 172.16.2.243 | 255.255.255.255 | — | router ID / management target |
| HQ-CORE2 | Loopback0 | — | 172.16.2.244 | 255.255.255.255 | — | router ID / management target |
| DLA-R1 | Loopback0 | — | 172.16.2.245 | 255.255.255.255 | — | router ID / management target |
| BAF-R1 | Loopback0 | — | 172.16.2.246 | 255.255.255.255 | — | router ID / management target |

A loopback is a virtual interface that never goes down, which is why it makes a
stable router ID and a reliable address to manage the device on: it stays
reachable as long as *any* physical path to the router works.

## 11. Tunnels

| Device | Interface | IP (/30) | Mask | Source | Destination | Notes |
|---|---|---|---|---|---|---|
| HQ-R1 | Tunnel1 | 172.16.2.9 | 255.255.255.252 | G0/0 (203.0.113.2) | 203.0.113.10 | to DLA-R1 |
| DLA-R1 | Tunnel1 | 172.16.2.10 | 255.255.255.252 | G0/0 (203.0.113.10) | 203.0.113.2 | to HQ-R1 |
| HQ-R2 | Tunnel1 | 172.16.2.13 | 255.255.255.252 | G0/0 (203.0.113.6) | 203.0.113.10 | to DLA-R1 |
| DLA-R1 | Tunnel2 | 172.16.2.14 | 255.255.255.252 | G0/0 (203.0.113.10) | 203.0.113.6 | to HQ-R2 |
| HQ-R1 | Tunnel2 | 172.16.2.17 | 255.255.255.252 | G0/0 (203.0.113.2) | 203.0.113.14 | to BAF-R1 |
| BAF-R1 | Tunnel1 | 172.16.2.18 | 255.255.255.252 | G0/0 (203.0.113.14) | 203.0.113.2 | to HQ-R1 |
| HQ-R2 | Tunnel2 | 172.16.2.21 | 255.255.255.252 | G0/0 (203.0.113.6) | 203.0.113.14 | to BAF-R1 |
| BAF-R1 | Tunnel2 | 172.16.2.22 | 255.255.255.252 | G0/0 (203.0.113.14) | 203.0.113.6 | to HQ-R2 |

Four tunnels, each on its own /30: Douala–HQ-R1, Douala–HQ-R2, Bafoussam–HQ-R1,
Bafoussam–HQ-R2.

## 12. ISP (simulated)

| Device | Interface | VLAN | IP | Mask | Gateway | Notes |
|---|---|---|---|---|---|---|
| ISP-A | G0/0 | — | 203.0.113.1 | 255.255.255.252 (/30) | — | to HQ-R1 |
| ISP-A | G0/1 | — | 203.0.113.9 | 255.255.255.252 | — | to DLA-R1 |
| ISP-A | G0/2 | — | 203.0.113.17 | 255.255.255.252 | — | to ISP-B (provider backbone) |
| ISP-B | G0/0 | — | 203.0.113.5 | 255.255.255.252 | — | to HQ-R2 |
| ISP-B | G0/1 | — | 203.0.113.13 | 255.255.255.252 | — | to BAF-R1 |
| ISP-B | G0/2 | — | 203.0.113.18 | 255.255.255.252 | — | to ISP-A (provider backbone) |
| ISP-A | Gi0/0/0 | — | 198.51.100.1 | 255.255.255.0 (/24) | — | added HWIC-1GE-SFP + GLC-T, slot 0/0 — the "internet" segment |
| INTERNET-PC | Fa0 | — | 198.51.100.10 | 255.255.255.0 | 198.51.100.1 | external test host, static (docs/08 §6.5) |

203.0.113.0/24 **and** 198.51.100.0/24 are documentation ranges (RFC 5737),
used here to stand in for real public addresses. Neither is taken from our
172.16.0.0/22 block.

- **203.0.113.0/24** is the customer-to-provider space: the /30s joining each
  of our routers to the ISP, and the provider backbone.
- **198.51.100.0/24** stands for "somewhere out on the internet". Only
  INTERNET-PC and ISP-A's new interface use it, so that NAT and the DMZ rules
  can be tested from genuinely outside the bank.

> Note: docs/01 §7 currently lists only 203.0.113.0/24 under public
> addressing. It should gain 198.51.100.0/24 as the "internet" segment —
> flagged rather than edited, because docs/01 is the addressing source of
> truth and that is my call to make.


## Addition (2026-12-01): SRV-MAIL

| Device | Interface | IP | Mask | Gateway | DNS |
|---|---|---|---|---|---|
| SRV-MAIL | FastEthernet0 | 172.16.0.135 | 255.255.255.240 | 172.16.0.129 | 172.16.0.134 |

`.135` is the next free address in the servers subnet 172.16.0.128/28,
after .132 SRV-APP, .133 SRV-DB and .134 SRV-NET. The gateway is the
VLAN 20 HSRP virtual IP, as for every other server.

**The subnet absorbed it without any change.** docs/01 sized the servers
subnet for 3 servers + 20% growth = 4. SRV-MAIL is exactly that fourth
server. Used: .129 (HSRP), .130, .131 (cores), .132, .133, .134, .135 —
seven of the fourteen usable addresses.
