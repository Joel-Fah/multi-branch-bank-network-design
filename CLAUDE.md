# Multi-branch bank network — Packet Tracer course project

## Context
Course: Network Design and Implementation. Main learning goal: subnetting
(VLSM) and justifying every design choice. Sites:
- HQ Yaoundé: 60 PCs + web, database, main servers. Redundant connectivity.
- Douala branch: 30 PCs, banking application (clients of central servers).
- Bafoussam branch: 20 PCs, banking application (clients of central servers).
Requirements: secure inter-site communication, access to central banking
services, automatic IP allocation, secure remote connectivity, HQ redundancy.

## Design (current draft — see docs/02-design-decisions.md)
- Hub-and-spoke WAN, HQ as hub; ISP simulated with router(s) using
  documentation ranges (203.0.113.0/24, 198.51.100.0/24).
- Site-to-site IPsec to HQ; preferred: GRE over IPsec carrying OSPF.
  Fallback: plain IPsec + static/floating static routes. Test early.
- HQ redundancy: 2 edge routers (2 ISP links), 2 core multilayer switches,
  EtherChannel between cores, HSRP for user VLAN gateways, Rapid PVST+ with
  root aligned to HSRP active, access switches dual-uplinked.
- DHCP: server-based for HQ VLANs; router pools at branches (resilience).
- Servers in their own VLAN; public web server in a DMZ with static NAT;
  extended ACLs limit branch access to required services only.
- Remote connectivity: SSH-only management + management VLAN (baseline).
  Teleworker remote-access VPN: TO BE DECIDED.
- Devices: Cisco 2911 routers (enable securityk9 license for IPsec),
  3650-24PS core (add the power supply module in the Physical tab!),
  2960-24TT access, Server-PT servers.
- Number of PCs placed per VLAN: TO BE DECIDED (full count vs representative
  sample, pending lecturer's answer). Subnets are sized for the full count
  regardless.

## Rules for working with me
1. I am learning. Before applying any configuration, show me the IOS commands,
   explain what each block does and why, then wait for my "go".
2. NEVER use pt_full_build, pt_plan_topology or any automatic addressing for
   the real project. Addresses come ONLY from docs/01-addressing-plan.md. If
   the plan seems wrong or incomplete, stop and tell me; don't improvise.
3. Build in layers and verify each before moving on: devices & cabling →
   VLANs/trunks → inter-VLAN routing → HSRP/STP/EtherChannel → ISP & WAN
   addressing → routing → VPN tunnels → DHCP → server services → NAT/ACLs →
   hardening & SSH → remote access.
4. After each layer: run verification (ping, show commands, pt_* read tools),
   save a .pkt snapshot in pkt/, back up configs to configs/, append to
   docs/03-implementation-log.md (what, why, problems, fixes), update
   docs/04-test-plan.md, then git commit with a clear message.
5. Ask before using pt_send_raw or anything that runs arbitrary JavaScript in PT.
6. When Packet Tracer can't do something (real database, real banking app,
   rejected IOS commands), document it as a limitation with the workaround.
7. Keep explanations in plain English, and point out subnetting subtleties
   when they come up — they're the core of my grade.
