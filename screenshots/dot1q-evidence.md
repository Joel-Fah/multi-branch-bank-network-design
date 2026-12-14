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
