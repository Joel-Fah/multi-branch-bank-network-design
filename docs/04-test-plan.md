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

Run 2026-11-30. Snapshot: `pkt/phase-02-vlans-trunks.pkt`.

| # | Test | Command / action | Expected | Actual | Status |
|---|---|---|---|---|---|
| 2.1 | All IOS commands accepted | `pt_cli` per switch | no rejected lines | 200 commands across 9 switches, 0 rejected | ✅ |
| 2.2 | VLANs exist with the right names | `pt_read_vlans` ×9 | 10 USERS, 20 SERVERS, 30 DMZ, 99 MANAGEMENT, 999 NATIVE-UNUSED where planned | all correct on all 9 | ✅ |
| 2.3 | Access ports in the right VLAN | `pt_read_vlans` ×9 | per the port map | HQ-ACC Fa0/1-20 → 10; cores Fa0/10-11 / Fa0/10 → 20; DMZ Fa0/1,2,10 → 30; DLA Fa0/1-15 → 10; BAF Fa0/1-20 → 10 | ✅ |
| 2.4 | Spare ports untouched | `pt_read_vlans` | spares left in VLAN 1 | HQ/BAF Fa0/21-24, DLA Fa0/16-24 still VLAN 1 | ✅ |
| 2.5 | Trunks up with native VLAN 999 | `pt_read_vlans` | every trunk native 999 | 5+5 on cores, 2 per HQ access switch, 2 on DLA-SW1, 1 each on DLA-SW2 and BAF-SW1 — all native 999 | ✅ |
| 2.6 | HQ-DMZ-SW has no trunks | `pt_read_vlans` | 0 trunk ports, no VLAN 999 | 0 trunks, VLAN 30 only | ✅ |
| 2.7 | No port stranded in a missing VLAN | `pt_read_vlans` | `ports_in_missing_vlan` empty | empty on all 9 | ✅ |
| 2.8 | Per-VLAN STP instances exist | `pt_read_stp` | one instance per VLAN per switch | instances for 1/10/99/999 (+20 on cores, 30 on DMZ) | ✅ |
| 2.9 | VLAN 20 pruned to the cores only | `pt_read_stp` | only HQ-CORE1/2 have a VLAN 20 instance; single root | root HQ-CORE1, CORE2 root port Fa0/23; no access switch has VLAN 20 | ✅ |
| 2.10 | VLAN 30 isolated to the DMZ | `pt_read_stp` | only HQ-DMZ-SW | HQ-DMZ-SW is its own root, 1 port | ✅ |
| 2.11 | 3560 vs 2960 trunk syntax | config backups | encapsulation line on 3560s only | present on both cores, absent on all 2960s | ✅ |
| 2.12 | Configs backed up | `configs/backup/` | one file per switch | 9 files | ✅ |

Layer 2 verdict: all pass. Carried forward unchanged from Layer 1 and still to
be fixed in the HSRP/STP/EtherChannel layer:

- **HQ-ACC3 is the STP root** for VLANs 1/10/99/999 at HQ, on lowest MAC. It
  should be HQ-CORE1, aligned with the HSRP active device.
- **One CORE1-CORE2 cable is blocked** by STP, pending EtherChannel.
- Multiple roots per VLAN across sites, because the router links are still
  down and the three sites are separate layer-2 islands.

### Layer 2 housekeeping — VTP, hostnames, saved configs (2026-11-30)

| # | Test | Command / action | Expected | Actual | Status |
|---|---|---|---|---|---|
| 2.13 | Hostnames set on every device | `show run \| include hostname` ×15 | matches the PT display name | all 15 correct | ✅ |
| 2.14 | DNS lookup disabled | `show run \| include domain-lookup` ×15 | `no ip domain-lookup` | all 15 | ✅ |
| 2.15 | VTP transparent on every switch | `show run \| include vtp`, `show vtp status` | Transparent, revision 0 | all 9; HQ-DMZ-SW shows Operating Mode Transparent, Revision 0 | ✅ |
| 2.16 | VLANs now in the saved config | startup-config via `pt_backup_config` | VLAN definitions present | present on all 9 switches (the transparent-mode side effect) | ✅ |
| 2.17 | startup-config exists on every device | `pt_backup_config` ×15 | non-empty NVRAM config | all 15 — **but only after a fix, see 2.18** | ✅ |
| 2.18 | Saves actually completed | `pt_backup_config` after `copy run start` | all 15 saved first time | **DLA-R1 and ISP-B had NO startup-config** despite the copy appearing to run; their console reset mid-command. Re-saved with `write memory`, re-verified at 85 lines each | ⚠️ |
| 2.19 | Config backups regenerated | `configs/backup/` | 15 files with real hostnames | 15 files | ✅ |

Note on 2.18: `[OK]` from a command is not proof it did anything. Every save is
now verified with `pt_backup_config` rather than trusted.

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
