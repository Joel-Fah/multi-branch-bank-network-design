# Services plan

DHCP, DNS, NTP and Syslog, planned on paper before anything is configured
(CLAUDE.md rule 5). Verified with my tutor.

Addresses come from docs/01-addressing-plan.md and
docs/06-interface-addressing.md. Nothing new is invented here.

---

## 1. How DHCP actually works: DORA

A PC that has just booted has no IP address, does not know its subnet, and
does not know whether a DHCP server exists. Everything it says has to be a
broadcast, because it has no way to address anything specifically. The
exchange has four steps, remembered as **DORA**:

| Step | Who | What | Addressing |
|---|---|---|---|
| **D**iscover | client | "Is there a DHCP server out there?" | from 0.0.0.0 to 255.255.255.255 — broadcast |
| **O**ffer | server | "You can have 172.16.0.17" | offered to the client |
| **R**equest | client | "Yes, I'll take 172.16.0.17" | **still broadcast** |
| **A**cknowledge | server | "It's yours, here is the lease, gateway and DNS" | to the client |

The step that surprised me is **Request** being a broadcast too. The client
already knows which server it wants, so why shout? Because there may be more
than one DHCP server, and all of them made an offer. Broadcasting the Request
tells the server it chose to commit the address, **and** tells the others
their offers were declined so they can put those addresses back in the pool.
If the Request were unicast, the other servers would keep holding addresses
for a client that is never coming back.

What arrives in the Acknowledge is not just an address. It carries the subnet
mask, the default gateway, the DNS server and the lease time — which is why
getting the DHCP settings right matters as much as getting the address right.

## 2. Why HQ needs a relay and the branches do not

**Routers do not forward broadcasts.** That is not a limitation, it is the
definition of a broadcast domain: the whole point of putting users and servers
in separate VLANs is that a broadcast in one does not reach the other.

This breaks DHCP at HQ. The PCs are in VLAN 10. The DHCP server, SRV-NET, is
at 172.16.0.134 in VLAN 20. A PC broadcasts a Discover, the core switch
receives it on the VLAN 10 SVI, and — behaving correctly as a router — drops
it. The server never hears a thing, and the PC never gets an address.

There are two ways out. Put a DHCP server in every VLAN, which means more
servers to run and more places to make a mistake. Or use a **relay**, which is
what we do:

```
interface Vlan10
 ip helper-address 172.16.0.134
```

`ip helper-address` tells the switch: *when a DHCP broadcast arrives on this
interface, do not drop it — turn it into a unicast packet addressed to
172.16.0.134 and route it there normally.* The server answers the relay, and
the relay passes the answer back to the client.

The relay also fills in a field called **giaddr** (gateway IP address) with the
address of the interface that received the broadcast. That is how the server
knows which subnet the client is on and therefore which pool to use. Without
giaddr the server would see a request arriving from VLAN 20, where it lives,
and hand out a VLAN 20 address to a VLAN 10 PC.

### The relay goes on BOTH cores

```
HQ-CORE1  interface Vlan10  ip helper-address 172.16.0.134
HQ-CORE2  interface Vlan10  ip helper-address 172.16.0.134
```

Only the HSRP **active** core is forwarding traffic for VLAN 10 at any moment,
so only it relays DHCP. But the whole point of HSRP is that the standby takes
over when the active one fails. If the helper address were configured on
HQ-CORE1 only, then the day HQ-CORE1 dies, HSRP would fail over correctly,
existing PCs would keep working — and every PC that rebooted after that would
fail to get an address, with no obvious connection to the switch that died
hours earlier. Configuring both costs one line and removes a failure that
would be very hard to diagnose.

(A detail worth knowing: the giaddr the relay inserts is the SVI's **own**
address, .2 or .3, not the HSRP virtual IP .1. Both are inside
172.16.0.0/25, so the server picks the HQ-USERS pool either way.)

### The branches use local pools instead

Douala and Bafoussam get their addresses from a pool on their own router, not
from SRV-NET over the WAN. The reasoning is D-05: if the tunnel to HQ goes
down and the branch depended on HQ for DHCP, then any PC that rebooted during
the outage would fail to get an address, so the staff would lose their *local*
network as well as their link to head office. A local pool keeps the branch
working on its own LAN whatever happens to the WAN.

**Being honest about the limit of that:** the branch pools hand out
172.16.0.134 as the DNS server, which is at HQ. So during a tunnel outage a
branch PC still gets an address, a mask and a gateway and can talk to other
machines on its own LAN — but name resolution stops working, because the DNS
server is unreachable. Addressing survives the outage; DNS does not. A second
DNS server at each branch would fix it, and is noted as a future improvement
rather than built now.

## 3. DHCP pools

### HQ-USERS — on SRV-NET (Server-PT)

| Setting | Value |
|---|---|
| Pool name | HQ-USERS |
| Served by | SRV-NET (172.16.0.134) |
| Network | 172.16.0.0/25, mask 255.255.255.128 |
| Start IP address | 172.16.0.6 |
| Maximum number of users | 121 |
| Default gateway | 172.16.0.1 (HSRP virtual IP) |
| DNS server | 172.16.0.134 |
| Effective range | 172.16.0.6 – 172.16.0.126 |

**Note on how a PT server expresses a pool.** A Cisco router pool is written
as a whole network with `ip dhcp excluded-address` ranges carved out of it. A
Packet Tracer server does not work that way: it takes a **start address** and
a **maximum number of users**, and hands out that many consecutive addresses.
So instead of excluding .1–.5 we simply start at .6 and allow 121 users, which
ends at .126 — the last usable address before the .127 broadcast. The result
is identical, the expression is different.

Arithmetic check: 6 + 121 − 1 = 126. ✓

The gateway handed out is **the HSRP virtual IP, not either core's real
address**. That is the entire reason the virtual IP exists — the PCs must point
at an address that survives a core switch failing.

### DLA-USERS — on DLA-R1 (router pool)

| Setting | Value |
|---|---|
| Pool name | DLA-USERS |
| Served by | DLA-R1 |
| Network | 172.16.1.0/26, mask 255.255.255.192 |
| Excluded addresses | 172.16.1.1 – 172.16.1.5 |
| Default gateway | 172.16.1.1 (DLA-R1 G0/1.10) |
| DNS server | 172.16.0.134 |
| Effective range | 172.16.1.6 – 172.16.1.62 (57 addresses) |

### BAF-USERS — on BAF-R1 (router pool)

| Setting | Value |
|---|---|
| Pool name | BAF-USERS |
| Served by | BAF-R1 |
| Network | 172.16.1.128/27, mask 255.255.255.224 |
| Excluded addresses | 172.16.1.129 – 172.16.1.133 |
| Default gateway | 172.16.1.129 (BAF-R1 G0/1.10) |
| DNS server | 172.16.0.134 |
| Effective range | 172.16.1.134 – 172.16.1.158 (**25 addresses**) |

Bafoussam is the tight one — 25 addresses for a switch with 24 access ports.
See docs/01 section 8.

### Which VLANs deliberately get no DHCP

| VLAN | Why not |
|---|---|
| 20 SERVERS | servers must keep the same address; DNS records point at them |
| 30 DMZ | same, and SRV-WEB is published by static NAT |
| 99 MANAGEMENT | a switch I need to SSH to when something is broken must be at a known address |
| 999 NATIVE-UNUSED | has no hosts by design |

## 4. DNS

### Domain name

**bank.internal** — see D-15 in docs/02-design-decisions.md.

### Records on SRV-NET (172.16.0.134)

| Name | Type | Address |
|---|---|---|
| app.bank.internal | A | 172.16.0.132 |
| db.bank.internal | A | 172.16.0.133 |
| ns.bank.internal | A | 172.16.0.134 |
| www.bank.internal | A | 172.16.0.180 |

### One thing worth noticing about www

`www.bank.internal` resolves to **172.16.0.180**, the web server's *private*
DMZ address, not its public NAT address.

That is deliberate and it is the right answer for internal users. A staff PC
looking up the company website gets the private address and goes straight to
the DMZ through the internal network. If it got the public address instead,
its traffic would have to leave through the edge router and come back in
through NAT to reach a server sitting a few metres away — a pattern called
"NAT hairpinning" that works but is wasteful and often misconfigured.

People outside the bank never ask our DNS server. They ask public DNS, which
returns the public address, and reach the server through the static NAT in
step 7. The two audiences get different answers because they ask different
servers, which is the normal way this is arranged.

## 5. Server services — least functionality

The principle is **least functionality**: a service that is switched on is a
service that can be attacked, can be misconfigured, and has to be patched.
Anything not needed is turned off. A PT server arrives with several services
enabled by default, so this is a real step and not a formality.

| Server | Address | Services ON | Everything else |
|---|---|---|---|
| SRV-APP | 172.16.0.132 | HTTP, HTTPS | OFF |
| SRV-DB | 172.16.0.133 | **none** | OFF |
| SRV-NET | 172.16.0.134 | DHCP, DNS, Syslog, NTP | OFF |
| SRV-WEB | 172.16.0.180 | HTTP, HTTPS | OFF |

"Everything else" means every PT service not listed — FTP, TFTP, EMAIL, AAA
and any others switched on by default. At build time each server's Services
tab gets checked item by item rather than assumed.

**SRV-APP** hosts a simulated banking application as a web page. Packet Tracer
cannot run a real application, so an HTTP page standing in for the app is the
closest honest approximation.

**SRV-DB runs no services at all.** That looks odd for a database server and is
explained in D-16: PT has no database service to enable. It is modelled as a
host that exists at a known address and is reachable from SRV-APP and from
nowhere else — a property enforced by ACLs in step 7 and **proved by tests**
rather than asserted.

**SRV-WEB** is the public site, reachable from outside by static NAT (step 7).
It is the only server in the DMZ.

## 6. NTP — and why a bank cares

| Setting | Value |
|---|---|
| Time source | SRV-NET, 172.16.0.134 |
| Client command | `ntp server 172.16.0.134` |
| Applied to | every router and switch that has an IP address — see the exceptions below |

Time matters more than it first appears:

- **Log correlation.** When something goes wrong, the only way to reconstruct
  what happened is to line up log entries from several devices. If each device
  has its own idea of the time, the sequence of events cannot be established.
  For a bank investigating a possible fraud or intrusion, that is the
  difference between an answer and a shrug.
- **Evidence.** A log with an unreliable timestamp is weak evidence. Banks are
  regulated and may have to show an auditor when something happened.
- **Crypto.** Certificate validity and some key exchanges depend on both ends
  roughly agreeing what day it is. A device with a wildly wrong clock can fail
  to bring up a secure session for reasons that look nothing like a clock
  problem.

## 7. Syslog

| Setting | Value |
|---|---|
| Collector | SRV-NET, 172.16.0.134 |
| Client command | `logging host 172.16.0.134` |
| Applied to | every router and switch that has an IP address — see the exceptions below |

By default a device keeps its logs in a small buffer in RAM. That buffer is
lost on reload, and it is only readable by logging in to that one device.
Sending logs to a central collector means they survive a reboot, they are all
in one place, and — the point that matters for security — **they are off the
device**. An attacker who gets into a switch can clear its local log; they
cannot easily un-send what has already left.

## 8. ⚠ Two exceptions to "all routers and switches"

Cross-checking against earlier decisions, "every router and switch" cannot be
taken literally.

### HQ-DMZ-SW cannot do NTP or Syslog at all

D-13 says HQ-DMZ-SW deliberately has **no IP address** and is managed over the
console only. A device with no IP address cannot send a syslog message or
contact an NTP server, because both are IP services.

So HQ-DMZ-SW is excluded from sections 6 and 7. This is not an oversight — it
is the cost of D-13, which that decision already states plainly. It is worth
being clear-eyed about it: the switch in the **most exposed zone** of the
network is the one switch whose logs stay local and whose timestamps are
relative to its own uptime. If the DMZ is ever attacked, that is exactly the
device whose logs we would most want, and we will not have them centrally.

That trade-off was accepted knowingly. It should be stated in the report
rather than hidden, and "give HQ-DMZ-SW a management address inside an
isolated out-of-band management network" is the obvious real-world answer if
the budget existed.

### ISP-A and ISP-B are not ours to configure

They simulate the service provider. Pointing them at our syslog and NTP server
would be wrong for two reasons:

1. **They are not under our administrative control.** A real ISP does not log
   to its customer's server.
2. **It could not work anyway.** 172.16.0.134 is a private address inside our
   network. Private addresses are not routed across the internet — that is the
   whole reason the inter-site traffic needs VPN tunnels. An ISP router has no
   path to 172.16.0.134 and the configuration would simply fail.

So sections 6 and 7 apply to: HQ-R1, HQ-R2, DLA-R1, BAF-R1, HQ-CORE1,
HQ-CORE2, HQ-ACC1, HQ-ACC2, HQ-ACC3, DLA-SW1, DLA-SW2, BAF-SW1 — **twelve
devices**.

### And a timing note

The branch devices reach SRV-NET only across the VPN tunnels, so NTP and
Syslog from Douala and Bafoussam stop during a tunnel outage. Logs generated
while the tunnel is down never arrive. Another argument for the local DHCP
pools, and a reason why the devices still keep a local log buffer as a
fallback.

None of section 6 or 7 can be configured until routing works, so this is a
plan for a later layer, not something to apply now.

## 9. Authentication

SSH access to every device uses **local user accounts** configured on the
device itself. Central AAA (RADIUS or TACACS+) is listed as a future
improvement — see D-17.

The details — usernames, password policy, SSH version, key length — belong to
docs/08-security-plan.md and the hardening layer.

Note for later: SSH needs `ip domain-name`, and it should be set to
**bank.internal** so the device's fully-qualified name matches the DNS records
in section 4.

## 10. Future improvements

Things this design would want if it were real, deliberately out of scope:

| Improvement | Why |
|---|---|
| A second DNS server at each branch | so name resolution survives a tunnel outage (section 2) |
| Central AAA (TACACS+) | one place to grant and revoke access — D-17 |
| Out-of-band management for HQ-DMZ-SW | so the DMZ switch can be logged and time-synced without a path from the DMZ into the management VLAN (section 8) |
| A second DHCP server at HQ | SRV-NET is currently a single point of failure for HQ addressing |
| DHCP snooping | to stop a rogue DHCP server on a user port answering before the real one |


## Addition (2026-12-01): email

The brief lists the HQ servers as "web, database and main servers". We
read "main servers" as the banking application plus network services, and
later realised the bank also needs **email** — an internal mail service is
part of what "central banking services" means in practice.

### SRV-MAIL

| Setting | Value |
|---|---|
| Address | 172.16.0.135/28, gateway 172.16.0.129 |
| Services ON | **EMAIL only** (SMTP and POP3) |
| Everything else | OFF — HTTP, HTTPS, TFTP, FTP, SYSLOG, DHCP, DNS, NTP |
| Mail domain | bank.internal |
| Accounts | hq.user, dla.user (lab password only) |

### The two protocols, in plain words

- **SMTP** (Simple Mail Transfer Protocol, TCP port 25) **sends**. A client
  hands a message to the server, and servers pass messages to each other.
- **POP3** (Post Office Protocol version 3, TCP port 110) **collects**. A
  client asks the server for messages waiting in its mailbox.

Mail is therefore not peer-to-peer: DLA-PC01 never talks to HQ-PC01. Both
talk to SRV-MAIL. That is why one ACL rule pair, to one host, covers the
whole bank's email.

### DNS record added on SRV-NET

| Name | Type | Address |
|---|---|---|
| mail.bank.internal | A | 172.16.0.135 |

The clients are configured with the **name**, not the address, so the mail
server could be moved without touching any PC.
