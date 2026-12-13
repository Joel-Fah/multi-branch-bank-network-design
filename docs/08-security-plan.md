# Security plan

ACLs, NAT, VPN parameters and device hardening, planned before being applied
(CLAUDE.md rule 5). Verified with my tutor.

Every rule is written **in plain words first, then in IOS**. If I cannot say
what a rule does in a sentence, I do not understand it well enough to
configure it.

> **Lab passwords and keys only.** Every password, pre-shared key and secret
> in this file is for a Packet Tracer exercise on a local machine. None of
> them is a real credential, and none would be acceptable on real equipment.

---

# Part 1 — How ACLs work

## 1.1 Top-down, first match wins, then an invisible deny

An ACL is a list read **from the top down**. The router compares the packet
with each line in order and **stops at the first line that matches** —
whatever that line says, permit or deny, is what happens. No later line is
ever looked at.

That makes the *order* of the lines part of the meaning. The same lines in a
different order are a different ACL. The classic mistake is putting a broad
`deny` above a narrow `permit`: the narrow permit becomes dead code that can
never be reached.

At the bottom of every ACL there is an **implicit `deny ip any any`** that you
cannot see in the configuration. It is always there. So:

- An ACL with only `deny` statements denies **everything** — the things you
  listed, and then everything else by the invisible rule.
- Anything you do not explicitly permit is denied.
- An ACL that exists but is applied nowhere does nothing at all; an ACL
  applied to an interface with nothing permitted blocks all traffic through
  it.

We still write `deny ip any any` explicitly at the end of SERVERS-PROTECT.
It changes nothing functionally, but it makes the intent obvious to the next
person reading it, and on a real device it gives a hit counter so you can see
how much traffic is being dropped.

## 1.2 Standard vs extended

| | Standard | Extended |
|---|---|---|
| Can match | **source address only** | source, destination, protocol, port |
| Numbered range | 1–99, 1300–1999 | 100–199, 2000–2699 |
| Typical use | "who may log in to this device" | "who may reach which service on which server" |

A standard ACL cannot tell the difference between a user opening the banking
application and the same user trying to reach the database. It only knows who
sent the packet. That is why **SERVERS-PROTECT and DMZ-IN are extended** —
the whole point is to allow one service and block everything else — and why
**MGMT-ONLY is standard**, because "only addresses in the management VLAN may
open a VTY session" really is a question about the source alone.

## 1.3 Wildcard masks

An ACL does not take a subnet mask. It takes a **wildcard mask**, which is the
inverse: a `0` bit means "this bit must match", a `1` bit means "don't care".

The arithmetic is simply **255.255.255.255 − subnet mask**:

| Prefix | Subnet mask | Wildcard | Addresses |
|---|---|---|---|
| /22 | 255.255.252.0 | 0.0.3.255 | 1024 |
| /23 | 255.255.254.0 | 0.0.1.255 | 512 |
| /24 | 255.255.255.0 | 0.0.0.255 | 256 |
| /25 | 255.255.255.128 | 0.0.0.127 | 128 |
| /26 | 255.255.255.192 | 0.0.0.63 | 64 |
| /27 | 255.255.255.224 | 0.0.0.31 | 32 |
| /28 | 255.255.255.240 | 0.0.0.15 | 16 |
| /29 | 255.255.255.248 | 0.0.0.7 | 8 |

Worked example for our biggest block, 172.16.0.0/22:

```
  255.255.255.255
−  255.255.252.  0
= ----------------
      0.  0.  3.255
```

Two shortcuts that come up constantly:

- `host 172.16.0.132` means exactly one address. It is shorthand for
  `172.16.0.132 0.0.0.0`.
- `any` means every address. It is shorthand for `0.0.0.0 255.255.255.255`.

## 1.4 Where to put an ACL

The traditional rules are:

- **Standard ACL → as close to the destination as possible.** It can only
  match the source, so putting it near the source would block that source
  from reaching *everything*, not just the thing you meant.
- **Extended ACL → as close to the source as possible.** It can match the
  destination too, so you can drop unwanted traffic at the first hop and
  avoid carrying it across the network.

**We break the second rule once, deliberately** — SERVERS-PROTECT is an
extended ACL placed at the destination. The reasoning is in section 2.3 and
in D-19.

## 1.5 An ACL only sees traffic that is routed

This is the limitation that shapes the whole design, and it is easy to miss.

An ACL on an interface only inspects packets that **cross that interface**.
Two devices in the **same VLAN** talk to each other through the switch at
layer 2 — the frames never reach a router interface, so no ACL can see them,
let alone filter them.

The practical consequence for us: SRV-APP, SRV-DB and SRV-NET are all in
VLAN 20. Traffic between them is switched inside the VLAN and
**SERVERS-PROTECT cannot touch it**. See section 2.4.

---

# Part 2 — ACL: SERVERS-PROTECT

## 2.1 The rules in plain words

| # | Rule | Why |
|---|---|---|
| 1 | Staff PCs at HQ, Douala and Bafoussam may reach the banking application on SRV-APP, on HTTP and HTTPS only | this is the business requirement — branches are clients of the central app |
| 2 | Teleworkers on the VPN may reach SRV-APP on HTTPS only | remote access is less trusted, so no plaintext HTTP |
| 3 | Any device in the bank may use DNS, NTP and Syslog on SRV-NET | every device needs name resolution, time and a place to log |
| 4 | Any source may reach DHCP on SRV-NET | the relay's source address varies, so this cannot be narrowed safely |
| 5 | The management VLAN may ping anything in the servers VLAN | administrators need to be able to test reachability |
| 6 | Everything else into the servers VLAN is denied | including all access to the database from users and branches |

## 2.2 As IOS

Applied **outbound on interface Vlan20 of both cores** — "outbound" meaning
traffic the core is sending *into* the servers VLAN.

```
ip access-list extended SERVERS-PROTECT
 remark === 1. Staff to the banking application (HTTP/HTTPS only) ===
 permit tcp 172.16.0.0 0.0.0.127 host 172.16.0.132 eq 80
 permit tcp 172.16.0.0 0.0.0.127 host 172.16.0.132 eq 443
 permit tcp 172.16.1.0 0.0.0.63 host 172.16.0.132 eq 80
 permit tcp 172.16.1.0 0.0.0.63 host 172.16.0.132 eq 443
 permit tcp 172.16.1.128 0.0.0.31 host 172.16.0.132 eq 80
 permit tcp 172.16.1.128 0.0.0.31 host 172.16.0.132 eq 443
 remark === 2. Teleworkers: HTTPS only, never plain HTTP ===
 permit tcp 172.16.0.160 0.0.0.15 host 172.16.0.132 eq 443
 remark === 3. Network services on SRV-NET, for the whole bank ===
 permit udp 172.16.0.0 0.0.3.255 host 172.16.0.134 eq 53
 permit udp 172.16.0.0 0.0.3.255 host 172.16.0.134 eq 123
 permit udp 172.16.0.0 0.0.3.255 host 172.16.0.134 eq 514
 remark === 4. DHCP relay (source address varies, so any) ===
 permit udp any host 172.16.0.134 eq 67
 remark === 5. Administrators may ping the servers ===
 permit icmp 172.16.0.144 0.0.0.15 172.16.0.128 0.0.0.15
 remark === 6. Nothing else gets into the servers VLAN ===
 deny ip any any
!
interface Vlan20
 ip access-group SERVERS-PROTECT out
```

Source blocks and their wildcards, checked against docs/01:

| Source | Block | Wildcard | Covers |
|---|---|---|---|
| **HQ, all three departments** | 172.16.0.0/25 | 0.0.0.127 | OPS /26 + HR /27 + IT /27 — unchanged |
| **Douala, all three departments** | 172.16.1.0/26 | 0.0.0.63 | OPS /27 + HR /28 + IT /28 — unchanged |
| Bafoussam OPERATIONS | 172.16.1.128/27 | 0.0.0.31 | OPS only |
| **Bafoussam HR-ADMIN** | 172.16.1.168/29 | **0.0.0.7** | new line needed |
| **Bafoussam IT** | 172.16.1.176/29 | **0.0.0.7** | new line needed |
| VPN pool | 172.16.0.160/28 | 0.0.0.15 | unchanged |
| Whole bank | 172.16.0.0/22 | 0.0.3.255 | unchanged |
| Management | 172.16.0.144/28 | 0.0.0.15 | unchanged |

**Two of the three sites needed no ACL change at all**, and that is a direct
payoff from how the departments were cut. At HQ the three new subnets
together occupy exactly 172.16.0.0–.127, which is what `0.0.0.127` already
matched; at Douala they occupy exactly .0–.63, which `0.0.0.63` already
matched. The rules did not need to know the departments exist.

**Bafoussam needed two new lines per rule**, because its HR-ADMIN and IT
subnets are at .168 and .176 — outside the /27 that `0.0.0.31` matches. Every
permit that lets a Bafoussam department reach a server has to be written
three times instead of once.

⚠ **Do not be tempted to summarise the two Bafoussam subnets as
`172.16.1.168 0.0.0.15`.** This was in the first draft of the department
plan and was caught at review before anything was configured; it is written
up here because the mistake is an easy one to repeat. It looks like it would cover .168–.183, which is
exactly HR-ADMIN plus IT. It does not. A wildcard of `0.0.0.15` ignores the
low four bits, so the router matches on 172.16.1.168 **AND** 255.255.255.240
= 172.16.1.**160**, and the rule actually covers **.160–.175** — which
includes the **management subnet** 172.16.1.160/29 and excludes half of IT.
That single line would quietly grant every Bafoussam switch and router
management address whatever the rule permits, and still not cover IT. The
address in a wildcard statement must sit on a boundary of the block size
implied by the wildcard; 168 is a multiple of 8 but not of 16. Two exact /29
lines are correct, and that is what we use.

Ports: HTTP 80/tcp, HTTPS 443/tcp, DNS 53/udp, NTP 123/udp, Syslog 514/udp,
DHCP server 67/udp.

## 2.3 Why this one sits at the destination (the exception)

The textbook says put an extended ACL near the source. Here the sources are
the three HQ departments, the three Douala departments, the three Bafoussam
departments, the VPN pool and the management VLAN — **eleven** of them, in
three sites, arriving by several different paths. The destination is **one
VLAN**.

Writing the rules at the source would mean maintaining the same list in
eleven places, keeping them identical, and remembering every one of them the
day a server changes. Miss one and there is a hole, and nothing tells you.
The department split made this argument stronger, not weaker: it more than
doubled the number of sources while leaving the destination a single VLAN.

Placing it on the way **into** VLAN 20 means there is exactly **one doorway**,
and every packet from every source has to come through it. One list to write,
one to review, one to change. For a rule whose whole purpose is "nothing
reaches these servers except what is listed", a single chokepoint is far more
trustworthy than five copies.

The price is that unwanted traffic travels across the network before being
dropped instead of being stopped at the first hop. On a LAN at this scale
that costs nothing worth worrying about.

**The honest catch:** there are two cores, so there are two copies of the ACL
and they must stay identical. If a rule is added to HQ-CORE1 and not
HQ-CORE2, the network behaves differently depending on which core is HSRP
active — a bug that would appear only after a failover. Any change to this
ACL is a change to **both** cores.

Recorded as D-19.

## 2.4 Three consequences to expect — all intended

**A user PC cannot ping SRV-APP, but the browser works.** Nothing in the list
permits ICMP from the user VLANs; only the management VLAN may ping. So
`ping 172.16.0.132` from a staff PC fails while `http://172.16.0.132` loads
perfectly. This looks like a fault and is not. It is also good practice: being
able to reach a service does not imply being able to probe the host.

**SRV-DB is unreachable from every user and every branch.** No line mentions
172.16.0.133, so rule 6 catches it. This is the database isolation from D-16,
and it is what the tests must demonstrate: a ping and an HTTP attempt from a
user PC and from a branch PC both fail.

**SRV-NET can still reach SRV-DB, and we cannot stop it here.** All three
servers are in VLAN 20, so traffic between them is switched inside the VLAN
and never crosses the SVI where the ACL lives (section 1.5). SRV-APP → SRV-DB
works, which we need — but SRV-NET → SRV-DB also works, which we do not need.

The proper fix is to put the database in its own VLAN so that reaching it is
a routed operation that an ACL can police. That is a real improvement and it
is listed in section 7 rather than pretended away.

## 2.5 ⚠ Test the placement early

Packet Tracer does not implement everything real IOS does, and **an outbound
ACL on an SVI is one of the features that may not be supported**. This must be
tested at the very start of the ACL layer, not discovered at the end.

**Fallback if `ip access-group ... out` on an SVI is rejected or silently
ignored:** apply the filtering **inbound at the core's entry points** instead
— `interface Vlan10` inbound for HQ users, and inbound on the routed links
carrying branch and VPN traffic. The rules are the same; the ACL has to be
rewritten from the destination's point of view to the source's, and it has to
be applied in more places, which is exactly the maintenance cost section 2.3
was trying to avoid. If that happens it gets recorded as a Packet Tracer
limitation with the workaround, per rule 8.

---

# Part 3 — ACL: DMZ-IN

## 3.1 The rules in plain words

| # | Rule | Why |
|---|---|---|
| 1 | SRV-WEB may send web replies back to anyone inside the bank | staff must be able to browse the company site |
| 2 | Otherwise the DMZ may **not** reach the internal network at all | if the web server is compromised, the attacker is contained |
| 3 | The DMZ may reach the internet freely | it is a public web server; it has to answer the world |

Rule 2 is the entire reason the DMZ exists. SRV-WEB is the most exposed
machine in the design, so the assumption is that one day it will be broken
into. When that happens, the attacker must find that the internal network —
the database, the application, the management VLAN — is simply not reachable
from where they are standing.

## 3.2 As IOS

Applied **inbound on G0/2 of HQ-R1 and HQ-R2** — "inbound" meaning traffic
arriving at the router *from* the DMZ.

```
ip access-list extended DMZ-IN
 remark === 1. Web server replies to internal clients ===
 permit tcp host 172.16.0.180 eq 80 172.16.0.0 0.0.3.255
 permit tcp host 172.16.0.180 eq 443 172.16.0.0 0.0.3.255
 remark === 2. Nothing else from the DMZ may enter the bank ===
 deny ip 172.16.0.176 0.0.0.7 172.16.0.0 0.0.3.255
 remark === 3. The DMZ may still reach the internet ===
 permit ip 172.16.0.176 0.0.0.7 any
!
interface GigabitEthernet0/2
 ip access-group DMZ-IN in
```

**Order is everything in this one.** Line 3 permits the DMZ to reach `any`,
and `any` includes the internal network. It is only safe because the `deny` on
line 2 is read first and has already removed every internal destination. Move
line 3 above line 2 and the ACL permits the DMZ to reach the entire bank —
the opposite of what it is for, while still looking plausible.

Note `eq 80` and `eq 443` appear after the **source**, because these are
*replies*: the web server is the source and its source port is 80 or 443.

---

# Part 4 — ACL: MGMT-ONLY

## 4.1 The rule in plain words

Only a device in the management VLAN may open a remote management session.
Anybody else is refused before a password is even requested.

## 4.2 As IOS

```
ip access-list standard MGMT-ONLY
 remark Only the HQ management VLAN may open a VTY session
 permit 172.16.0.144 0.0.0.15
!
line vty 0 4
 access-class MGMT-ONLY in
```

(2960s have `line vty 0 15`, so the `access-class` goes on both ranges.)

Standard is the right tool here: the question really is only "who is this
from". `access-class` is the VTY-specific form of applying an ACL —
`ip access-group` applies to traffic *through* an interface, `access-class`
applies to connections *to the device itself*.

This is defence in depth. SSH already requires a username and password; this
means an attacker who has stolen a password still cannot use it unless they
are also on the management VLAN.

## 4.3 Two exceptions, consistent with earlier decisions

- **HQ-DMZ-SW** has no IP address at all (D-13), so it has no VTY to protect.
  Nothing to apply.
- **ISP-A and ISP-B** are not ours. They simulate the provider's equipment,
  and the same reasoning as docs/07 §8 applies — we do not configure them.

So MGMT-ONLY goes on the **twelve** devices we administer.

---

# Part 5 — The internet edge

## 5.1 Stateless vs stateful — the thing ACLs cannot do

An ACL is **stateless**. It judges every packet entirely on its own, with no
memory of anything that came before. It has no idea whether a packet arriving
from the internet is the reply to a request one of our users made a moment
ago, or an unsolicited probe from an attacker. Both look identical to it.

That is a serious problem at an internet edge. If I wanted to write an inbound
ACL that lets staff browse the web, I would have to permit the replies — and
since the replies come from whatever web server the user chose, from a port I
cannot predict, "permit the replies" ends up meaning "permit inbound TCP from
anywhere to anywhere". That is not a filter; it is a hole with extra steps.

A **stateful firewall** solves it by remembering connections. When a user
opens a session outbound, the firewall notes it and allows only packets
belonging to that conversation back in. Everything unsolicited is dropped,
with no rule needed.

## 5.2 What we are doing, and why

**We apply no inbound ACL on the internet-facing interfaces.** Recorded as
D-20.

The protection we do have comes from PAT (section 6). With overload NAT, an
unsolicited packet arriving from the internet has no entry in the translation
table, so the router has nowhere to send it and drops it. The only inbound
traffic that gets through is what matches the static NAT entries for the web
server.

**I want to be accurate about this:** that is a *side effect* of address
translation, not a security control. It was never designed as one, it keeps
no state about TCP flags or connection validity, and it does nothing about
attacks carried inside traffic that is allowed through. It is better than
nothing and it is not a firewall.

A real bank would put a stateful firewall at the edge — an ASA, or at minimum
IOS Zone-Based Firewall. That is listed as a future improvement in section 7.

---

# Part 6 — NAT

## 6.1 In plain words

- Everybody inside the bank shares the router's public address when they go to
  the internet (**PAT / overload**).
- The public web server is published on a fixed public address and port, so
  the outside world can reach it (**static port forwarding**).

## 6.2 PAT — why "overload"

We have 1024 private addresses in 172.16.0.0/22 and one public address per
edge router. PAT (Port Address Translation, written `overload` in IOS) makes
that work by translating the **port number** as well as the address: every
outbound session gets a different source port on the shared public address,
and the router keeps a table so the replies can be sent back to the right
inside host. "Overload" is Cisco's word for many inside addresses sharing one
outside address.

```
ip access-list standard NAT-INSIDE
 remark Which inside addresses are allowed to be translated
 permit 172.16.0.0 0.0.3.255
!
ip nat inside source list NAT-INSIDE interface GigabitEthernet0/0 overload
!
interface GigabitEthernet0/0
 ip nat outside
!
interface <each inside interface>
 ip nat inside
```

Applied on **HQ-R1, HQ-R2, DLA-R1 and BAF-R1**. Inside interfaces: at HQ,
G0/1 (towards the core) and G0/2 (DMZ); at the branches, the G0/1.10 and
G0/1.99 subinterfaces.

The branches translate locally, so branch staff browsing the web go straight
out through their own ISP link rather than being carried to HQ first. Traffic
to the bank's own network goes through the tunnels instead.

## 6.3 ⚠ The NAT exemption, if we fall back to plain IPsec

With GRE over IPsec (the plan, D-03), inter-site traffic is wrapped in GRE
before it reaches the outside interface, so it is already addressed
public-to-public and the NAT rule above does not disturb it.

**If we fall back to plain IPsec**, that changes. The crypto ACL matches on
the original private source and destination addresses — but NAT would already
have rewritten the source to the public address by the time the packet is
examined, so it would no longer match the crypto ACL, and the traffic would
be sent out unencrypted instead of into the tunnel. The symptom is a VPN that
never comes up, or worse, one that comes up and carries nothing while traffic
leaks in clear.

The fix is a **NAT exemption**: deny bank-to-bank traffic in the NAT ACL so it
is never translated, and only translate traffic going to the internet.

```
ip access-list extended NAT-INSIDE
 remark Do NOT translate bank-to-bank traffic -- it belongs in the tunnel
 deny ip 172.16.0.0 0.0.3.255 172.16.0.0 0.0.3.255
 remark Everything else going to the internet IS translated
 permit ip 172.16.0.0 0.0.3.255 any
```

Note this version is **extended**, because it has to match the destination as
well as the source — a standard ACL could not express "to the internet but
not to ourselves".

## 6.4 Static port forwarding for the public web server

```
HQ-R1:
 ip nat inside source static tcp 172.16.0.180 80  203.0.113.2 80
 ip nat inside source static tcp 172.16.0.180 443 203.0.113.2 443

HQ-R2:
 ip nat inside source static tcp 172.16.0.180 80  203.0.113.6 80
 ip nat inside source static tcp 172.16.0.180 443 203.0.113.6 443
```

Port forwarding rather than a one-to-one static NAT: it publishes **only**
ports 80 and 443. If SRV-WEB ever had another service listening, it would
still not be reachable from the internet, because no translation exists for
it. Smallest possible opening.

Two public addresses for one server is a consequence of having two edge
routers. Each publishes the server on its own address, so the site stays
reachable if one edge router or one ISP link fails. In the real world the two
addresses would both be in public DNS. Our internal DNS answers with the
private .180 instead, for the reason in docs/07 §4.

## 6.5 INTERNET-PC — proving NAT works

NAT cannot be tested from inside the network. We need a host that is genuinely
outside, so the design adds one.

| Item | Value |
|---|---|
| Device | INTERNET-PC (PC-PT) |
| Address | 198.51.100.10/24 |
| Gateway | 198.51.100.1 (ISP-A) |
| Attached to | ISP-A, on an added module |

198.51.100.0/24 is the second documentation range (RFC 5737), already named in
CLAUDE.md. It stands for "somewhere on the internet".

**The module.** All three of ISP-A's built-in Gigabit ports are already used
(HQ-R1, DLA-R1, ISP-B), so a module is needed. Confirmed from the live PT
catalogue, the 2911 accepts these HWIC/WIC options:

| Module | Gives | Notes |
|---|---|---|
| ~~**HWIC-1GE-SFP** + **GLC-T** SFP~~ | `GigabitEthernet0/0/0`, routed | ~~preferred~~ — **DOES NOT WORK IN PT.** No `GLC-T` exists in the module catalogue, so the SFP cage stays empty, the port never comes up and `pt_add_link` refuses the cable outright. See docs/03 (2026-12-01) |
| WIC-1ENET | `Ethernet0/0/0`, routed | simplest (one module) but 10 Mbps, so the link to a 100 Mbps PC port may not come up |
| HWIC-4ESW | `FastEthernet0/1/0–3`, switchports | works, but the address then has to go on an SVI on the router, which is more to explain |

~~Plan: HWIC-1GE-SFP with a GLC-T~~ — **superseded by the build.**

**As built: `HWIC-4ESW` in slot `0/0`.** It gives four *switchports*
`Fa0/0/0–3`, so the address cannot sit on the port itself and goes on an
SVI instead:

```
interface Vlan1
 ip address 198.51.100.1 255.255.255.0
 no shutdown
```

The cable to INTERNET-PC is therefore **straight-through**, not crossover:
`Fa0/0/0` is a switch port, and switch-to-PC is an unlike pair (docs/05
§1). The module choice changes the cable rule — worth noticing, because
the original plan said crossover for exactly the same link.

To confirm at build time: `pt_add_module` returns `false` instead of failing
if the slot does not exist, so the return value must be checked.

### Tests this makes possible

| Test | Expected |
|---|---|
| INTERNET-PC → `http://203.0.113.2` | the bank's public site loads (static NAT) |
| INTERNET-PC → `http://203.0.113.6` | same site via the second edge router |
| INTERNET-PC → 172.16.0.180 | fails — private addresses are not routable from outside |
| INTERNET-PC → any internal address | fails |
| A staff PC → INTERNET-PC | succeeds, and `show ip nat translations` shows the PAT entry |

---

# Part 7 — VPN

## 7.1 What the tunnels have to achieve

| Property | How | Why a bank needs it |
|---|---|---|
| **Confidentiality** | AES-256 encryption | nobody between the sites can read customer or account data |
| **Integrity** | SHA HMAC on every packet | a tampered packet is detected and dropped, so nobody can alter a transaction in flight |
| **Authentication** | pre-shared key | the router proves it is really our branch router, not somebody impersonating it |

All three matter, and encryption alone gives only the first. Integrity without
authentication would let an attacker set up their own encrypted tunnel;
authentication without integrity would let a verified peer's traffic be
modified on the way.

## 7.2 Prerequisite: the securityk9 licence

The 2911 rejects every crypto command until the licence is enabled **and the
router reloaded**:

```
license boot module c2900 technology-package securityk9
```

Then `write memory` and `reload`. Doing this first avoids a pile of commands
failing in a way that looks like typing mistakes. It is in the traps list in
docs/03.

## 7.3 ISAKMP (IKE phase 1) policy

Phase 1 builds a secure management channel between the two routers so they can
safely negotiate the real tunnel.

| Parameter | Value |
|---|---|
| Policy number | 10 |
| Encryption | AES 256 |
| Hash | SHA |
| Authentication | pre-share |
| Diffie-Hellman group | 5 |
| Lifetime | 86400 s (default) |

```
crypto isakmp policy 10
 encryption aes 256
 hash sha
 authentication pre-share
 group 5
```

**Diffie-Hellman group 5** is how the two ends agree a shared secret over a
network anybody can watch, without ever sending the secret. Group 5 is a
1536-bit modulus — bigger groups are stronger and slower. It is the common
CCNA-level choice and is what Packet Tracer supports reliably.

## 7.4 IPsec (phase 2) transform set

Phase 2 protects the actual data.

```
crypto ipsec transform-set BANK-TS esp-aes 256 esp-sha-hmac
```

`esp-aes 256` is the confidentiality half, `esp-sha-hmac` the integrity half.
**The transform set must match at both ends** or phase 2 never completes.

## 7.5 Interesting traffic — the crypto ACL

"Interesting traffic" is the ACL that decides which packets go into the
tunnel. Because we are running **GRE over IPsec**, the thing being encrypted
is the GRE tunnel itself, between the two public addresses — not the private
user traffic directly. So the crypto ACL matches **protocol gre**:

```
ip access-list extended VPN-TO-DLA-R1
 permit gre host 203.0.113.2 host 203.0.113.10
```

This is the part people get wrong most often. **The crypto ACLs at the two
ends must be exact mirrors**: source and destination swapped, nothing else
different. If they do not mirror, phase 2 fails with an error that does not
obviously say so.

## 7.6 Peers — four tunnels

Each branch has a tunnel to **both** HQ edge routers (docs/06 §11), so losing
one HQ router does not isolate a branch.

| Local router | Crypto map entry | Peer | Crypto ACL matches GRE |
|---|---|---|---|
| HQ-R1 | 10 | 203.0.113.10 (DLA-R1) | 203.0.113.2 ↔ 203.0.113.10 |
| HQ-R1 | 20 | 203.0.113.14 (BAF-R1) | 203.0.113.2 ↔ 203.0.113.14 |
| HQ-R2 | 10 | 203.0.113.10 (DLA-R1) | 203.0.113.6 ↔ 203.0.113.10 |
| HQ-R2 | 20 | 203.0.113.14 (BAF-R1) | 203.0.113.6 ↔ 203.0.113.14 |
| DLA-R1 | 10 | 203.0.113.2 (HQ-R1) | 203.0.113.10 ↔ 203.0.113.2 |
| DLA-R1 | 20 | 203.0.113.6 (HQ-R2) | 203.0.113.10 ↔ 203.0.113.6 |
| BAF-R1 | 10 | 203.0.113.2 (HQ-R1) | 203.0.113.14 ↔ 203.0.113.2 |
| BAF-R1 | 20 | 203.0.113.6 (HQ-R2) | 203.0.113.14 ↔ 203.0.113.6 |

```
crypto isakmp key <LAB-KEY> address 203.0.113.10
!
crypto map BANK-MAP 10 ipsec-isakmp
 description Tunnel to DLA-R1
 set peer 203.0.113.10
 set transform-set BANK-TS
 match address VPN-TO-DLA-R1
!
interface GigabitEthernet0/0
 crypto map BANK-MAP
```

**One crypto map per interface.** Several tunnels on the same outside
interface are separate numbered entries inside the *same* map, not separate
maps. Applying a second map to G0/0 replaces the first.

## 7.7 Pre-shared keys vs certificates

**Pre-shared keys** are what we use: a secret string configured identically at
both ends. Simple, no extra infrastructure, and fine for four tunnels.

Their weaknesses are real, though:

- Every pair of routers needs its own key, so the number of keys grows with
  the square of the number of sites. Fine at 4; unpleasant at 40.
- The key sits in the configuration, so anyone who can read a config — or an
  old backup — has it.
- Changing a key means touching both ends at the same moment, so in practice
  keys rarely get changed.
- There is no way to revoke one centrally.

**Certificates** (a PKI with a certificate authority) fix all of that: each
router gets its own identity, trust is established through the CA rather than
shared secrets, and a compromised router can be revoked in one place. The cost
is running a CA and keeping clocks correct, because certificate validity is
time-based — which is one more reason NTP matters (docs/07 §6).

A real bank would use certificates. We use pre-shared keys because the project
has four tunnels and no CA, and the trade-off should be stated rather than
left looking like ignorance.

> **Lab keys only.** The pre-shared keys in the build are simple strings
> chosen for a classroom exercise. The key used is `BankVPN2026`.
>
> **This is only acceptable because it is a lab.** In a real deployment a
> pre-shared key must never appear in documentation, in a repository, or in
> a commit history — once it is in git it is in every clone and in every
> copy of the history, and "deleting" it later does not remove it from the
> previous commits. Real keys are generated per peer pair, kept in a secrets
> manager or exchanged out of band, and the documentation refers to them by
> name only (`<PSK-HQ-R1-DLA-R1>`), never by value. We are writing this one
> down because the marker needs to be able to reproduce the build, and
> because a key that protects nothing real cannot leak anything real.

---

# Part 8 — Device hardening

## 8.1 Every device

| Setting | Command | Why |
|---|---|---|
| Encrypted enable password | `enable secret <...>` | `enable secret` is hashed; `enable password` is trivially reversible |
| Hide other passwords | `service password-encryption` | weak (type 7, easily cracked) but stops shoulder-surfing a printed config |
| Named local account | `username admin privilege 15 secret <...>` | individual accounts instead of a shared line password — D-17 |
| Legal banner | `banner motd # ... #` | warns that access is restricted; in many places prosecution is harder without it |
| Domain name | `ip domain-name bank.internal` | required before RSA keys; matches the DNS zone (D-15) |
| RSA key pair | `crypto key generate rsa modulus 2048` | SSH needs a key; 2048 bits is the sensible minimum |
| SSH version 2 | `ip ssh version 2` | version 1 has known weaknesses |
| SSH-only VTY | `transport input ssh` | this is what actually disables Telnet |
| Use local accounts | `login local` | without it the VTY falls back to a line password |
| Restrict by source | `access-class MGMT-ONLY in` | part 4 |
| Idle timeout | `exec-timeout 5 0` | an abandoned session closes itself |
| Console too | `login local`, `exec-timeout 5 0` on `line con 0` | the console is a way in as well |

```
enable secret <LAB-SECRET>
service password-encryption
username admin privilege 15 secret <LAB-SECRET>
ip domain-name bank.internal
crypto key generate rsa modulus 2048
ip ssh version 2
!
banner motd #
  WARNING: Authorised access only. All activity is logged and monitored.
  Disconnect immediately if you are not an authorised user.
#
!
line con 0
 login local
 exec-timeout 5 0
!
line vty 0 4
 transport input ssh
 login local
 access-class MGMT-ONLY in
 exec-timeout 5 0
```

Note the order: `ip domain-name` **before** `crypto key generate rsa`. The key
is named after hostname + domain name, and the command is refused if either is
still at its default. Both hostnames and `no ip domain-lookup` were done in
the layer-2 housekeeping.

## 8.2 Switches only

### Unused ports go into VLAN 998 PARKING, and are shut down

```
vlan 998
 name PARKING
!
interface range <unused ports>
 switchport mode access
 switchport access vlan 998
 shutdown
```

An unused port left in VLAN 1 and enabled is an open door: anyone who can
reach the physical switch plugs in and is on the network. Two defences
together — put the port in a VLAN that goes nowhere, **and** shut it down.

**Why 998 and not the native VLAN 999.** This is the important detail. VLAN
999 is the native VLAN on every trunk (D-11), and it is unused precisely so
that no access port sits in the native VLAN. Parking unused ports in 999 would
undo that completely: an attacker plugging into a parked port would be in the
native VLAN, which is exactly the starting position a double-tagging VLAN-hop
attack needs. The two VLANs must be different. Recorded as D-22.

### Port security on access ports

```
interface range <active access ports>
 switchport port-security
 switchport port-security maximum 1
 switchport port-security mac-address sticky
 switchport port-security violation shutdown
```

- **maximum 1** — one device per port. A hub or a rogue switch plugged in to
  share a port is refused.
- **sticky** — the switch learns the MAC currently on the port and writes it
  into the running configuration, so we do not have to type 110 MAC addresses.
- **violation shutdown** — see D-21.

### No DTP on trunks

```
interface range <trunk ports>
 switchport nonegotiate
```

Our trunks are already set statically with `switchport mode trunk`, but by
default they still send DTP frames offering to negotiate. `switchport
nonegotiate` stops that. There is nothing to negotiate with, and DTP frames
are information an attacker can use.

### DHCP snooping — if time allows

DHCP snooping marks the ports where a legitimate DHCP server lives as
"trusted" and drops DHCP offers arriving on any other port. It stops a rogue
DHCP server on a user port handing out its own address as the default gateway
and quietly reading everybody's traffic.

It is listed as optional because it is extra configuration on every access
switch, and because PT's support should be tested before relying on it.

## 8.3 Password policy

| Setting | Value |
|---|---|
| Minimum length | 10 characters |
| Storage | `enable secret` and `username ... secret` (hashed), never `password` |
| Encryption of the rest | `service password-encryption` |
| Idle timeout | 5 minutes, console and VTY |
| Shared accounts | not used — named accounts only |

> Again: **lab passwords only.** The password used in the build is
> `BankAdmin2026`, for `enable secret` and the `admin` account on all
> twelve devices.
>
> **This is only acceptable because it is a lab.** A real device password
> must never appear in documentation, in a repository, or in a commit
> history — once it is in git it is in every clone and in every copy of
> the history, and deleting it later does not remove it from the earlier
> commits. Real credentials would be long, unique per device, held in a
> password manager, and rotated, with central AAA (D-17) doing the real
> work. The same reasoning as the pre-shared key in section 7.7.
>
> **Amendment from the build:** PT's switches reject
> `crypto key generate rsa modulus 2048` as a single line — only the
> interactive form works, answering the "How many bits in the modulus
> [512]:" prompt. 2048 bits was accepted on all twelve devices and
> generated quickly, so the 1024-bit fallback was not needed.
>
> **`exec-timeout` was deliberately NOT applied to `line con 0`**, only to
> the VTY lines. The console is how the MCP bridge drives every device;
> an idle timeout there would log the session out mid-build.

---

# Part 9 — Future improvements

Deliberately out of scope, but they are what the design would want next:

| Improvement | Replaces / fixes |
|---|---|
| **Stateful firewall at the edge** (ASA or IOS ZBF) | the stateless gap in part 5 — the single biggest weakness in this design |
| **A separate VLAN for the database** | lets an ACL police SRV-APP → SRV-DB, which section 2.4 cannot |
| **Certificates instead of pre-shared keys** | key sprawl and the inability to revoke (section 7.7) |
| **Central AAA (TACACS+)** | per-device local accounts — D-17 |
| **DHCP snooping + Dynamic ARP Inspection** | rogue DHCP servers and ARP spoofing |
| **Out-of-band management for HQ-DMZ-SW** | the one switch with no logs and no time sync — D-13 |
| **errdisable recovery** | a port-security shutdown currently needs a human — D-21 |


## Addition (2026-12-01): email in SERVERS-PROTECT

Six lines added to SERVERS-PROTECT on **both** cores, positioned **above**
the final `deny ip any any`:

```
 remark === 7. Staff email to SRV-MAIL (SMTP and POP3 only) ===
 permit tcp 172.16.0.0   0.0.0.127 host 172.16.0.135 eq 25
 permit tcp 172.16.0.0   0.0.0.127 host 172.16.0.135 eq 110
 permit tcp 172.16.1.0   0.0.0.63  host 172.16.0.135 eq 25
 permit tcp 172.16.1.0   0.0.0.63  host 172.16.0.135 eq 110
 permit tcp 172.16.1.128 0.0.0.31  host 172.16.0.135 eq 25
 permit tcp 172.16.1.128 0.0.0.31  host 172.16.0.135 eq 110
```

The wildcards are the ones calculated in the subnetting report section 7:
`0.0.0.127` for the HQ /25, `0.0.0.63` for the Douala /26, `0.0.0.31` for
the Bafoussam /27.

**After the department split**, the HQ and Douala lines still cover all three
departments at those sites without change, because the departments subdivide
those blocks exactly. Bafoussam needs two extra lines per service:

```
 permit tcp 172.16.1.168 0.0.0.7 host 172.16.0.135 eq 25
 permit tcp 172.16.1.168 0.0.0.7 host 172.16.0.135 eq 110
 permit tcp 172.16.1.176 0.0.0.7 host 172.16.0.135 eq 25
 permit tcp 172.16.1.176 0.0.0.7 host 172.16.0.135 eq 110
```

and the same pattern for ports 80 and 443 to the application server. See
section 1.3 for why these must be two `0.0.0.7` lines and not one
`0.0.0.15`.

### ⚠ How to add lines above an existing deny

A named ACL **appends**, so typing the permits normally would have put
them *after* `deny ip any any`, where nothing would ever reach them — the
ACL would look right and block all email. We removed the explicit deny,
added the permits, then re-added the deny:

```
ip access-list extended SERVERS-PROTECT
 no deny ip any any
 ... the six permits ...
 deny ip any any
```

**There is no exposure during that window.** Every ACL ends in an implicit
deny that cannot be removed, so behaviour is identical while the explicit
line is absent; the explicit line exists only to give a hit counter.

### What is deliberately NOT permitted

- **Management subnet → mail**: administrators do not need the mail service
  from the management VLAN; their ICMP permit (rule 5) is separate.
- **DMZ → mail**: a compromised web server must not reach the mail server.
  DMZ-IN already blocks DMZ-to-internal, and this adds nothing to widen it.
- **Server-to-server mail**: no other server sends mail.
- **The teleworker VPN pool**: see the note below.

### Future improvement, if the teleworker VPN is built

The VPN pool 172.16.0.160/28 currently has exactly one permit — HTTPS to
SRV-APP (rule 2). If the teleworker VPN of D-23 is ever built, that pool
should also get **SMTP and POP3 permits to SRV-MAIL**, mirroring the
HTTPS permit, or remote staff would reach the banking application but not
their mail. Noted here so the omission is deliberate rather than
forgotten.
