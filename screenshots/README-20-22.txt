Screenshots 20-22: the data itself is encrypted (phase-13-departments.pkt)

20-esp-encrypts-dla-r1.png
   Ping DLA-PC01 (172.16.1.6) -> HQ PC (172.16.0.9; PT labels it HQ-PC01:
   verify the PC's current address). At DLA-R1, OSI Model:
   In  = original packet, 172.16.1.6 -> 172.16.0.9, ICMP type 8, arrived with a
         Dot1q header (tagged, from the router-on-a-stick trunk).
   Out = 203.0.113.10 -> 203.0.113.2 only, plain Ethernet II on G0/0.
   Steps 4-5 GRE encapsulation, 7 "interesting traffic ... needs to be
   encrypted", 9 "ESP encrypts the received packet", 13 IPsec message sent
   out of G0/0.
21-isp-a-outer-header-only.png
   Same ping at ISP-A (the provider): only the outer header 203.0.113.10 ->
   203.0.113.2; steps: CEF lookup, TTL decremented, "An IPSEC (ESP/AH) message
   is sending out". No ICMP, no private addresses.
22-ssh-packet-encrypted.png
   HQ-ADMIN (172.16.0.151) -> HQ-ACC1 (172.16.0.148), TCP destination port 22.
   At HQ-ACC1, inbound: the SSH section contains only ENCRYPTED DATA.
