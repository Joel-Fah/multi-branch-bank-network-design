# 802.1Q and inter-VLAN routing — text evidence

Captured 2026-12-14 from the running network (`pkt/phase-13-departments.pkt`).
These are the command outputs the report quotes; the frame-level screenshots
are listed in the checklist at the end.

---

## 1. A core switch — HQ-CORE1

```
HQ-CORE1# show interfaces trunk

Port        Mode         Encapsulation  Status        Native vlan
Fa0/1       on           802.1q         trunking      999
Fa0/2       on           802.1q         trunking      999
Fa0/3       on           802.1q         trunking      999
Fa0/23      on           802.1q         trunking      999
Fa0/24      on           802.1q         trunking      999

Port        Vlans allowed on trunk
Fa0/1       10-12,99,999
Fa0/2       10-12,99,999
Fa0/3       10-12,99,999
Fa0/23      10-12,20,99,999
Fa0/24      10-12,20,99,999

Port        Vlans in spanning tree forwarding state and not pruned
Fa0/1       10,11,12,99,999
Fa0/2       10,11,12,99,999
Fa0/3       10,11,12,99,999
Fa0/23      10,11,12,20,99,999
Fa0/24      10,11,12,20,99,999
```

Three things to read here:

- **`Encapsulation 802.1q`** on every trunk. This is the tagging standard
  itself — the switch adds a 4-byte tag to each frame saying which VLAN it
  belongs to, so one cable can carry several VLANs without mixing them.
- **`Native vlan 999`** everywhere. One VLAN per trunk travels *untagged*,
  and we deliberately made it an empty one (section 12.1 of the report).
- **The two allowed lists differ, and that is the point.** The access
  trunks `Fa0/1–3` carry `10-12,99,999`, while the inter-core trunks
  `Fa0/23–24` also carry **20**. Servers live only on the cores, so VLAN 20
  never needs to reach an access switch. Fewer VLANs on a trunk is less
  that can go wrong, and less an attacker can reach.

## 2. An access switch — HQ-ACC1

```
HQ-ACC1# show interfaces trunk

Port        Mode         Encapsulation  Status        Native vlan
Gig0/1      on           802.1q         trunking      999
Gig0/2      on           802.1q         trunking      999

Port        Vlans allowed on trunk
Gig0/1      10-12,99,999
Gig0/2      10-12,99,999

Port        Vlans in spanning tree forwarding state and not pruned
Gig0/1      10,11,12,99,999
Gig0/2      none
```

**Both uplinks are configured identically; only one forwards.** `Gi0/1`
carries all five VLANs, `Gi0/2` carries **none** — it is the Alternate port
Spanning Tree is holding in reserve, the amber one in the topology figure.
The allowed list says what a trunk *may* carry; spanning tree decides what
it *does* carry. A trunk can be perfectly configured and still be passing
nothing, which is why both columns are worth reading.

## 3. The branch — DLA-SW1, the other end of the router-on-a-stick link

```
DLA-SW1# show interfaces trunk

Port        Mode         Encapsulation  Status        Native vlan
Gig0/1      on           802.1q         trunking      999
Gig0/2      on           802.1q         trunking      999

Port        Vlans allowed on trunk
Gig0/1      10-12,99,999
Gig0/2      10-12,99,999
```

`Gi0/1` is the single cable to DLA-R1 that carries **every** Douala VLAN.
Both forward here, because DLA-SW1 is the root and DLA-SW2 hangs off it.

## 4. The router's side of that one cable — DLA-R1

```
interface GigabitEthernet0/1
 description Trunk to DLA-SW1 (router-on-a-stick)
 no ip address
!
interface GigabitEthernet0/1.10
 description Douala users VLAN 10
 encapsulation dot1Q 10
 ip address 172.16.1.1 255.255.255.224
 ip nat inside
!
interface GigabitEthernet0/1.11
 description Douala HR-ADMIN
 encapsulation dot1Q 11
 ip address 172.16.1.33 255.255.255.240
 ip nat inside
!
interface GigabitEthernet0/1.12
 description Douala IT
 encapsulation dot1Q 12
 ip address 172.16.1.49 255.255.255.240
 ip nat inside
!
interface GigabitEthernet0/1.99
 description Douala management VLAN 99
 encapsulation dot1Q 99
 ip address 172.16.1.65 255.255.255.248
 ip nat inside
!
interface GigabitEthernet0/1.999
 description Native VLAN - deliberately no address
 encapsulation dot1Q 999 native
 no ip address
```

This is the whole idea of router-on-a-stick in one page:

- **The physical interface has no IP address.** It is not a routed port; it
  is a trunk. All the addressing lives on the sub-interfaces.
- **Each sub-interface claims one VLAN tag** with `encapsulation dot1Q
  <id>`, and holds the gateway address for that department's subnet. Four
  gateways on one cable.
- **`.999` carries `native` and no address.** It exists only so the router
  and the switch agree about which VLAN arrives untagged. Give it an
  address and you would have put a gateway in the VLAN you chose precisely
  because it is empty.
- **Four different masks on one cable:** `/27` for OPERATIONS, `/28` for
  HR-ADMIN and IT, `/29` for management. The sub-interface is where the
  VLSM plan from Part I meets the hardware.

## 5. The routing evidence

```
DLA-PC02> tracert 172.16.1.6
  1   0 ms   0 ms   0 ms   172.16.1.33
  2   *      0 ms   0 ms   172.16.1.6
```

DLA-PC02 is in VLAN 11 at 172.16.1.34; DLA-PC01 is in VLAN 10 at
172.16.1.6. They sit on **the same switch**, a metre apart, and the packet
still goes up to the router and back: **hop 1 is 172.16.1.33**, the
HR-ADMIN sub-interface. The frame left tagged VLAN 11 and returned tagged
VLAN 10, over the same physical cable, in opposite directions.

```
HQ-PC02> tracert 172.16.0.6
  1   0 ms   0 ms   0 ms   172.16.0.66
  2   0 ms   0 ms   9 ms   172.16.0.6
```

The same journey at HQ, where the routing is done by an SVI on the core
rather than a sub-interface on a router. **Hop 1 is 172.16.0.66, not
172.16.0.65.** HQ-PC02's configured gateway is `.65`, the HSRP virtual
address — but a router replies from the **real address of the interface it
used**. The virtual address is what clients *address*; it is not what
answers. Seeing `.65` here would have meant something unexpected.

---

## 6. The frame-level screenshots (15–19)

All from `pkt/phase-13-departments.pkt`, pinging **DLA-PC02** (HR-ADMIN,
VLAN 11, 172.16.1.34) → **DLA-PC01** (OPERATIONS, VLAN 10, 172.16.1.6).
Both PCs hang off **DLA-SW1**; the routing is done by DLA-R1 on the single
`G0/1` trunk.

⚠ **Packet Tracer does not label the VLAN "VLAN ID".** It shows the
**TCI** field in hex — `TCI:0x000b` is VLAN 11 and `TCI:0x000a` is VLAN 10.
The low 12 bits of the Tag Control Information field are the VLAN
identifier; the other 4 are priority and the drop-eligible bit, which are
zero here.

| # | File | Device / point | What it shows |
|---|---|---|---|
| 15 | `15-access-port-untagged.png` | DLA-SW1, inbound from the access port | **Ethernet II**, no tag at all |
| 16 | `16-trunk-tagged-vlan11.png` | DLA-R1, inbound from the trunk | **Ethernet 802.1q**, TPID `0x8100`, **TCI `0x000b`** |
| 17 | `17-trunk-tagged-vlan10.png` | DLA-SW1, inbound from DLA-R1 | The routed request coming back **down** the same cable, **TCI `0x000a`** |
| 17b | `17b-trunk-reply-tagged-vlan11.png` | DLA-SW1, inbound from DLA-R1 | The echo **reply**, **TCI `0x000b`** |
| 18 | `18-tracert-dla-pc02-to-pc01.png` | DLA-PC02 command prompt | hop 1 = `172.16.1.33` |
| 19 | `19-tracert-hq-pc02-to-pc01.png` | HQ-PC02 command prompt | hop 1 = `172.16.0.66` |

### 15 and 16 are the same packet; 17 and 17b are not

**15 and 16 are one frame at two points**, and the IP header proves it:
both carry **ID `0x0007`** and ICMP **sequence 2**. Between the access port
and the trunk the switch has added the tag and nothing else — same
addresses, same TTL 255, same payload.

**17 and 17b come from a later run of the same ping** (IP ID `0x001a`,
ICMP sequence 21). We say so rather than presenting all four as one
journey, because they are not: stepping a single PDU all the way through
and capturing every point cleanly was not what happened, and claiming
otherwise would be the kind of tidy story that is not quite true.

It costs nothing, because what 17 demonstrates does not depend on being
the same packet as 16 — it is about what a *router* does to *any* packet
it routes.

### What 16 → 17 shows: the work a router actually does

Put the two side by side. The IP addresses are identical — `172.16.1.34 →
172.16.1.6` in both. Everything around them changed:

| Field | 16 (up the trunk) | 17 (back down) | Why |
|---|---|---|---|
| VLAN tag | TCI `0x000b` (11) | TCI `0x000a` (10) | The destination is in VLAN 10 |
| TTL | 255 | **254** | A router decrements it. This is the single clearest sign a packet was *routed* and not merely switched |
| Source MAC | DLA-PC02 | **DLA-R1** (`...A102`) | The router is the new sender on this hop |
| Dest MAC | DLA-R1 (`...A102`) | **DLA-PC01** (`0001.C7B4.B077`) | Resolved by ARP in VLAN 10 |
| Source/dest IP | .34 → .6 | .34 → .6 | **Unchanged** — routing does not rewrite addresses; that is what NAT does |

That table is the whole difference between switching and routing in one
exchange. Layer 2 is rewritten hop by hop; layer 3 is carried end to end.

### What 17 and 17b show together

Both are captured on **the same cable** — DLA-R1 `G0/1` ↔ DLA-SW1 `Gi0/1`
— in the same exchange, and they carry **different tags**: `0x000a` for the
request heading to DLA-PC01 in VLAN 10, `0x000b` for the reply heading back
to DLA-PC02 in VLAN 11.

The tag is not a property of the cable, or of the direction. It is decided
by **which VLAN the frame is being delivered into**. One physical link,
four VLANs, each frame labelled with where it is going — that is
router-on-a-stick, and this pair is the clearest single picture of it in
the project.
