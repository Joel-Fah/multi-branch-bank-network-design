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

## The one-line comparison, as the event list itself labels it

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
