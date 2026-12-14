Screenshots 15-19: 802.1Q tagging and inter-VLAN routing (phase-13-departments.pkt)

Ping DLA-PC02 (HR, VLAN 11, 172.16.1.34) -> DLA-PC01 (OPS, VLAN 10, 172.16.1.6),
both on DLA-SW1, routed by DLA-R1 (router-on-a-stick on G0/1).

15-access-port-untagged.png
   Run 1 (IP ID 0x0007, ICMP seq 2). At DLA-SW1, inbound from DLA-PC02's access
   port: Ethernet II, NO 802.1Q tag. Dest MAC 00D0.58A9.A102 = DLA-R1 (the PC
   sends to its gateway because .6 is on another subnet). TTL 255.
16-trunk-tagged-vlan11.png
   Run 1, SAME packet as 15 (IP ID 0x0007). At DLA-R1, inbound from the trunk:
   Ethernet 802.1q, TPID 0x8100, TCI 0x000b = VLAN 11.
17-trunk-tagged-vlan10.png
   Run 2 (IP ID 0x001a, ICMP seq 21). At DLA-SW1, inbound from DLA-R1: the
   routed request coming back DOWN the same cable, TCI 0x000a = VLAN 10.
   Compared with 16: same IP addresses (.34 -> .6), TTL 255 -> 254, MACs
   rewritten (src router A102, dst DLA-PC01 0001.C7B4.B077), tag 11 -> 10.
   Not the same packet as 15/16 (later run of the same ping).
17b-trunk-reply-tagged-vlan11.png
   Run 2, the echo REPLY (ICMP type 0x00, .6 -> .34) coming down the trunk to
   the HR PC: TCI 0x000b = VLAN 11. Pairs with 17: same cable, same exchange,
   tag depends on the destination VLAN.
18-tracert-dla-pc02-to-pc01.png
   tracert 172.16.1.6 from DLA-PC02: hop 1 172.16.1.33 (DLA-R1 G0/1.11),
   hop 2 172.16.1.6.
19-tracert-hq-pc02-to-pc01.png
   tracert 172.16.0.6 from HQ-PC02 (HR): hop 1 172.16.0.66 = HQ-CORE1's real
   Vlan11 address, not the HSRP VIP .65 (routers reply from their own interface).
