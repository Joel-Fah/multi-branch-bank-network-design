Screenshots 06-14 (retaken in the final network state)

06-dhcp-ipconfig-hq-pc01.png  HQ-PC01 ipconfig /all: 172.16.0.11 /25, gateway
                              172.16.0.1 (HSRP virtual IP), DHCP server and
                              DNS 172.16.0.134.
07-dns-nslookup.png           nslookup www.bank.internal -> 172.16.0.180
                              (private DMZ address, split-horizon DNS).
08-douala-browser-app.png     DLA-PC01 browses http://app.bank.internal through
                              the encrypted tunnel; custom SRV-APP page.
09-ipsec-esp-decrypts-dla-r1.png
                              Decision log at DLA-R1 for an OSPF hello from
                              HQ-R2 (203.0.113.6 -> 203.0.113.10): steps 3-4
                              "ESP receives a ESP PDU ... decrypts it", then the
                              GRE header is removed (Tunnel2). Same tunnel as
                              03/04 (captured before IPsec): before vs after.
                              Cropped to the PDU window (full-window capture
                              showed a local path and the taskbar).
10-acl-ping-blocked-douala.png
                              DLA-PC01 ping 172.16.0.132: "Destination host
                              unreachable" from 172.16.2.6 = HQ-CORE2's routed
                              link, so HQ-CORE2's copy of SERVERS-PROTECT did
                              the filtering. Pairs with 08.
11-internet-pc-website.png    INTERNET-PC loads http://203.0.113.2 (static NAT
                              to SRV-WEB 172.16.0.180). Default PT page.
12-ssh-admin-success.png      HQ-ADMIN (172.16.0.151) ssh -l admin 172.16.0.148:
                              banner, HQ-ACC1#, privilege level 15.
13-ssh-user-refused.png       HQ-PC01 (user VLAN) same command: "% Connection
                              refused by remote host", no password prompt.
14-email-douala-to-hq.png     DLA-PC01 sends to hq.user@bank.internal (DNS
                              resolves mail.bank.internal -> 172.16.0.135),
                              HQ-PC01 receives it via POP3 (test S5).
