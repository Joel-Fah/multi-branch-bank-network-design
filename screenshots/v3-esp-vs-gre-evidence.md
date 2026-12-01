# V3 — evidence that the Douala tunnel is encrypted and the Bafoussam one is not

Captured 2026-11-30 in Packet Tracer **Simulation mode**, while only the
HQ-R1 <-> DLA-R1 tunnel had its crypto map applied. Bafoussam was still
plain GRE, so the two sites give a true before/after comparison **in the
same capture, at the same moment**.

The traffic is the OSPF hello that each tunnel carries every 10 seconds.
No artificial ping was needed: the tunnels generate their own evidence.

> **Why this file instead of a screenshot.** On Linux the Packet Tracer MCP
> cannot open or capture PT's Simulation panel or its "PDU Details" window
> ("presenting in PT's GUI only works on Windows"), so `pt_screenshot` only
> ever returns the topology canvas (`v3-simulation-canvas.png`). The text
> below is the **same content** as the PDU Details panel - it is what
> `pt_read_packet_trace` returns, which the MCP documents as "the same text
> as the PDU Details panel of its GUI". See docs/03 for the limitation.

---

> ## ⚠ CORRECTION (2026-12-01) — read this before the table below
>
> The table below reads the Simulation event list's **Type** and
> **Destination** columns and treats `IPsec` as "encrypted" and `OSPF` as
> "plaintext". **That inference is not sound, and the table is kept only
> as a record of what was originally written.**
>
> Re-running the capture on a cold load of the canary file showed PT
> labelling an **encrypted** packet as `OSPF` with destination
> `224.0.0.5`:
>
> - Frame 116 at DLA-R1 is an OSPF hello on **Tunnel1**. Its decision log
>   says `ESP encrypts the received packet`. It is encrypted.
> - The very same packet appears at ISP-A (frame 117, identical sim_time)
>   labelled **`OSPF` / `224.0.0.5`** — exactly the labelling we had
>   claimed meant "plaintext".
> - A later Tunnel1 packet (frame 172) *was* labelled `IPsec` /
>   `203.0.113.2`.
>
> So PT labels the same kind of packet inconsistently, and the Type column
> **cannot** be used to decide whether traffic is encrypted.
>
> **The only trustworthy evidence is the per-layer decision log**, which
> states in words whether ESP was applied. The corrected proof is in the
> section "The sound proof" at the end of this file. The conclusion did
> not change — the Douala tunnel really is encrypted — but the original
> reasoning was weak and the corrected one is not.

---

## The one-line comparison, as the event list itself labels it
### (kept for the record — see the correction above)

| Link | Frame | Source shown | Destination shown | **Type** |
|---|---|---|---|---|
| **ISP-A** (Douala, encrypted) | 31 | DLA-R1 | **203.0.113.2** | **IPsec** |
| **ISP-A** (Douala, encrypted) | 36 | HQ-R1 | **203.0.113.10** | **IPsec** |
| **ISP-B** (Bafoussam, plain) | 42 | BAF-R1 | **224.0.0.5** | **OSPF** |
| **ISP-B** (Bafoussam, plain) | 62 | HQ-R2 | **224.0.0.5** | **OSPF** |

This single table is the whole point of the VPN.

On the **encrypted** link the only addresses an eavesdropper can read are
the two **public** ones, 203.0.113.10 and 203.0.113.2, and the only thing
they learn is "these two routers exchange ESP". The inner protocol is not
identifiable: PT labels the frame `IPsec`.

On the **plaintext** link the frame is labelled `OSPF` and the destination
shown is **224.0.0.5** - the inner OSPF multicast address, lifted straight
out of the GRE payload. An eavesdropper on that link learns which routing
protocol the bank runs and can read its contents.

---

## Encrypted path, step by step

### 1. HQ-R1 wraps the hello (frame 20) - three layers of encapsulation

```
L3 out  The device multicasts out an OSPF Hello packet on Tunnel1.
L3 out  The device encapsulates the data into an IP packet.
L3 out  The device sets the TTL on the packet.
L3 out  The destination IP address is a broadcast or multicast address.
        The device sets the destination address as the next-hop.
L3 out  The packet received on Tunnel1 needs to be encapsulated in GRE.
L3 out  The packet received is encapsulated in GRE.
L3 out  The device encapsulates the data into an IP packet.
L3 out  The traffic is interesting traffic and needs to be encrypted
        and encapsulated in IPSec PDUs.
L3 out  The packet is getting encrypted and encapsulated in IPSec PDUs.
L3 out  ESP encrypts the received packet.
L3 out  The device encapsulates the data into an IP packet.
L3 out  The device looks up the destination IP address in the CEF table.
L3 out  The CEF table has an entry for the destination IP address.
L3 out  An IPSEC (ESP/AH) message is sending out of GigabitEthernet0/0.
L1 out  GigabitEthernet0/0 sends out the frame.
```

Read that as the onion it is: **OSPF hello -> IP -> GRE -> IP -> ESP -> IP
-> Ethernet.** The line `The traffic is interesting traffic` is the crypto
ACL matching: this is the router deciding that this particular GRE packet
is one we said to protect.

### 2. ISP-A forwards it (frame 21) - what the outsider sees

```
L1 in   GigabitEthernet0/0 receives the frame.
L2 in   The frame's destination MAC address matches the receiving port's...
L2 in   The device decapsulates the PDU from the Ethernet frame.
L3 in   The device looks up the destination IP address in the CEF table.
L3 out  The CEF table has an entry for the destination IP address.
L3 out  The device decrements the TTL on the packet.
L3 out  An IPSEC (ESP/AH) message is sending out of GigabitEthernet0/1.
L1 out  GigabitEthernet0/1 sends out the frame.
```

**There is no OSPF line and no GRE line anywhere in this log.** ISP-A reads
the outer IP header, decrements the TTL and forwards. It never sees what is
inside, because it cannot. That is the proof.

### 3. DLA-R1 unwraps it (frame 22) - the onion in reverse

```
L3 in   ESP receives a ESP PDU which requires to be authenticated and decrypted.
L3 in   ESP finds a matching SPI for the encrypted packet and decrypts it.
L3 in   The device looks up the destination IP address in the CEF table.
L3 in   The GRE header of the packet is removed and sent to port Tunnel1.
L3 in   The packet received on Tunnel1 sent up to upper OSI layers.
L3 in   The device receives an OSPF packet.
L3 in   The OSPF packet is a Hello packet.
L3 in   The Hello packet is from an existing neighbor. The device resets
        the timers for this neighbor.
```

`finds a matching SPI` is the security association doing its job: the SPI in
the ESP header selects which key to decrypt with.

---

## Plaintext path - ISP-B forwarding Bafoussam's hello (frame 42)

```
L1 in   GigabitEthernet0/1 receives the frame.
L2 in   The frame's destination MAC address matches the receiving port's...
L2 in   The device decapsulates the PDU from the Ethernet frame.
L3 in   The device looks up the destination IP address in the CEF table.
L3 out  The CEF table has an entry for the destination IP address.
L3 out  The device decrements the TTL on the packet.
L2 out  The next-hop IP address is in the adjacency table...
L1 out  GigabitEthernet0/2 sends out the frame.
```

Mechanically this looks like ISP-A's log - a router forwards a packet the
same way either way. The difference is in **what the frame is**, which the
event list states for us: this one is typed `OSPF` with destination
`224.0.0.5`, while the Douala one is typed `IPsec` with destination
`203.0.113.2`.

---

## Honest limits of this capture

1. **The inner address we can show is `224.0.0.5`, not a `172.16.x.x`
   unicast.** The PCs and servers have no IP addresses yet - DHCP and the
   server services are later layers - so there is no user traffic to put
   inside the tunnel. The only tunnel traffic that exists right now is OSPF,
   whose inner destination is a multicast. The principle is identical, and
   `224.0.0.5` is just as much "inner content that should not have been
   readable", but the demonstration will be more convincing re-done with a
   PC-to-server ping after the DHCP layer. Added to docs/04 as **V3b**.
2. **We could not capture PT's PDU Details window as an image** on Linux
   (see the note at the top). The text above is that window's content.
3. Frame numbers are indices in this particular simulation run and will
   differ if the capture is repeated.


---

# The sound proof (2026-12-01, cold load of phase-07-ipsec-canary.pkt)

This replaces the Type-column reasoning above. It compares **Tunnel1 and
Tunnel2 on the same router, leaving the same physical interface**, which
removes every variable except the crypto ACL.

DLA-R1 has two tunnels, both sourced from GigabitEthernet0/0:

- **Tunnel1 → 203.0.113.2 (HQ-R1)** — matched by `VPN-TO-HQ-R1`, so it
  should be encrypted.
- **Tunnel2 → 203.0.113.6 (HQ-R2)** — *not* matched, so it should stay in
  the clear.

## Tunnel1 outbound (frame 116) — ESP applied

```
The device multicasts out an OSPF Hello packet on Tunnel1.
The device encapsulates the data into an IP packet.
The packet received on Tunnel1 needs to be encapsulated in GRE.
The packet received is encapsulated in GRE.
The device encapsulates the data into an IP packet.
The traffic is interesting traffic and needs to be encrypted
    and encapsulated in IPSec PDUs.
The packet is getting encrypted and encapsulated in IPSec PDUs.
ESP encrypts the received packet.
The device encapsulates the data into an IP packet.
An IPSEC (ESP/AH) message is sending out of GigabitEthernet0/0.
GigabitEthernet0/0 sends out the frame.
```

## Tunnel2 outbound (frame 137) — no ESP anywhere

```
The device multicasts out an OSPF Hello packet on Tunnel2.
The device encapsulates the data into an IP packet.
The packet received on Tunnel2 needs to be encapsulated in GRE.
The packet received is encapsulated in GRE.
The device encapsulates the data into an IP packet.
The next-hop IP address is in the adjacency table...
GigabitEthernet0/0 sends out the frame.
```

**Same router. Same interface. Same second. One has `ESP encrypts the
received packet` and the other does not.** The only difference between
them is whether the crypto ACL matched. That is the cleanest possible
demonstration that the ACL is doing exactly its job, and it is far better
evidence than the ISP-A/ISP-B comparison we started with.

## The return direction confirms it from the other side

Inbound from HQ-R1 over Tunnel1 (frame 150) — decrypted, then unwrapped:

```
ESP receives a ESP PDU which requires to be authenticated and decrypted.
ESP finds a matching SPI for the encrypted packet and decrypts it.
The GRE header of the packet is removed and sent to port Tunnel1.
The device receives an OSPF packet.
```

Inbound from HQ-R2 over Tunnel2 (frame 162) — no decryption step at all:

```
The GRE header of the packet is removed and sent to port Tunnel2.
The device receives an OSPF packet.
```

`finds a matching SPI` is the security association selecting the right key.
Tunnel2 has no SA and needs none.

## Supporting counters

`show crypto ipsec sa` on DLA-R1, read twice with pings in between:

| | first | second |
|---|---|---|
| `#pkts encaps` | 42 | **49** |
| `#pkts decaps` | 47 | **54** |

Both climbing. The SPIs (`0x3BACE1FB` in, `0x60DD8DAC` out) are **new** —
they were renegotiated after the cold boot, not carried over from the
previous session.

## A trap this leaves behind

On the DLA-R1 ↔ ISP-A link, **plaintext GRE legitimately exists**: it is
Tunnel2 traffic to HQ-R2 (`203.0.113.10 → 203.0.113.6`), which we have
deliberately not encrypted yet. Anyone capturing on that link will see a
mixture, and it is easy to grab a Tunnel2 frame and conclude the VPN is
broken.

**How to tell them apart:** check the outer destination.
`→ 203.0.113.2` is the encrypted canary tunnel; `→ 203.0.113.6` is the
not-yet-encrypted Tunnel2. And whatever the Type column says, open the
decision log and look for `ESP encrypts`.

---

# After the full rollout (2026-12-01) — all four tunnels encrypted

The Tunnel1-vs-Tunnel2 comparison above no longer works as a control,
because **both** tunnels are now encrypted. That is the point of the
rollout, so the proof changes shape: instead of comparing two tunnels at
one moment, we compare **one tunnel before and after**.

## DLA-R1, inbound from HQ-R2 on Tunnel2

**Before** (when Tunnel2 was still plaintext):

```
The device looks up the destination IP address in the CEF table.
The GRE header of the packet is removed and sent to port Tunnel2.
The packet received on Tunnel2 sent up to upper OSI layers.
The device receives an OSPF packet.
```

**After:**

```
The device looks up the destination IP address in the CEF table.
ESP receives a ESP PDU which requires to be authenticated and decrypted.
ESP finds a matching SPI for the encrypted packet and decrypts it.
The device looks up the destination IP address in the CEF table.
The GRE header of the packet is removed and sent to port Tunnel2.
The packet received on Tunnel2 sent up to upper OSI layers.
The device receives an OSPF packet.
```

Two ESP lines appear where there were none, on the same tunnel, on the
same router. Nothing else in the path changed.

## Real user traffic, not just routing protocol traffic

Better evidence than an OSPF hello, because it is traffic a user would
actually generate. BAF-SW1's VLAN 99 management SVI (**172.16.1.162**)
pinging HQ-CORE1, as processed by BAF-R1:

```
GigabitEthernet0/1 receives the frame.
The subinterface GigabitEthernet0/1.99 accepts frames from this VLAN.
The device de-encapsulates the PDU from an IEEE 802.1Q frame.
The routing table finds a routing entry to the destination IP address.
The destination network can be reached via 172.16.2.17.
The packet received on Tunnel1 needs to be encapsulated in GRE.
The packet received is encapsulated in GRE.
The traffic is interesting traffic and needs to be encrypted
    and encapsulated in IPSec PDUs.
ESP encrypts the received packet.
An IPSEC (ESP/AH) message is sending out of GigabitEthernet0/0.
```

and the echo reply returning, decrypted and delivered back to the LAN:

```
ESP receives a ESP PDU which requires to be authenticated and decrypted.
ESP finds a matching SPI for the encrypted packet and decrypts it.
The GRE header of the packet is removed and sent to port Tunnel1.
The device encapsulates the PDU into an IEEE 802.1Q frame.
GigabitEthernet0/1 sends out the frame.
```

A full round trip of a **172.16.x.x unicast between two real devices**,
encrypted in both directions. This partly answers the V3b caveat; V3b
stays open for a PC-to-server test once DHCP and the servers exist.

## At ISP-A: nothing but public addresses

All four tunnels, both directions, as seen by the ISP:

```
HQ-R2  -> 203.0.113.10        HQ-R1  -> 203.0.113.10
DLA-R1 -> 203.0.113.6         DLA-R1 -> 203.0.113.2
BAF-R1 -> 203.0.113.2         HQ-R1  -> 203.0.113.14
```

**The plaintext GRE trap described above is now gone**: there is no longer
any unencrypted tunnel traffic on the ISP links, so a capture there cannot
pick up a misleading frame.

## The Type column quirk, confirmed a second time

Even with every tunnel encrypted, frames still appear in the event list
typed `OSPF` with destination `224.0.0.5` — the frame quoted at the top of
this section is labelled exactly that way, while its own decision log
shows ESP decrypting it.

**This is now confirmed twice, in opposite directions.** Read the decision
log. Never the Type column.
