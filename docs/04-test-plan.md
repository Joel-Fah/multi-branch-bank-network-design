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

Run 2026-11-30. Snapshot: `pkt/phase-03-intervlan-routing.pkt`.

| # | Test | Command / action | Expected | Actual | Status |
|---|---|---|---|---|---|
| 3.1 | All IOS accepted | `pt_cli` ×10 | no rejected lines | 136 commands, 0 rejected | ✅ |
| 3.2 | `ip routing` active on the cores | `pt_read_routes` | a routing table exists | 3 connected routes on each core (Vlan10 /25, Vlan20 /28, Vlan99 /28) | ✅ |
| 3.3 | PC reaches its own gateway | ping from each test PC | 4/4 | HQ 4/4, DLA 4/4, BAF 4/4 | ✅ |
| 3.4 | Inter-VLAN routing at HQ | HQ-PC01 → 172.16.0.130 | 4/4 | 4/4 | ✅ |
| 3.5 | Reaching the other core's SVI | HQ-PC01 → 172.16.0.131 | replies | 2/4 first run (ARP), **4/4 on retry** | ✅ |
| 3.6 | Core ↔ core SVIs | HQ-CORE1 → .3 / .131 / .147 | replies | 4/5, 5/5, 4/5 (first-packet ARP) | ✅ |
| 3.7 | L2 switch management reachable | HQ-CORE1 → 172.16.0.148 | replies | 3/5 (ARP) | ✅ |
| 3.8 | Branch router-on-a-stick | DLA-PC01 → .1 then .65; BAF-PC01 → .129 then .161 | 4/4 each | 4/4 on all four | ✅ |
| 3.9 | Branch VLAN 10 → VLAN 99 is **routed** | DLA-PC01 → .67; BAF-PC01 → .162 | replies with TTL 254 | both replied **TTL 254** — one hop, so routed not switched | ✅ |
| 3.10 | Branch router connected routes | `pt_read_routes` | /26 + /29 at DLA, /27 + /29 at BAF | correct, plus the IOS 15 local /32s | ✅ |
| 3.11 | Configs saved to NVRAM | `write memory` then `pt_backup_config` ×10 | all saved | all 10 verified individually; no silent failures this time | ✅ |
| 3.12 | Test PCs reverted to DHCP | `pt_host_ip_config mode=dhcp` | DHCP, no lease yet | all 3 on DHCP, 0.0.0.0, no lease (correct — no DHCP server yet) | ✅ |

### ⚠ Open item carried into the WAN / routing layer

| # | Item | Why it matters |
|---|---|---|
| 4.1 | **HSRP interface tracking is not configured.** Add `standby <grp> track <uplink> decrement 20` on both cores once the uplinks to HQ-R1/HQ-R2 are addressed. | Without it, a core that loses its uplink stays HSRP active. The effect is **an extra hop via the other core, not a black hole** - provided OSPF forms an adjacency between the cores over a shared VLAN, so not every core SVI may be `passive-interface`. Both cores already have `preempt`, which tracking needs in order to do anything. **Test whether PT accepts `standby track` when we get there.** |

### ⚠ Open item carried into the HSRP layer

| # | Item | Why it matters |
|---|---|---|
| 3.13 | **HQ-ACC1/2/3 `ip default-gateway` is 172.16.0.146, not the 172.16.0.145 in docs/06** | .145 is the HSRP VIP and does not exist yet. If this is not changed when HSRP is configured, all three access switches stay pointed at HQ-CORE1 and lose management reachability when it fails — the exact failure HSRP prevents, and invisible until somebody tests a core failure. |

Reading the results: a ping that starts `.` or `..` and then succeeds is **ARP
cache miss, not a fault** — the first packet is lost while the MAC is
resolved. A genuine failure is all dots, repeatably.


## Step 8 — Full test plan for the remaining layers

Written **before** any of it is run. Every row has its expected result filled
in now; the actual column gets written in as each test is done. Deciding what
"correct" looks like in advance is the whole point — otherwise a test quietly
becomes "whatever the network happened to do".

Three kinds of test, and all three matter:

- **Positive** — the thing that should work, works.
- **Negative** — the thing that should be blocked, *is* blocked. A security
  control nobody tried to break is not evidence of anything.
- **Failover** — the redundancy actually takes over when something dies.
  Redundancy that has never been tested is a guess.

📷 = **screenshot required** for the report.

---

### Layer 4 — HSRP / STP / EtherChannel

| # | Test | How | Expected | Actual | Status |
|---|---|---|---|---|---|
| H1 | HSRP roles are right | `show standby brief` on both cores | HQ-CORE1 **Active** and HQ-CORE2 **Standby** for VLAN 10, 20 and 99; virtual IPs .1, .129, .145 | HQ-CORE1 **Active** / HQ-CORE2 **Standby** on VLANs 10, 20, 99; VIPs .1/.129/.145; `P` (preempt) shown on **both** cores | ✅ |
| H2 | STP root is HQ-CORE1 | `show spanning-tree` / `pt_read_stp` | HQ-CORE1 is root for every VLAN; HQ-ACC3 is no longer root | HQ-CORE1 root for VLANs 1/10/20/99/999 (priority 4106 etc.); HQ-ACC3 dethroned. **Classic PVST+, not Rapid** - see D-04 amendment | ✅ |
| H3 | Access uplinks to Core 2 are blocking | `pt_read_stp` on HQ-ACC1–3 | Gi0/1 (to CORE1) forwarding, Gi0/2 (to CORE2) **blocking** on each | HQ-ACC1/2/3 all `Gi0/1 Root FWD`, `Gi0/2 Altn BLK` | ✅ |
| H4 📷 | EtherChannel is bundled | `show etherchannel summary` | Po1 up, Fa0/23 and Fa0/24 both **P** (bundled); STP sees one logical link, neither cable blocked | **Not achievable in our PT setup.** PAgP bundled (`Po1(SU)`, both members `P`) but STP did not run over the channel - both ends `Desg`, CORE2 chose a cost-38 path over cost-19, and a loop formed through HQ-ACC3 (both core MACs learned on the wrong ACC3 ports). Built as two plain trunks instead - see D-25 | ⚠️ |
| H4b | **Replacement for H4:** one inter-core link forwards, one blocks | `show spanning-tree` on both cores, every VLAN | exactly one of Fa0/23 / Fa0/24 forwarding and the other blocking, per VLAN | `Fa0/23 Root FWD`, `Fa0/24 Altn BLK` on HQ-CORE2, every VLAN | ✅ |
| H4c 📷 | **Inter-core redundancy** (final config is two plain trunks, no EtherChannel) | on HQ-CORE2 `shutdown` Fa0/23 (the forwarding link) with a continuous VLAN 20 ping CORE1 -> 172.16.0.131 running, then `no shutdown` | Fa0/24 goes `Altn BLK` -> listening -> learning -> `Root FWD` and VLAN 20 recovers. Under **classic PVST+** that transition takes **~30-50 s** (2x15 s forward delay plus detection), so expect roughly that much loss, not a couple of packets. Record the actual number of lost pings. This is the test that proves plain trunks keep the redundancy and lose only the bandwidth aggregation | Shut HQ-CORE2 Fa0/23. Fa0/24 took the Root role immediately but sat in **`Root LIS`** (listening); VLAN 20 ping **0/5**. After the forward-delay walk it reached **`Root FWD`** and VLAN 20 returned to **5/5**. **Outage observed, then recovery, consistent with listening -> learning -> forwarding.** Duration **not measured** - the two pings were discrete and separated by simulated-time fast-forwards, so they prove the transition happened, not how long it took. Restored cleanly | ✅ |
| H5 | HSRP failover and preemption | shut HQ-CORE1's Fa0/1-3 and Fa0/23-24 with a continuous ping from an HQ VLAN 10 host, then unshut | **HSRP itself fails over in seconds** (hold time 10 s by default), but HQ users lose ~**30-50 s** anyway, because each access switch must walk its blocked Gi0/2 through listening -> learning -> forwarding under classic PVST+ before traffic can reach HQ-CORE2 at all. The two timers are independent and the slower one dominates. On restore, `preempt` returns the Active role to HQ-CORE1. Record lost ping counts for both directions of the change | Shut HQ-CORE1 Fa0/1-3 and Fa0/23-24. HQ-CORE2 became **Active on all three groups** and STP root; HQ-ACC1 `Gi0/2` moved `Altn BLK` -> **`Root FWD`**; CORE2 reached ACC1 (.148) and ACC3 (.150) 3/5 (first packets ARP). On restore, **preempt returned HQ-CORE1 to Active on all three groups** and to STP root. Failover and preemption both confirmed; **outage duration not measured** - see F2 | ✅ |
| H6 | HSRP tracking on the cores | shut HQ-CORE1 Gi0/1, check `show standby brief` on both cores; then `no shutdown` | CORE1 drops 105 -> **95**, CORE2 (100) preempts and becomes **Active** for groups 10/20/99. On restore CORE1 returns to **105** and preempts back | **As predicted.** Shut HQ-CORE1 Gi0/1 -> CORE1 `Pri 95`, and after the HSRP hold time CORE2 (100) preempted: CORE2 **Active**, CORE1 **Standby**, all three groups. `no shutdown` -> CORE1 back to `Pri 105` and **Active** via preempt | ✅ |
| H7 | DMZ HSRP group 30 | `show standby brief` on HQ-R1/R2; then shut HQ-R1 G0/0 and recheck | HQ-R1 **Active** (105), HQ-R2 Standby (100), VIP 172.16.0.177. On shutting G0/0, HQ-R1 drops to 95 and HQ-R2 takes over | **As predicted.** HQ-R1 Active at 105, HQ-R2 Standby, VIP .177. Shut HQ-R1 G0/0 -> HQ-R1 `Pri 95` Standby, HQ-R2 (100) **Active** for group 30. Restored -> HQ-R1 back to 105 and Active | ✅ |

Layer 4 verdict: **all tests pass**, with two design items recorded as PT
limitations rather than silently dropped - Rapid PVST+ (D-04 amendment) and
EtherChannel (D-25). Open item 3.13 is **closed**: HQ-ACC1/2/3 now use the HSRP
virtual IP 172.16.0.145 as their default gateway, verified in NVRAM.

**Follow-up after the services layer:** rerun H4c end-to-end as **SRV-APP -> SRV-NET**
(172.16.0.132 -> 172.16.0.134) instead of the core SVI-to-SVI proxy. Both servers are in
VLAN 20 but sit on different cores, so that ping crosses the inter-core link exactly as the
proxy does - it just proves it for real traffic between real hosts. Logged as **H4d**.

| # | Test | How | Expected | Actual | Status |
|---|---|---|---|---|---|
| H4d | H4c repeated with real hosts | after the services layer: shut the forwarding inter-core trunk, ping SRV-APP -> SRV-NET | same recovery as H4c, proven host-to-host rather than SVI-to-SVI | | ⬜ |

### Layer 5 — ISP and WAN addressing

| # | Test | How | Expected | Actual | Status |
|---|---|---|---|---|---|
| W1 | Each router reaches its ISP next hop | ping from HQ-R1 → 203.0.113.1, HQ-R2 → .5, DLA-R1 → .9, BAF-R1 → .13 | 4/4 or 5/5 each (first packet may be ARP) | DLA-R1 -> 203.0.113.9 **5/5**; BAF-R1 -> 203.0.113.10 (across both ISPs) **4/5**, first packet ARP | ✅ |
| W2 | The provider backbone works | ping ISP-A → 203.0.113.18 | replies; a traceroute from HQ-R1 to BAF-R1's public address goes via ISP-A then ISP-B | BAF-R1 -> 203.0.113.2 reaches HQ-R1 across ISP-B and ISP-A; provider backbone static routes working | ✅ |

### Layer 6 — Routing

| # | Test | How | Expected | Actual | Status |
|---|---|---|---|---|---|
| R1 | OSPF neighbours are FULL over the tunnels | `show ip ospf neighbor` on HQ-R1, HQ-R2, DLA-R1, BAF-R1 | each HQ router has 2 neighbours, each branch router has 2; every state **FULL** | **Partially met.** HQ adjacencies all FULL: HQ-CORE1 <-> HQ-R1 (Gi0/1) and HQ-CORE1 <-> HQ-CORE2 **over Vlan99** (D-26); HQ-CORE2 <-> HQ-R2 and <-> HQ-CORE1. Branch routers show **no neighbours** - correct, their adjacency to HQ forms over the tunnels, which do not exist yet. **Re-run after the GRE tunnels and the passive-list fix (2026-11-30): PASS.** All eight tunnel adjacencies FULL - HQ-R1 has `.245` Tu1 + `.246` Tu2 (+ `.243` Gi0/1), HQ-R2 has `.245` Tu1 + `.246` Tu2 (+ `.244` Gi0/1), DLA-R1 has `.241` Tu1 + `.242` Tu2, BAF-R1 has `.241` Tu1 + `.242` Tu2. Confirmed **after a full reload of DLA-R1**, both adjacencies returning 24 s after boot with no manual command. `show ip protocols` on all four routers shows **no Tunnel interface in the passive list** | ✅ |
| R2 | Remote routes point through the tunnels | `pt_read_routes` / `show ip route` | HQ learns 172.16.1.0/26, .64/29, .128/27, .160/29 as **O**, next hop a tunnel address (172.16.2.10/.14/.18/.22), *not* an ISP address | **Partially met.** Cores have OSPF routes to the DMZ (172.16.0.176 via 172.16.2.1), to both edge routers' links and loopbacks, and **two O*E2 default routes** (via HQ-R1 and via HQ-CORE2). Branch prefixes not yet learned - pending tunnels. **Re-run after the tunnels (2026-11-30): PASS.** Branches reach HQ and each other end to end: DLA-R1 -> 172.16.2.9 **5/5** (this was 3/5 before the passive-list fix), -> 172.16.0.130 (HQ servers) 5/5, -> 172.16.1.129 (Bafoussam users) 5/5; BAF-R1 -> 172.16.2.9 5/5, -> 172.16.0.130 5/5, -> 172.16.1.1 (Douala users) 5/5 | ✅ |

### Layer 7 — VPN tunnels

| # | Test | How | Expected | Actual | Status |
|---|---|---|---|---|---|
| V0 | Crypto survives a `.pkt` reopen | open the canary file cold, then `show crypto map` on both routers within a minute of boot | `Interfaces using crypto map BANK-MAP: GigabitEthernet0/0` present on both; all crypto lines in the running-config | **PASS (2026-12-01).** Verified at 27 s uptime on both routers. Rules out a licence-replay failure, where `license boot module ... securityk9` is parsed from startup but needs a reboot to take effect, which would cause every `crypto` line to be silently rejected | ✅ |
| V1 | ISAKMP phase 1 is up | `show crypto isakmp sa` on HQ-R1 | one SA per peer, state **QM_IDLE** | **PASS, ALL FOUR TUNNELS (2026-12-01).** Each branch router shows **two** SAs, to `203.0.113.2` and `203.0.113.6`, all `QM_IDLE`. Earlier, canary only: HQ-R1: `203.0.113.10 / 203.0.113.2 / QM_IDLE / ACTIVE`; DLA-R1 the mirror image. `show crypto isakmp policy` identical at both ends: AES-256 / Secure Hash Standard / Pre-Shared Key / DH #5 (1536 bit) / lifetime 86400 | ✅ |
| V2 | IPsec phase 2 is encrypting | `show crypto ipsec sa`, then generate traffic and look again | `#pkts encaps` and `#pkts decaps` both **increasing** — not stuck at 0 | **PASS, ALL FOUR TUNNELS (2026-12-01).** On DLA-R1 both SA blocks climb together: canary (`203.0.113.2`) encaps **109→116** / decaps **114→121**, confirming the canary was undisturbed by the new entry, and the new peer (`203.0.113.6`) encaps **9→16** / decaps **9→16**. ⚠ **Do not trust `#recv errors` on a router with two peers in one crypto map** — PT tallies one SA's inbound packets as the other's errors (exactly equal, including starting value). Compare the far end's `encaps` with the local `decaps` instead. Earlier, canary only: DLA-R1 read twice with two pings in between: encaps **2 → 8**, decaps **1 → 7**. Both SAs `esp-aes 256 esp-sha-hmac`, Status ACTIVE. The protected identity is `(203.0.113.10/255.255.255.255/47/0)` — **protocol 47 = GRE**, confirming the crypto ACL matched the tunnel and not the user subnets | ✅ |
| V3 📷 | The traffic really is encrypted | Simulation mode: inspect a tunnel packet on the ISP link | on the ISP hop the packet shows as **ESP** only — no readable inner IP header, no ICMP detail | **PASS (canary), with one caveat.** Captured while only Douala was encrypted, so ISP-A and ISP-B give a before/after in the **same capture**. ISP-A: `DLA-R1 → 203.0.113.2`, type **IPsec** — only the two public addresses readable. ISP-B: `BAF-R1 → 224.0.0.5`, type **OSPF** — the inner multicast is visible. ISP-A's decision log contains **no OSPF and no GRE line at all**; HQ-R1's shows the full onion (`encapsulated in GRE` → `interesting traffic` → `ESP encrypts`), DLA-R1's the reverse (`finds a matching SPI` → `GRE header removed`). **⚠ Re-verified and the reasoning CORRECTED on 2026-12-01.** The Type-column argument above does not hold: PT labels the *same* encrypted Tunnel1 hello `OSPF`/`224.0.0.5` at one moment and `IPsec`/`203.0.113.2` at another, so that column cannot decide encryption. **Sound replacement proof** (cold load of the canary file): on DLA-R1, Tunnel1 and Tunnel2 leave the *same* interface in the *same* second — Tunnel1's log says `ESP encrypts the received packet`, Tunnel2's has no ESP line at all. Return path: `ESP finds a matching SPI` on Tunnel1, nothing on Tunnel2. Counters encaps 42→49, decaps 47→54 with **new** SPIs renegotiated after boot. **Re-proved after the full rollout (2026-12-01)** using the decision log as the sole evidence: the old Tunnel1-vs-Tunnel2 control is gone by design, so the new proof is the *same tunnel before and after*. DLA-R1 inbound on Tunnel2 gained exactly two lines — `ESP receives a ESP PDU...` and `ESP finds a matching SPI...` — where previously it went straight from GRE to Tunnel2. Also captured **real user traffic** encrypted: BAF-SW1's VLAN 99 SVI (172.16.1.162) → HQ-CORE1 showing `ESP encrypts the received packet`. At ISP-A all four tunnels now show public addresses only; **no plaintext GRE remains between the sites**. Full text: `screenshots/v3-esp-vs-gre-evidence.md`. **Caveat:** the readable inner address is the OSPF multicast 224.0.0.5, not a 172.16.x.x unicast, because no host has an IP until the DHCP layer → see V3b | ✅ |
| V3b 📷 | Re-do V3 with real user traffic | after the DHCP and server layers: Simulation mode, ping a PC at a branch → a server at HQ, inspect on both ISP links | the encrypted link shows ESP between public addresses only; the plaintext link shows the **inner 172.16.x.x source and destination** | Not yet run — depends on DHCP (D1–D3) and the server layer | ⬜ |
| V3c | PT cannot screenshot the PDU Details window on Linux | — | — | **Limitation, not a failure.** `pt_ui_mode` reports "presenting in PT's GUI only works on Windows", so `pt_screenshot` only returns the topology canvas. Workaround: `pt_read_packet_trace` returns the same text as the PDU Details panel, saved to `screenshots/v3-esp-vs-gre-evidence.md`. For the report, the two packets can be opened by hand in the PT GUI | ⚠️ |
| V4 📷 | Tunnel failover to HQ-R2 | shut HQ-R1's G0/0 with a continuous ping branch -> HQ running; measure the time to recover; restore | **DLA-R1's Tunnel1 stays `up/up`.** GRE without keepalives only checks that a *route* to 203.0.113.2 exists, and the AD-1 static default always provides one - so the tunnel interface does **not** notice the far end has gone. The failure is detected by **OSPF's dead interval (~40 s)**, after which the adjacency over Tunnel1 drops and traffic moves to Tunnel2 via HQ-R2. Expect roughly 40 s of loss, not seconds. **Also try `keepalive 10 3` on both Tunnel1 interfaces once**: if PT accepts it the tunnel itself should go down faster than the OSPF dead interval; record both behaviours, or record the rejection and move on. **Interaction to expect:** this same shutdown also drops HQ-R1's DMZ HSRP priority to 95, so HQ-R2 takes group 30 (H7) and the website moves from 203.0.113.2 to 203.0.113.6 (D-27). One link failure, two independent failovers | **PASS, measured from logs over two runs (2026-12-01).** Detection **+30.6 s** and **+34.6 s** (OSPF *Dead timer expired* on DLA-R1 and BAF-R1); recovery to FULL **+10.0 s** both runs; DMZ HSRP to HQ-R2 at **+1.76 s** and **+2.77 s**, with failback to HQ-R1 at +0.48 s and +1.36 s. Detection below the 40 s dead interval is expected - the timer had been counting since the last hello. **The lost-ping half of the measurement is NOT achievable through the MCP bridge**, which serialises calls, so a long ping and a config change cannot overlap. Evidence: three attempts, two with `ping -n` alongside the shutdown returning 150/150 and 120/120 with **TTL 125 unchanged throughout**, and one after the shutdown returning 89/90 with **TTL 124 throughout**. TTL is 125 via HQ-R1 and 124 via HQ-R2, so a run spanning the failover must show the change; none did. PT's ping rate was measured at **1.07 s/packet** (213 s for 200, bracketed by NTP-synced `show clock`) | ✅ |

### Layer 8 — DHCP

| # | Test | How | Expected | Actual | Status |
|---|---|---|---|---|---|
| D1 | HQ DHCP through the relay | set HQ-PC01/02 to DHCP, `ipconfig /all` | address in **172.16.0.6 – .126**, mask 255.255.255.128, gateway **172.16.0.1** (the HSRP VIP, not .2 or .3), DNS 172.16.0.134 | | ⬜ |
| D2 | Douala DHCP from the local router | DLA-PC01–04 | address in **172.16.1.6 – .62**, mask /26, gateway 172.16.1.1, DNS 172.16.0.134 | | ⬜ |
| D3 | Bafoussam DHCP from the local router | BAF-PC01–02 | address in **172.16.1.134 – .158**, mask /27, gateway 172.16.1.129, DNS 172.16.0.134 | | ⬜ |

### Layer 9 — Server services

| # | Test | How | Expected | Actual | Status |
|---|---|---|---|---|---|
| S1 | The application is reachable by name from every site | browse `http://app.bank.internal` from HQ-PC01, DLA-PC01, BAF-PC01 | the SRV-APP page loads at all three | | ⬜ |
| S2 📷 | DNS resolves the public site internally | `nslookup www.bank.internal` from a user PC | returns **172.16.0.180** — the private DMZ address, not a public one (docs/07 §4) | | ⬜ |
| S3 | Syslog is being collected | make a change on a switch, check SRV-NET's syslog | the event appears, from the right hostname | | ⬜ |
| S4 | NTP is synchronised | `show ntp status` / `show clock` on several devices | clocks agree with SRV-NET; `show ntp associations` shows the server | | ⬜ |

### Layer 10 — NAT and ACLs

These are mostly **negative** tests. The expected result for several of them
is *failure*, and that failure is the proof.

| # | Test | How | Expected | Actual | Status |
|---|---|---|---|---|---|
| A1 📷 | Branch PC **cannot ping** SRV-APP, but the browser works | from DLA-PC01: `ping 172.16.0.132`, then browse it | **ping fails**, page loads. Only HTTP/HTTPS is permitted; ICMP from user VLANs is not (docs/08 §2.4) | **PASS (2026-12-01).** HQ-PC01 and DLA-PC01 both 0/3 to .132 with `Destination host unreachable` from the core; both load the page. ICMP from user VLANs matches no permit and falls to `deny ip any any` | ✅ |
| A2 📷 | Users cannot reach the database | from HQ-PC01 and DLA-PC01: ping and browse 172.16.0.133 | **both fail** at every site — D-16 isolation | **PASS.** HQ-PC01 -> .133 **0/3**. The browse also fails, but note honestly that SRV-DB runs no HTTP at all (docs/07 section 5), so that half would fail with or without the ACL — **the ping is the meaningful evidence** | ✅ |
| A3 | The application **can** reach the database | from SRV-APP: ping 172.16.0.133 | succeeds — same VLAN, switched, never crosses the ACL | **PASS.** SRV-APP -> .133 **3/3**. Same VLAN, so the frame is switched and never reaches the Vlan20 SVI where the ACL sits | ✅ |
| A4 | Administrators may ping the servers | from HQ-ADMIN: ping .132, .133, .134 | all succeed — the one ICMP permit | **PASS.** HQ-ADMIN (172.16.0.151) -> .132 **3/3**, .133 **2/3** (one ARP), .134 **3/3**. The contrast with A2 is the clearest evidence in the ACL layer: same ACL, same destinations, only the source subnet differs. Rule 5 `permit icmp 172.16.0.144 0.0.0.15 172.16.0.128 0.0.0.15` is the only ICMP permit | ✅ |
| A5 📷 | SSH works from the admin PC only | SSH to a switch from HQ-ADMIN, then from HQ-PC01 | from HQ-ADMIN: login prompt, access granted. From HQ-PC01: **refused by MGMT-ONLY before any password** | **PASS.** From HQ-ADMIN: banner displayed, password accepted, `Current privilege level is 15`. From HQ-PC01: `% Connection refused by remote host` **with no password prompt at all** — `access-class MGMT-ONLY` refuses at the transport, *before* authentication, so a stolen password is useless from the wrong subnet | ✅ |
| A6 | Telnet is dead everywhere | telnet to any device from HQ-ADMIN | **refused** — `transport input ssh` | **PASS, but only as a pair.** Telnet from HQ-ADMIN to a hardened device returns `Open` then closes **with no banner and no prompt**, while SSH to the same device shows the banner and gives a shell. ⚠ The telnet result **alone proves nothing** — it looked identical before hardening, when no VTY password was set. Only the contrast shows `transport input ssh` doing the work | ✅ |
| A7 | The DMZ is contained | from SRV-WEB: ping 172.16.0.133 and 172.16.0.146 | **both fail** — DMZ-IN rule 2. A compromised web server reaches nothing inside | **PASS.** SRV-WEB -> .133 **0/3** and -> .146 **0/3**, unreachable from 172.16.0.178. DMZ-IN counters read `deny ... (6 match(es))` — exactly the six blocked pings | ✅ |
| A8 | Port security err-disables a port | connect a second MAC to a secured access port | port goes **err-disabled**, violation counter increments, log entry raised (D-21) | **NOT RUN.** Agreed as time-permitting; time ran out. Designed in docs/08 section 8.2. Needs a second MAC presented to a secured port, i.e. moving a cable in the GUI | ⬜ |
| A9 | Unused ports are parked and dead | `show vlan brief`, `show interfaces status` | every unused port in **VLAN 998 PARKING** and administratively down; no spare port in VLAN 1 or VLAN 999 (D-22) | **NOT RUN.** Agreed as time-permitting; time ran out. Designed in docs/08 section 8.2 | ⬜ |

### Layer 10 — NAT, from outside

| # | Test | How | Expected | Actual | Status |
|---|---|---|---|---|---|
| N1 📷 | The public site is reachable from the internet, both ways in | from INTERNET-PC: `http://203.0.113.2` then `http://203.0.113.6` | **.2 loads the page. .6 does NOT load while HQ-R1 is DMZ-active, and that is correct** - asymmetric NAT, see D-27. To test .6, fail HQ-R1 over first so HQ-R2 becomes DMZ-active | | ⬜ |
| N2 | Private addresses are unreachable from outside | from INTERNET-PC: ping 172.16.0.180, 172.16.0.132, 172.16.0.2 | **all fail** — private addresses are not routable from the internet | | ⬜ |
| N3 | PAT translations exist | browse out from HQ-PC01 and DLA-PC01, then `show ip nat translations` on HQ-R1 and DLA-R1 | entries showing the inside private address and port mapped to the router's public address and a different port | | ⬜ |

### Failover — the whole-path tests

| # | Test | How | Expected | Actual | Status |
|---|---|---|---|---|---|
| F1 📷 | Power off HQ-R1 | power it off with a continuous ping branch → SRV-APP running | traffic moves to the HQ-R2 tunnel; the branch keeps reaching the application after a short reconvergence | | ⬜ |
| F2 | Power off HQ-CORE1 | power it off with a **continuous** ping (`ping -t`) running from an HQ VLAN 10 PC to SRV-APP, and **count the timeouts**. Requires DHCP working so the PC has an address and the HSRP virtual gateway | HSRP makes HQ-CORE2 active, STP reconverges, the access switches' blocked uplinks come into use, and the PC keeps working. **This is the test that measures the real outage duration** - the H4c/H5 discrete pings could not. Expect the STP walk (listening -> learning -> forwarding) to dominate the HSRP hold time; record the actual timeout count | **PARTIAL (2026-12-01) - the test as written does not measure what it intends.** Run by hand in the GUI by shutting every port on HQ-CORE1 (a 3560 has no power button in PT), which is **gentler than a power failure**: the switch kept running, its config and its clock. **Gateway failover measured at 8.0 s** from HQ-CORE2's log - HSRP Vlan99 Active at +7.0 s, Vlan10 and Vlan20 at +8.0 s. That is HSRP's own 3 s/10 s timers. ~~Independent of STP; those uplinks never had to move.~~ **CORRECTED 2026-12-01:** that explanation was wrong. HQ-ACC1's root port for VLANs 10 and 99 is Gi0/1 **to HQ-CORE1**, with Gi0/2 to HQ-CORE2 as the **alternate in Blocking** (`show spanning-tree vlan 10/99`). Shutting every HQ-CORE1 port therefore removed the root port and forced Gi0/2 to become the forwarding root port - H5 observed exactly that transition. So STP *was* involved; the open question is why it was so fast (see F2b). **However the ping target was SRV-APP, which is single-homed to HQ-CORE1:Fa0/10**, so the server was unplugged by the test and the ~39 s of loss is the duration of the induced fault, not a convergence time. A valid re-run must ping SRV-NET (on HQ-CORE2) instead. **STP timing is not obtainable from logs at all**: IOS logs no %SPANTREE transitions by default. Recovery verified: HQ-CORE1 Active on all three groups, root for 10/20/99/999, HQ-ACC1 Gi0/2 back to Altn BLK, NTP still synchronised | ⚠️ |

---

### Why F1 and F2 are the two that matter most

Every other test checks that something was configured. These two check that
the **redundancy requirement** (R5 in docs/00) is actually met — and
redundancy is the one thing you cannot verify by reading a configuration. A
design with two of everything that has never been failed over is a design with
two of everything and an untested assumption.

F2 is also where open item **3.13** gets proved or exposed: if the access
switches are still pointing at 172.16.0.146 instead of the HSRP VIP .145,
their management reachability dies with HQ-CORE1, and this is the test that
would catch it.

### Screenshots required

H4, V3, V4, S2, A1, A2, A5, N1, F1 — nine in total. Chosen because each shows
something a sentence cannot: a bundled EtherChannel, an ESP packet with no
readable payload, a failover in progress, DNS returning the private address, a
ping failing while a browser succeeds, a database refusing a user, SSH refused
by source, the public site loading from outside, and traffic surviving a dead
router.

---


### Follow-up tests completed 2026-12-01

| ID | What | Result | ✓ |
|---|---|---|---|
| H4c follow-up | SRV-APP → SRV-NET with the forwarding inter-core link `Fa0/23` shut on HQ-CORE2 | **PASS.** 8/10 replies (two lost to STP settling and ARP right after the link dropped). VLAN 20 survived across `Fa0/24`, which is the point of the test. No duration measured, as agreed | ✅ |
| F2b | Re-run F2 pinging **SRV-NET (172.16.0.134, on HQ-CORE2)** instead of SRV-APP, so the measurement isolates the gateway failover from the server's own cable. Ping from **HQ-ADMIN**, not a user PC — SERVERS-PROTECT permits ICMP only from the management subnet | **PASS (2026-12-01). Gateway failover measured at ~7 s by two independent methods that agree.** Continuous `ping -t 172.16.0.134` from HQ-ADMIN, then every HQ-CORE1 port shut from its CLI. **Ping: 6 replies lost (~6-7 s)**, then steady; TTL 127 throughout, and the target stayed reachable because SRV-NET hangs off HQ-CORE2. **Logs: HSRP Vlan99 Standby → Active at +7.0 s** (ports down 18:05:16.055, Vlan99 Active 18:05:23.055; Vlan20 +6.0 s, Vlan10 +7.0 s). ⚠ The log figure is the precise one — a timed-out ping line can last longer than the 1 s send interval, so a lost-reply count is a lower-bound estimate, not a stopwatch. On restore (18:06:40) **no replies were lost at all**, only two slower ones (28 ms, 54 ms): CORE1 preempting back does not break the path, since either core can reach SRV-NET. **This is the measurement F2 failed to make**, and it independently reproduces F2's Vlan99 +7.0 s. **STP evidence (added 2026-12-01):** HQ-ACC1's own log corroborates the run exactly - `%LINK-3-UPDOWN: GigabitEthernet0/1, changed state to down` at **18:05:16** (the instant the test began) and `changed state to up` at **18:06:40** (the restore). Gi0/1 is its root port, so its alternate Gi0/2 had to move to forwarding. ⚠ **Timing anomaly, recorded not explained:** we run classic PVST+ (`protocol ieee`, `Forward Delay 15 sec`), under which that transition should cost ~30 s (listening + learning), yet the total outage was ~7 s. PT moved the alternate port to forwarding much faster than classic timers predict. The ~7 s is therefore HSRP **plus a PT-accelerated STP transition**, and should not be presented as what classic PVST+ would achieve on real hardware (~30 s+); Rapid PVST+ is what would genuinely converge in seconds, and it is the mode that would not converge in our PT build | ✅ |
| R-single-homed | **New design item.** SRV-APP and SRV-DB are both single-homed to HQ-CORE1, so one core failure removes the application *and* its database together. HSRP protects the gateway, not the server attachment. Proposed fix: split them across the two cores, or dual-home with EtherChannel | Open | ⬜ |

---

## Final regression — one test per requirement (2026-12-01)

Run on the finished network, after hardening. Each row maps to a
requirement in docs/00 §2.

| # | Requirement (docs/00) | Test | Result | ✓ |
|---|---|---|---|---|
| R1 | Secure inter-site communication | DLA-PC01 browses `http://app.bank.internal` | page loads; the same traffic was shown encrypted in V3b (`ESP encrypts the received packet` on DLA-R1) | ✅ |
| R2 | Access to central banking services | the same page is the application on SRV-APP, served from VLAN 20 to all three sites | loads from HQ, Douala and Bafoussam | ✅ |
| R3 | Automatic IP allocation | HQ-PC02 `ipconfig /renew` | `172.16.0.8`, mask `255.255.255.128`, gateway **172.16.0.1** (the HSRP VIP), DNS `172.16.0.134` | ✅ |
| R4 | Secure remote connectivity | SSH from HQ-ADMIN to HQ-ACC3; SSH from HQ-PC01 | HQ-ADMIN: banner + shell. HQ-PC01: **refused, no prompt** | ✅ |
| R5 | HQ redundancy | shut HQ-CORE1 Gi0/1, then restore | CORE2 Active on Vlan10/20/99 and **HQ-PC01 keeps browsing**; CORE1 preempts back to 105 | ✅ |
| — | Public web service via NAT | INTERNET-PC → `http://203.0.113.2` | loads through static port-forwarding | ✅ |

**Every requirement in docs/00 is demonstrated on the built network.**

### What remains untested

| Item | Why |
|---|---|
| **A8** port security violation | time ran out; needs a second MAC on a secured port (a cable move in the GUI) |
| **A9** VLAN 998 parking | time ran out; designed in docs/08 §8.2 |
| **F2b** re-run F2 against SRV-NET | F2 as written pinged SRV-APP, which is single-homed to HQ-CORE1, so it measured the fault's length rather than convergence |
| **V3b** with a PC-to-server unicast | superseded — V3b was in fact run with real PC traffic (172.16.1.6 → 172.16.0.132) once DHCP existed |
| `login local` on `line con 0` | deliberately skipped: the console is how the MCP bridge reaches every device, so an error there would lock out all twelve at once. Recorded rather than hidden |
| Teleworker remote-access VPN | out of scope by D-23 — designed on paper, not built |


## S5 — email (added 2026-12-01)

| ID | What it proves | How | Expected | Actual | ✓ |
|---|---|---|---|---|---|
| S5 | Staff can email between sites, and the ACL permits exactly SMTP and POP3 to the mail server | Configure HQ-PC01 as hq.user and DLA-PC01 as dla.user, both pointed at **mail.bank.internal**. DLA-PC01 sends to hq.user; HQ-PC01 receives and replies; DLA-PC01 receives the reply. Then read the SERVERS-PROTECT counters on both cores | Mail arrives both ways; the SMTP/POP3 counters increment on the rule matching each sender's subnet, and the Bafoussam rules stay at zero | **PASS.** Send and reply both delivered. Counters: **HQ-CORE1** `172.16.0.0/25 -> .135 eq smtp` **5**, `eq pop3` **5** (HQ-PC01's reply and collection); **HQ-CORE2** `172.16.1.0/26 -> .135 eq smtp` **6**, `eq pop3` **5** (DLA-PC01's send and collection); both cores' `172.16.1.128/27` rules **0**, correctly, since Bafoussam has no mail client configured | ✅ |

**Why each core carried a different site.** HQ-CORE1 is HSRP active for
VLAN 10, so HQ-PC01's mail is routed there. Branch traffic arrives through
the tunnels on the HQ routers and reaches SRV-MAIL, which is physically on
HQ-CORE2. The counters are therefore a nice incidental demonstration that
**both** copies of SERVERS-PROTECT are live and doing work — the thing the
earlier one-core finding was about.

**Note on what S5 does and does not prove.** It proves mail is delivered
and that the permits are being matched. It does **not** prove that the
blocked cases are blocked — we did not attempt, for example, mail from the
DMZ, because SRV-WEB has no mail client. The containment argument there
rests on DMZ-IN (test A7) rather than on a direct email test.

**Bafoussam is not covered by a client test (confirmed 2026-12-01).** The
rules `172.16.1.128 0.0.0.31 host 172.16.0.135 eq smtp` and `eq pop3`
exist in **both** cores' copies of SERVERS-PROTECT, so a Bafoussam client
would be permitted exactly as Douala's is. But no mail account is
configured on BAF-PC01, so those two rules have never carried traffic and
their counters stay at zero. We checked rather than assumed: a send
attempted from BAF-PC01 returned an empty account and the Bafoussam SMTP
counter did not move, which is the evidence that nothing left the PC. S5
is therefore a **Douala ↔ HQ** test, deliberately, and we do not claim it
as proof for Bafoussam. What is proved for Bafoussam is the rule's
*presence and placement* (read from both cores), not its exercise.

---

## Department VLANs (D-30) — expectations written 2026-12-13, before running

Every "Expected" below was written **before** the test was run, per the rule
in docs/09. Results are filled in afterwards in the same row.

| ID | Test | Expected | Result | ✓ |
|---|---|---|---|---|
| **D4** | HQ departments get DHCP from the right pool | HQ-PC02/06 in **172.16.0.68–.94** mask /27 gw **.65**; HQ-PC04 in **.100–.126** gw **.97**; all DNS .134. The client never states its department — the server must choose from the **giaddr** the relaying SVI inserts (.66/.67 for VLAN 11, .98/.99 for VLAN 12) | **PASS.** HQ-PC02 **.71**, HQ-PC06 **.70** (HQ-HR), HQ-PC04 **.102** (HQ-IT), all /27, gateways .65/.65/.97, DNS .134. The clients stated nothing; the pool was chosen from giaddr alone | ✅ |
| **D5** | Douala departments get DHCP | DLA-PC02 in **172.16.1.34–.46** mask /28 gw **.33**; DLA-PC04 in **.50–.62** gw **.49** | **PASS.** DLA-PC02 **172.16.1.34**, DLA-PC04 **172.16.1.50**, mask 255.255.255.240, gateways .33 and .49 | ✅ |
| **D6** | Bafoussam departments get DHCP | BAF-PC02 in **172.16.1.170–.174** mask /29 gw **.169**; BAF-PC03 in **.178–.182** gw **.177**. These are the 5-address pools — the tightest in the plan | **PASS.** BAF-PC02 **172.16.1.170**, BAF-PC03 **172.16.1.178**, mask 255.255.255.248, gateways .169 and .177 — each the first address of its pool | ✅ |
| **V5** | Inter-VLAN routing at HQ, same switch | HQ-PC02 (VLAN 11) pings HQ-PC01 (VLAN 10) — **both on HQ-ACC1**. Expect success, and `tracert` to show a **first hop of 172.16.0.66**. ⚠ Not the HSRP VIP .65: a router answers from the **real address of the interface it used**, and the VIP is only what the client *addresses*. Seeing .65 here would mean something unexpected | **PASS.** Ping 3/4 (first lost to ARP), TTL 127 = one router hop. `tracert` hop 1 = **172.16.0.66**, exactly as predicted — the real Vlan11 address, not the VIP | ✅ |
| **V6** | Inter-VLAN routing at a branch | DLA-PC02 (VLAN 11) pings DLA-PC01 (VLAN 10), first hop **172.16.1.33** — the HR sub-interface, i.e. the frame went up the single trunk tagged VLAN 11 and came back down tagged VLAN 10. This is router-on-a-stick doing its whole job on one cable | **PASS.** `tracert` hop 1 = **172.16.1.33**, hop 2 = 172.16.1.6. One physical cable carried the frame up tagged VLAN 11 and back down tagged VLAN 10 | ✅ |
| **H8** | HSRP failover for the new groups | Shut HQ-CORE1 Gi0/1 (the H6 method). Tracking drops its priority 105→95 for **every** group, so HQ-CORE2 becomes Active for groups **10, 11, 12, 20 and 99** — not just the old three. HQ-PC04 (IT) keeps browsing `app.bank.internal` throughout. On restore, CORE1 preempts back on all five | **PASS.** Tracking dropped CORE1 to **95 on all five groups**; HQ-CORE2 became Active for **10, 11, 12, 20 and 99**. HQ-PC04 (VLAN 12) loaded `app.bank.internal` **while the link was down**. On `no shutdown` CORE1 preempted back to 105/Active on all five. ⚠ The first run looked like a failure and was not — see the browser-tool note | ✅ |
| **A10** | The new Bafoussam ACL lines work | BAF-PC02 (HR) and BAF-PC03 (IT) load `http://app.bank.internal`; the `172.16.1.168 0.0.0.7` and `172.16.1.176 0.0.0.7` permits increment on whichever core the traffic reaches. Without these lines the old `172.16.1.128 0.0.0.31` would not have covered them | **PASS.** Both loaded the page, and on HQ-CORE2 `172.16.1.168 0.0.0.7 ... eq www` reached **4 matches** and `172.16.1.176 0.0.0.7 ... eq www` **3 matches** — the new lines carrying their own traffic | ✅ |
| **A11** | The new departments are still filtered | BAF-PC02 and BAF-PC03 ping 172.16.0.132 → **blocked**. The permits are TCP 80/443 only, so ICMP falls to the final deny exactly as it does for every other user subnet | **PASS.** BAF-PC03 → 172.16.0.132: 100% loss, refused by **both** 172.16.2.2 (CORE1) and 172.16.2.6 (CORE2), and `deny ip any any` incremented. Browser works, ping does not — the rule is selective, not the link broken | ✅ |
| **N4** | Internet from the new departments | BAF-PC03 and DLA-PC04 ping 198.51.100.10 successfully, and `show ip nat translations` on BAF-R1 / DLA-R1 shows their private addresses mapped to the router's public address. This is the test that catches a missing `ip nat inside` on a new sub-interface | **PASS.** Both reached 198.51.100.10. BAF-R1 shows `172.16.1.178 → 203.0.113.14`, DLA-R1 `172.16.1.50 → 203.0.113.10` | ✅ |
| **R3** | Regression | S2, S5, A1, A5, N1 all still pass, and all four tunnel adjacencies still FULL | **PARTIAL.** S2 passes (DLA-PC01 → www.bank.internal → 172.16.0.180). S5 sent and collected. A1/A11 pass. **N1 passes** (manual GUI test — see below). All four tunnel adjacencies FULL | ✅ |

### N1 passes — and the hunt for a fault that was not there

**Result: PASS**, confirmed by hand in the Packet Tracer interface.
INTERNET-PC first loaded `http://198.51.100.1`, which returns a connection
reset because ISP-A runs no web server — used deliberately to clear the
browser's held page — and then `http://203.0.113.2`, which loaded the
default Packet Tracer page as designed.

**The automated attempts were the tool artefact again, not a network
fault.** INTERNET-PC had loaded 203.0.113.2 earlier in the project (it is
figure 6 in the report), so its browser already held that exact page.

The elimination table below was built while chasing this, and it is kept
because every line of it is true and useful: it is a record of a working
path being checked end to end. What it could not do was distinguish "no
reply" from "a reply identical to what the browser already had".

What we checked, and what each rules out:

| Check | Result | Rules out |
|---|---|---|
| `ping 203.0.113.2` from INTERNET-PC | 4/4, TTL 254 | The edge being unreachable |
| `show ip nat translations` on HQ-R1 | `198.51.100.10:1025` and `:1026` → `172.16.0.180:80` | The request not arriving — it **was** translated and forwarded to SRV-WEB |
| SRV-WEB HTTP service | `HTTP On`, port 80 | The service being off |
| `show access-lists DMZ-IN` on HQ-R1 | `permit ip 172.16.0.176 0.0.0.7 any` at **2713 matches**, deny not moving | DMZ-IN blocking the reply |
| HQ-R1 HSRP group 30 | **Active**, G0/2 up, VIP .177 | The asymmetric-NAT case of D-27 |
| SRV-WEB addressing | 172.16.0.180/29, gateway **172.16.0.177** | A wrong gateway on the server |
| Internal browse to 172.16.0.180 | HQ-PC02 loads it | SRV-WEB not serving at all |
| `ping 172.16.0.180` from INTERNET-PC | Unreachable | Nothing — that is N2 behaving correctly |

Every one of those checks says the path is healthy — and it was. The
table was pointing at a working network the whole time; we were reading a
tool's output as a measurement when it was not one.

### ⚠ A reporting trap that nearly cost us a false failure

The browser tool reports failure with *"still shows the page it had
before"* when the page it fetches is **byte-identical** to the one the
browser already holds. That is **not** evidence of failure. During H8 it
made a working network look broken — HQ-PC02 and HQ-PC04 appeared unable to
reach the application, and we were close to recording a regression. Loading
a **different** URL in between (`www.bank.internal`, which serves different
bytes) disambiguates it; after that both PCs loaded the application
normally, including during the failover.

⚠ **Correction (2026-12-14).** We first wrote that the other message,
*"no answer within 10s"*, does reliably mean no page arrived. **That is
wrong.** The tool reports *that* message too when the browser already holds
the page — which is exactly what happened with INTERNET-PC and N1, and it
sent us through a seven-step elimination hunt for a fault that did not
exist.

**Neither message proves a network fault.** The only reliable ways to tell
are to prime the browser with a **different** page first (one that serves
different bytes), or to run the test by hand in the Packet Tracer
interface. We have used both: `www.bank.internal` as the priming page for
the internal tests, and a manual GUI test for N1.

The general lesson is the one this project keeps relearning in new
costumes: **a tool's failure message is evidence about the tool as well as
about the network.** Before believing a negative result, check that the
instrument can tell a negative from a repeat.

