# Test plan

One section per build layer (the layers are listed in CLAUDE.md rule 3). Every
test records what was run, what was expected, and what actually happened. A
test with no "actual" column filled in has not been run.

Status key: ⬜ not run · ✅ pass · ❌ fail · ⚠️ pass with caveat

## Layer 0 — Tooling

| # | Test | Command / action | Expected | Actual | Status |
|---|---|---|---|---|---|
| 0.1 | MCP server reachable | `pt_bridge_status` after restarting Claude Code, with the PT extension window open | bridge reports connected | | ⬜ |

## Layer 1 — Devices and cabling

> Placeholder.

## Layer 2 — VLANs and trunks

> Placeholder.

## Layer 3 — Inter-VLAN routing

> Placeholder.

## Layer 4 — HSRP / STP / EtherChannel

> Placeholder.

## Layer 5 — ISP and WAN addressing

> Placeholder.

## Layer 6 — Routing

> Placeholder.

## Layer 7 — VPN tunnels

> Placeholder.

## Layer 8 — DHCP

> Placeholder.

## Layer 9 — Server services

> Placeholder.

## Layer 10 — NAT and ACLs

> Placeholder.

## Layer 11 — Hardening and SSH

> Placeholder.

## Layer 12 — Remote access

> Placeholder.
