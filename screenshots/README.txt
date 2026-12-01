Screenshots taken in the Packet Tracer GUI

01-topology-final.png
   Final logical topology (HQ-ADMIN placed left of HQ-ACC1, no cable crossings).
   Amber markers = ports blocked by Spanning Tree (access uplinks to HQ-CORE2,
   one inter-core link), as designed with HQ-CORE1 as root.

02-stp-bpdu-dla-sw2-root-dla-sw1.png
   Spanning Tree BPDU received by DLA-SW2. Root ID 4106 = DLA-SW1's priority
   (4096) + VLAN 10; TCI 0x000a = VLAN 10. Confirms DLA-SW1 is the root.

03-gre-without-ipsec-osi-dla-r1.png
04-gre-without-ipsec-pdu-details-dla-r1.png
   A GRE tunnel packet (HQ-R2 -> DLA-R1) captured BEFORE IPsec was applied.
   Every layer is readable: outer IP 203.0.113.6 -> 203.0.113.10 (protocol 47,
   GRE), GRE header, inner IP 172.16.2.13 -> 224.0.0.5 (protocol 89, OSPF),
   OSPF Hello. Shows that GRE alone hides nothing.

05-f2b-hq-admin-continuous-ping-core1-failure.png
   Test F2b: continuous ping from HQ-ADMIN to SRV-NET (172.16.0.134) while all
   HQ-CORE1 ports were shut. 6 replies lost (~6-7 s, matches the HSRP Vlan99
   failover logged at +7.0 s); no loss when HQ-CORE1 took over again.

Not included (on purpose): two GRE captures taken while Packet Tracer had the
pre-IPsec snapshot open by mistake (they wrongly suggested the canary tunnel
was unencrypted), older topology versions, and HQ-CORE1's physical view.
