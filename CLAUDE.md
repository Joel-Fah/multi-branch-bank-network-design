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
  Teleworker remote-access VPN: designed on paper, NOT built (D-23).
- Devices: Cisco 2911 routers (enable securityk9 license for IPsec),
  3560-24PS core multilayer switches, 2960-24TT access, Server-PT servers.
- Number of PCs placed per VLAN: 2 representative PCs per access switch,
  plus HQ-ADMIN (D-24). Subnets are sized for the full 110 computers
  regardless.

## Rules for working with me
1. I am learning. Before applying any configuration, show me the IOS commands,
   explain what each block does and why, then wait for my "go".
2. NEVER use pt_full_build, pt_plan_topology or any automatic addressing for
   the real project. Addresses come ONLY from docs/01-addressing-plan.md. If
   the plan seems wrong or incomplete, stop and tell me; don't improvise.
3. I do the subnetting calculations myself. Never fill in numbers I am supposed
   to compute (VLAN IDs, interface IPs, ranges). When I ask you to check my
   work, explain any mistake rather than silently correcting it.
   When I say numbers were verified with my tutor, that is my approval to
   write them into the docs.
4. Build in layers and verify each before moving on: devices & cabling →
   VLANs/trunks → inter-VLAN routing → HSRP/STP/EtherChannel → ISP & WAN
   addressing → routing → VPN tunnels → DHCP → server services → NAT/ACLs →
   hardening & SSH → remote access.
5. Paper first: a layer may only be built in Packet Tracer once the docs it
   depends on are complete and I have approved them.

   | Layer | Depends on |
   |---|---|
   | devices & cabling | 05-topology-and-cabling |
   | VLANs, trunks, inter-VLAN | 01-addressing-plan, 06-interface-addressing |
   | HSRP / STP / EtherChannel | 02-design-decisions, 06-interface-addressing |
   | ISP, WAN, routing, tunnels | 01, 06, 08-security-plan (VPN parameters) |
   | DHCP, DNS, servers | 07-services-plan |
   | NAT, ACLs, SSH, hardening | 08-security-plan |

   Every layer is verified against 04-test-plan.
6. After each layer: run verification (ping, show commands, pt_* read tools),
   save a .pkt snapshot in pkt/, back up configs to configs/backup/, append to
   docs/03-implementation-log.md (what, why, problems, fixes), update
   docs/04-test-plan.md, then git commit with a clear message.
7. Ask before using pt_send_raw or anything that runs arbitrary JavaScript in PT.
8. When Packet Tracer can't do something (real database, real banking app,
   rejected IOS commands), document it as a limitation with the workaround.
9. Keep explanations in plain English, and point out subnetting subtleties
   when they come up — they're the core of my grade.
10. Writing style for all docs: simple student voice, first person ("we
    chose…", "I calculated…"), plain explanations, show calculation steps, no
    corporate jargon. This should read like a beginner who really understands
    subnetting, not a consultant.
11. Standing approvals — these do NOT need a fresh "go":
    - Saving running-config to startup-config once a layer is verified. Do it
      automatically.
    - Read-only verification: `show` commands, ping, traceroute, and the
      pt_* MCP read tools.
    Every new configuration still needs my "go".
