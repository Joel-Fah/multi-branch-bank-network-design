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

Run 2026-11-30. Snapshot: `pkt/phase-01-devices-cabling.pkt`.

| # | Test | Command / action | Expected | Actual | Status |
|---|---|---|---|---|---|
| 1.1 | All devices created | `pt_query_topology` | 31 design devices, correct models | 31 created as planned (plus 3 PT-generated Power Distribution Devices — see log) | ✅ |
| 1.2 | Device names match the design | `pt_query_topology`, screenshot | hostnames as display names | all 31 match docs/05 exactly | ✅ |
| 1.3 | All links created | `pt_query_topology` | 36 links | 36 links | ✅ |
| 1.4 | Links on the planned interfaces | compare dump to the port map | every link on the exact interface pair | matches row for row | ✅ |
| 1.5 | Cable types correct | `pt_query_topology` | 14 crossover, 22 straight | 14 cross, 22 straight as planned | ✅ |
| 1.6 | Switch-side links up | `pt_health_check`, `pt_read_stp` | all 25 non-router links up | 25 up | ✅ |
| 1.7 | Port count per switch | `pt_read_stp` | matches the design per switch | 7/6/4/4/4/1/3/3/2 — all match | ✅ |
| 1.8 | No duplicate IPs / no anomalies | `pt_health_check` | none (nothing addressed yet) | 0 duplicate IPs | ✅ |
| 1.9 | Router links up | `pt_health_check` | — | 11 links down: router interfaces are `shutdown` by default. **Deferred, not failed** — cable types verified against the design on paper, to be proven in the layer that enables the interfaces | ⬜ |
| 1.10 | STP sees the intended loops | `pt_read_stp` | 3 rings at HQ, blocked ports | loops present, STP blocking; 4 separate L2 islands because router links are down (expected) | ✅ |

Layer 1 verdict: cabling is correct and matches the design. Two things are
deliberately left wrong for now and must be fixed in later layers:

- **HQ-ACC3 is the STP root** instead of HQ-CORE1, because no priorities are
  set and it has the lowest MAC. To be fixed in the HSRP/STP/EtherChannel
  layer, where the root must be aligned with the HSRP active device.
- **One of the two CORE1–CORE2 cables is blocked by STP**, because
  EtherChannel is not configured yet. Bundling them will recover that
  bandwidth.

Test 1.9 stays open until the interface-addressing layer enables the router
ports.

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
