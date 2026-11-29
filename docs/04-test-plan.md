# Test plan

One section per build layer (the layers are listed in CLAUDE.md rule 3). Every
test records what was run, what was expected, and what actually happened. A
test with no "actual" column filled in has not been run.

Status key: ⬜ not run · ✅ pass · ❌ fail · ⚠️ pass with caveat

## Layer 0 — Tooling

| # | Test | Command / action | Expected | Actual | Status |
|---|---|---|---|---|---|
| 0.1 | MCP server process healthy | `claude mcp list` | `packet-tracer … ✔ Connected` | `packet-tracer: uvx packet-tracer-mcp --stdio - ✔ Connected` | ✅ |
| 0.2 | Bridge reaches Packet Tracer | `pt_bridge_status` with PT open and the script module added | bridge reports connected | `CONNECTED over file-bridge` (extension window closed — still works) | ✅ |
| 0.3 | MCP can create devices | `pt_add_device` ×3 on an empty canvas | 1× 2960-24TT + 2× PC-PT placed | all three created at the requested coordinates | ✅ |
| 0.4 | MCP can cable devices | `pt_add_link` ×2, `straight` | both links up | both created; link lights green on all four ends | ✅ |
| 0.5 | MCP can address hosts | `pt_host_ip_config` ×2 | .10/24 and .11/24 applied | both applied and read back correctly | ✅ |
| 0.6 | End-to-end connectivity | `ping 192.168.99.11` from PC-A | 4/4 replies | 4 sent, 4 received, 0 % loss, avg 0 ms | ✅ |
| 0.7 | Connectivity, reverse | `ping 192.168.99.10` from PC-B | 4/4 replies | 4 sent, 4 received, 0 % loss, avg 0 ms | ✅ |
| 0.8 | MCP can read switch state | `pt_read_mac_table(SW-SMOKE)` | both PC MACs learned on the right ports | 2 dynamic MACs, VLAN 1: `000A.4139.8AB7`/Fa0/1, `00D0.BCD6.A586`/Fa0/2 | ✅ |
| 0.9 | Snapshot + screenshot workflow | `pt_save_project`, `pt_screenshot` | files land in `scratch/` and `screenshots/` | .pkt correct; screenshot needed a manual move — `pt_screenshot` ignores an absolute `output_dir` (see log) | ⚠️ |

Layer 0 verdict: the toolchain works end to end. The only caveat is 0.9 —
remember to move every screenshot out of `~/PacketTracerMCP/` by hand.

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
