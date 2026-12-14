# Implementation log

Dated journal. One entry per working session: what was done, why, what broke,
and how it was fixed.

## Traps to watch for

Standing reference, not a dated entry. Things that have bitten us or are known
to bite, kept at the top so they are easy to find during a build.

- **Packet Tracer auto-fills the classful mask.** Type an address starting
  172.16 into a device and PT fills the mask in as 255.255.0.0, because 172.16
  is "class B" under the old classful rules. Our masks are /25, /26, /27, /28
  and /30 — never /16. **Always overwrite the mask after typing the IP**, on
  every PC, every switch SVI and every router interface. This one is silent:
  the address looks right, and the subnet is simply wrong.
- **2911 routers need the securityk9 licence before any crypto works.** IPsec,
  ISAKMP and crypto map commands are rejected until the licence is enabled and
  the router has been reloaded. Enable it and reload *before* starting the VPN
  layer, otherwise the commands fail in a way that looks like a typo.
- **The 3650 needs a power supply added by hand** in PT's Physical tab, or it
  does not power on at all. This is one of the reasons we moved the HQ cores to
  the 3560-24PS (see D-09 in docs/02-design-decisions.md). Noted here in case
  we ever put a 3650 in the file.
- **First launch of PT on Linux must be from a terminal** so the EULA prompt
  can be accepted. Launching from the desktop icon before that has been done
  once can fail without a clear message.
- **`pt_screenshot` ignores an absolute `output_dir`** and appends a second
  `.png`. It writes into `~/PacketTracerMCP/<flattened-path>/` instead. Move
  the file into `screenshots/` by hand afterwards. (Found 2026-11-29.)
- **`claude mcp list` saying "Connected" does not mean PT is reachable.** It
  only proves the MCP server process starts. Use `pt_bridge_status` for the
  real answer. (Found 2026-11-29.)
- **The MCP extension menu entry is "MCP Control Center", not "MCP BUILDER"**
  as the bundled skill docs claim, and `~/pt/extensions/` stays empty even
  after a successful install. (Found 2026-11-29.)
- **`passive-interface default` catches interfaces created *later* only when
  the config is replayed, not when it is typed.** Typing
  `passive-interface default` and then creating a Tunnel interface by hand
  leaves the tunnel **active** — but reopening the `.pkt` replays the
  startup-config top to bottom, the OSPF block is parsed first, and this time
  the tunnel **is** passive. Same config, different behaviour, and only on a
  cold start. **PT also rejects `no passive-interface Tunnel1`**, so the
  tunnel cannot be carved out of the default. Use an explicit passive list
  instead. (Found 2026-11-30 — see D-26.)
- **A live test cannot prove configuration durability.** Anything that
  depends on the order the config is applied in only shows up after a
  `reload` or a `.pkt` reopen. If a behaviour might be order-dependent,
  reload the device and watch the boot log. (Learned 2026-11-30.)
- **`pt_backup_config` does not actually write a file.** It accepts an
  `output_dir` and returns the full startup-config in its result, but no file
  appears there or anywhere else (checked `~/PacketTracerMCP/` and the whole
  home directory). Treat it as a **read** tool: the files in
  `configs/backup/` have to be written by hand from what it returns. Worth
  knowing, because the files sat silently stale for a whole layer before we
  noticed. (Found 2026-11-30.)
- **Always start a config batch with `enable`.** A console left in user
  mode (`Router>`) rejects `configure terminal` itself, and then every
  command in the batch is typed at a `>` prompt where it does nothing. A
  reload leaves the console in user mode, so this bites right after one.
- **`[ok]` from the MCP bridge means "no error text came back", not "the
  device accepted this".** We have seen `[ok]` on commands typed at a user
  mode prompt that were never applied. **Always read the prompt shown in
  the output** (`>` vs `#` vs `(config)#`) and read the config back with a
  `show`.
- **A bare `exit` at the `#` or `>` prompt logs the console out**, and the
  bridge then times out for 30 s waiting for a prompt that says
  `Press RETURN to get started`. Use `end` to leave config mode, and only
  use `exit` to climb out of a submode you are certain you are in.
- **PT's `crypto ipsec transform-set` does not open a submode.** On real
  IOS it drops you into `(cfg-crypto-trans)`; in PT it is a one-liner and
  you stay in global config. An `exit` after it leaves config mode
  altogether. (Found 2026-11-30.)
- **PT cannot present or capture its GUI panels on Linux.**
  `pt_ui_mode("ui")` answers "presenting in PT's GUI only works on
  Windows", so the Simulation panel and the **PDU Details** window cannot be
  screenshotted through the MCP. `pt_screenshot` returns only the topology
  canvas. Workaround: `pt_read_packet_trace` returns the same per-OSI-layer
  text as the PDU Details panel — save that instead. (Found 2026-11-30.)
- **`pt_send_pdu` does not fire from a switch SVI.** From BAF-SW1 (Vlan99
  addressed) it reported `added` and produced zero frames; between two
  routers it worked. Prefer traffic the network already generates (OSPF
  hellos) over injected PDUs when something must be captured.
- **The first packet matching a crypto ACL is always lost.** IPsec cannot
  protect a packet before the SA exists, so that packet triggers the IKE
  negotiation and is dropped (`!.!!!`, and `#send errors 1` at the far
  end). Expected behaviour — do not debug it.
- **The Simulation event list's Type column does NOT tell you whether a
  packet is encrypted.** PT labelled the *same* encrypted Tunnel1 hello as
  `OSPF` / `224.0.0.5` at one moment and `IPsec` / `203.0.113.2` at
  another. Only the **per-layer decision log** is trustworthy: look for
  `ESP encrypts the received packet` on the way out and `ESP finds a
  matching SPI` on the way in. (Found 2026-12-01 — it had led us to write
  a weak V3 proof.)
- **Check which file PT actually has open before trusting anything.**
  `pt_project_metadata` reports `saved_filename`. We spent a session
  debugging "the VPN has disappeared" when PT had simply loaded an older
  snapshot. Corroborating signs: the console sits in **user mode** with
  "console primed", and `show version` reports a tiny uptime with
  `System returned to ROM by power-on`.
- **An entry added to an ALREADY-BOUND crypto map goes live the instant it
  is complete.** There is no "apply" step. Build the unbound end first,
  then land the live entry and the far end's binding together.
- **`no crypto map BANK-MAP` on an interface unbinds ALL entries.** Once a
  map holds two tunnels, that command takes down a working one too. The
  rollback for a live map is always the single entry number:
  `no crypto map BANK-MAP 20`.
- **PT misattributes `#recv errors` between SAs sharing one crypto map.**
  With two peers, one SA's inbound packet count is added to the *other*
  SA's recv-error counter (exactly equal, including the starting value).
  The `show crypto ipsec sa` output is also malformed and the SAs collide
  on `conn id`. Verify by comparing the far end's `encaps` with the local
  `decaps`. (Found 2026-12-01.)
- **The MCP bridge SERIALISES calls — you cannot overlap a long ping with
  a config change.** Two `pt_cli` calls sent together appear simultaneous
  because both are fast, but a `pt_host_command` ping of 90-200 packets and
  a `pt_cli` shutdown run one after the other. Any test needing traffic to
  flow *during* a failure must be measured from **log timestamps**, not
  from a lost-ping count. (Found 2026-12-01 — it invalidated three V4
  attempts.)
- **Use TTL to prove a capture spanned a failover.** From a Douala PC to
  SRV-APP the TTL is 125 via HQ-R1 and 124 via HQ-R2. A ping run that does
  not show the TTL change did not span the event, whatever its loss count
  says.
- **Let NTP poll several times before judging it.** A client shows
  `Clock is unsynchronized, stratum 16` with a huge offset at first; PT
  steps the clock by itself once `reach` climbs (37 → 377). We nearly
  added an unnecessary `clock set` bootstrap on twelve devices because we
  read `show ntp status` too early.
- **PT's `ping -n <count>` works on a PC** and reports a loss count. It
  runs at about **1.07 s per packet** (measured: 213 s for 200 packets,
  bracketed between two NTP-synced `show clock` reads).
- **`pt_host_ip_config(mode="dhcp")` often returns an APIPA 169.254.x.x
  address while still reporting `lease: true`.** Follow it with
  `pt_host_command(host, "ipconfig /renew")`, which works immediately.
- **PT's `show ip dhcp pool` under-reports excluded addresses** — it said
  `Excluded addresses: 1` for a five-address exclusion that had in fact
  been applied. Verify by looking at the first lease handed out, not the
  counter.
- **PT seeds its factory `serverPool` from the server's own subnet**, with
  a range that overruns its own mask and a gateway/DNS of 0.0.0.0. Delete
  it, or it can answer a request it should never have matched.
- **`pt_web_browser` cannot tell "load failed" from "served a
  byte-identical page"** — it returns `ok=false` with a warning in both
  cases. Request a *different* page (e.g. `/helloworld.html`) to prove
  name resolution and HTTP really work.
- **There is no MCP setter for a Server-PT's NTP service.** DHCP, DNS,
  HTTP, TFTP, FTP, SYSLOG and EMAIL have one; NTP must be switched on in
  the GUI.
- **IOS logs no `%SPANTREE` state transitions by default**, so STP
  convergence cannot be timed from syslog. `%HSRP-6-STATECHANGE` and
  `%OSPF-5-ADJCHG` are logged and can. (Confirmed 2026-12-01 during F2.)
- **A 3560 has no power button in Packet Tracer.** To simulate a switch
  failure, shut all its ports instead — but record that this is gentler
  than a power loss: the device keeps running, keeps its configuration
  and keeps its clock.
- **Check what your test target is cabled to before measuring a failover.**
  F2 pinged SRV-APP, which is single-homed to HQ-CORE1, so shutting
  HQ-CORE1's ports unplugged the server itself and the "outage" was just
  the length of the induced fault. Pick a target reachable independently
  of the device being failed.
- **PT has crashed four times, and the pattern is "the second device of
  a pair, reloaded or reconfigured in quick succession".** The first two
  hit the second **3560**: reloading HQ-CORE2 right after HQ-CORE1, and
  applying an outbound ACL to HQ-CORE2's SVI right after HQ-CORE1's. The
  third and fourth hit **routers**, which breaks the "it is a 3560
  problem" theory we had: the fourth was during **BAF-R1's reload**, the
  fourth router reloaded in a single run (HQ-R1, HQ-R2, DLA-R1, then
  BAF-R1). PT's process disappeared entirely, mid-reload, and the bridge
  reported "not connected over any channel".
  **So: snapshot before every reload, not just before the second core,
  and leave a gap between consecutive reloads.** Nothing was lost in the
  fourth crash only because every router's `startup-config` had been
  saved and the project snapshotted *before* the reload sequence began —
  reopening the file rebuilt the state from NVRAM. That is the habit
  worth keeping: a crash costs nothing if the last save is recent.
  Correlation, not proven cause. (2026-12-01.)
- **A `permit ip any any` ACL cannot test whether ACLs are enforced** — it
  behaves identically enforced or ignored. Use a rule with a visible
  effect (a `deny` you can ping against).
- **An SVI ACL is only crossed by INTER-VLAN traffic.** Two hosts in the
  same VLAN are switched and never touch the SVI, so they cannot test an
  ACL applied to it. Probe from a different VLAN.
- **The source address of an ICMP "Destination host unreachable" names
  the device that filtered the packet.** With SERVERS-PROTECT on both
  cores, a deny from 172.16.0.2 means HQ-CORE1 dropped it and one from
  172.16.0.3 means HQ-CORE2 did — which is how we proved the standby
  core's ACL copy really works.
- **A security control on one half of a redundant pair is not a control.**
  Always force the failover and re-run the test on the standby, or the
  first real failover removes the protection silently.
- **HWIC-1GE-SFP is unusable in PT** — the port appears but there is no
  `GLC-T` SFP in the catalogue to fit, the port stays down, and
  `pt_add_link` fails with "link not found on GigabitEthernet0/0/0".
  Use **HWIC-4ESW** instead, put the address on `interface Vlan1`, and
  cable with a **straight-through** (it is a switchport, not a routed
  port). (Found 2026-12-01.)
- **"No NAT translations" proves nothing on its own.** Always show that
  NAT *is* working for other traffic in the same table, or the absence of
  entries could just mean NAT is misconfigured.
- **ALWAYS start a pt_cli batch with `enable`.** This cost three separate
  wasted batches in the ACL/NAT layer alone (HQ-R2 NAT, both cores'
  MGMT-ONLY). The console drops back to user mode on its own between
  calls, and every config line then fails while some still report `[ok]`.
- **A deny-everything-else ACL on an interface carrying HSRP will kill
  HSRP** unless a permit covers it. HSRP hellos go to 224.0.0.102, so a
  `deny <subnet> <internal>` does NOT catch them, but the implicit deny
  at the end will. The symptom (two routers both Active) looks nothing
  like an ACL problem.
- **The bridge CAN answer `Password:` and `[yes/no]` prompts** — pass the
  answer as the next item in the `commands` list. This is how `enable`
  works after `enable secret`, and how an `ssh -l user host` login is
  driven from a PC with `inputs`. (The securityk9 EULA remains the one
  prompt that could not be answered this way.)
- **PT rejects `crypto key generate rsa modulus 2048` as one line.** Use
  the interactive form and answer the modulus prompt with the next
  command. `ip domain-name` must be set first — the key is named
  `hostname.domain`.
- **A multi-line `banner motd` costs a full timeout per line**, because
  the console returns no prompt while in text-entry mode. Use a
  single-line banner: `banner motd #TEXT#`.
- **Never put `exec-timeout` on `line con 0`** — the console is how the
  bridge drives every device, and an idle logout would cut it off.
- **Applying a control to "the VTY lines" is not the same as applying it
  to every VTY line.** Routers and switches have `0 4` **and** `5 15`;
  lines are allocated lowest-free-first, so an unprotected `5 15` is
  reachable by anyone who first occupies `0 4`. Always verify with
  `show running-config | begin line vty` and read **both** blocks.
- **IPsec security associations can expire (3600 s) and NOT renegotiate.**
  Phase 1 still reads `QM_IDLE / ACTIVE` while phase 2 is empty
  (`current outbound spi: 0x0(0)`, no esp sas), so the router believes it
  has a working channel and traffic does **not** trigger a rebuild.
- **Packet Tracer has no `clear crypto` command of any form** — not
  `sa`, `isakmp`, `ipsec sa` or `session`. The caret falls on `crypto`
  itself.
- **The only recovery that worked for a stuck phase 2 was a reload.**
  `copy running-config startup-config` then `reload` on the affected
  router. Both phases renegotiate from nothing during boot: fresh SPIs,
  `Status: ACTIVE` inbound and outbound, counters climbing, and every
  OSPF adjacency back without further intervention. Re-applying the
  crypto map to the outside interface is the less disruptive fix in
  theory, but a reload is what we actually used and it was clean.
  Verified 2026-12-01 on HQ-R1: SPIs `0x2A208E29` and `0xCBFBBF36`,
  three FULL adjacencies, NTP re-synced to SRV-NET by itself, and DMZ
  HSRP group 30 preempted back to Active on its own.
- **The same expiry hit both HQ routers and only one of them stuck.**
  Identical configuration, identical peer count, same lifetime, same
  moment. HQ-R2 renegotiated normally; HQ-R1 did not. No difference
  found. Do not assume "two peers" or any other property is the
  trigger — the lifetime expiry is what we can establish, the
  asymmetry is not.
- **Mitigation for demonstrations:** raise the phase-2 lifetime with
  `crypto ipsec security-association lifetime seconds 86400` so a rekey
  cannot fall due mid-session. This is a lab compromise, not good
  practice — shorter lifetimes limit how much traffic one key protects.
- **The SA lifetime is NOT negotiated to the lower of the two ends in
  PT — each end counts down its own, and only a reload refreshes it.**
  After setting 86400 on all four routers and saving, we reloaded only
  the two HQ routers. The *same* security association then reported two
  different lifetimes at its two ends: SPI `0x64F3B68B` read
  **86350 s** on HQ-R2 and **3576 s** on DLA-R1. The branch routers had
  86400 in both running-config and startup-config, yet their crypto
  engines kept using the old 3600 for SAs. Consequence: a router you did
  not reload will still try to rekey at ~3600 s, which is the event that
  fails. **Every router at both ends of a tunnel must be reloaded**, not
  just one end. Verify per-tunnel with `show crypto ipsec sa` on *both*
  peers — checking one end is not enough. (Found 2026-12-01.)
- **`show crypto ipsec security-association lifetime` does not exist in
  PT**, though the matching config command is accepted. The caret lands
  on `security-association`. Read the value back from
  `show running-config | include crypto ipsec`, and the effective value
  from the `remaining key lifetime` field of `show crypto ipsec sa`.
- **The console logs out on its own after the IOS default idle timeout
  (10 minutes), and a batch sent after a pause then lands in USER mode
  where every configuration line is silently rejected.** This is *not*
  our `exec-timeout 5 0`, which docs/08 deliberately puts on the VTY
  lines only — `line con 0` is verified bare on the cores, so the
  hardening rule held. It is simply IOS's default. Practical rule:
  **send `["enable", "<password>"]` as its OWN call, confirm the prompt
  is `Device#`, and only then send the configuration batch.** Putting
  `enable` at the head of the same batch is not enough: if the session
  is *already* enabled the password line is consumed as a command (a
  harmless `% Unknown command`), and if the session has timed out the
  whole rest of the batch is rejected in user mode. If a batch comes
  back with the prompt as `Device>` rather than `Device#`, assume
  nothing was applied and verify before retrying. Hit twice:
  HQ-CORE2 in stage 2 (30 lines) and again in stage 5 (15 lines),
  2026-12-13 — nothing applied either time. (Hit on HQ-CORE2
  during stage 2, 2026-12-13: all 30 lines rejected, nothing applied,
  confirmed with `show ip interface brief` before the retry.)
- **A reloaded router's console drops to user mode, and queued commands
  are then eaten as password attempts.** Sending
  `["enable","configure terminal", ...]` to a router sitting at
  `Router>` with an enable password produced `% Bad secrets` and silently
  discarded the rest. Send `["enable","<password>"]` as its own call,
  confirm the `#` prompt, then send the configuration.
- **Classic PVST+ in PT transitions an alternate port to forwarding far
  faster than its own timers.** `show spanning-tree` reports
  `protocol ieee` with `Forward Delay 15 sec`, so losing a root port
  should cost ~30 s (listening + learning). Measured in F2b: the whole
  outage, STP transition *and* HSRP failover together, was ~7 s. Do not
  quote a PT convergence time as what classic PVST+ would achieve on
  real hardware. (Found 2026-12-01.)
- **`show crypto isakmp sa` is not a tunnel health check.** It reports
  phase 1 only, and will read `ACTIVE` while phase 2 is empty and no
  traffic is passing. Use `show crypto ipsec sa` and look for climbing
  `#pkts encaps`/`#pkts decaps`.
- **Bouncing a tunnel interface does not clear a stale phase-1 SA.**
  `shutdown`/`no shutdown` on the Tunnel restarts GRE but leaves IPsec
  exactly as it was.
- **PT rejects the `| include` pipe on some show commands.** It works on
  `show running-config`, but **`show vtp status | include ...`,
  `show startup-config | include ...` and `show crypto ipsec sa |
  include ...` all fail** with "% Invalid input detected". Run those
  unfiltered. (Found 2026-11-30; crypto case 2026-12-01.)
  **`show vlan brief | include ...` fails too, and `| include` does not
  accept `|` alternation** between patterns — `include Root ID|Priority`
  is rejected. One literal pattern, or run it unfiltered. (2026-12-13.)
- **`switchport trunk allowed vlan add` takes ONE vlan id in PT, not a
  list.** `add 11,12` is rejected with the caret on the comma; `add 11`
  then `add 12` as two separate commands works and the result is
  identical. (Real IOS accepts the list, so this is a simulator limit.)
  (Found 2026-12-13.)
- **`pt_backup_config` no longer has an `output_dir` parameter at all.**
  An earlier trap here said it accepted one and silently ignored it; in
  the current build the parameter is gone, so backups must be written to
  disk by hand either way. Correcting the record rather than leaving a
  note that is no longer true.
- **Generating one device's config from its twin by substitution is a
  trap, and verifying caught two real errors.** Producing HQ-CORE2 from
  HQ-CORE1 looked safe — the two are symmetric. It was not. (1) The SVI
  MAC addresses are **not** in the same order: CORE1 runs .8801/.8804/
  .8805/.8802/.8803 for Vlan10/11/12/20/99 (creation order over the
  project's life) while CORE2 runs .2101-.2105 in plain VLAN order.
  (2) **`standby <n> priority 100` does not appear in the running-config
  at all**, because 100 is the IOS default and IOS omits defaults — so
  the generated file invented five lines that do not exist. Always diff a
  generated config against `show running-config` on the real device.
  (2026-12-14.)
- **The web-browser tool cannot tell "no reply" from "the same page
  again", and reports BOTH as failure.** If the browser already holds the
  page being requested, the tool returns either *"still shows the page it
  had before"* **or** *"no answer within 10s"* — we have seen both for a
  path that was working. Neither message proves a network fault. Twice in
  one day this nearly produced a false bug report: once during H8 (a
  working VLAN 11/12 looked unable to reach SRV-APP) and once for N1,
  where it triggered a seven-step elimination hunt before a manual GUI
  test showed the page loading normally.
  **How to get a trustworthy answer:** prime the browser with a
  *different* URL first, one that serves different bytes (we use
  `www.bank.internal`, which returns PT's default page rather than the
  application page), or run the browse by hand in the PT interface. In
  the GUI, `http://198.51.100.1` is a useful primer from outside — ISP-A
  runs no web server, so it returns a connection reset and clears the
  held page. (2026-12-13/14.)
- **A shut access port keeps its VLAN membership, and `show vlan brief`
  still lists it.** After parking the six freed ports, each still
  appears under VLAN 10 in `show vlan brief` — that view shows
  configuration, not operational state. `show interfaces <port> status`
  is the one that tells the truth: `disabled`. Do not read a port out of
  `show vlan brief` and conclude it is live. (2026-12-13.)
- **`show running-config interface <port>` does not exist in PT.** Use
  `show running-config | begin interface <port>`, which prints from
  there to the end of the config.
- **The IPsec phase-1 fault recurred a third time (2026-12-13), on the
  HQ-R2 ↔ BAF-R1 pair**, during the department build. Same signature as
  the two before it: branch end `MM_NO_STATE` with conn-id 0, HQ end
  `MM_KEY_EXCH`, and the tunnel interface showing `Last input never,
  output never` with 0 packets — so no traffic to retrigger a
  negotiation the far end will not complete. Reloading **HQ-R2** cleared
  it; both its adjacencies were back during boot (Douala at 26 s,
  Bafoussam at 30 s) and HSRP group 30 returned to Standby at 28 s,
  leaving HQ-R1 Active.
  **No causal link is claimed to the work in progress.** It appeared
  during the VLAN/sub-interface stage, in which nothing touching crypto
  was configured — the changes were LAN-side sub-interfaces, OSPF
  passive entries and DHCP pools, none of which affect a crypto ACL that
  matches GRE between two public addresses. The honest statement is that
  it appeared at that time and that we cannot rule out coincidence.
  Running count of which end was stuck: HQ-R1 once, DLA-R1 once,
  HQ-R2 twice — still no pattern by router or by role.
- **A Server-PT DHCP pool cannot be renamed — and the factory
  `serverPool` comes back.** There is no rename: a "rename" is create
  the new pool, then delete the old one, and the order matters. We
  created `HQ-OPS` (/26) *before* deleting `HQ-USERS` (/25), which left
  both present for a moment with **overlapping** subnets; nothing was
  renewing at the time, but a client asking in that window could have
  matched either. Safer order is delete then create, or do it while no
  client is renewing. Separately, `serverPool` had been deleted earlier
  in the project and was present again — delete it whenever it
  reappears, since a pool with gateway 0.0.0.0 that answers for
  172.16.0.128 is exactly the wrong answer to hand a client.
  (2026-12-13.)
- **The HQ cores use `passive-interface default` with `no
  passive-interface` exceptions — the OPPOSITE style to the branch
  routers**, which use an explicit passive list (D-26). Both are correct;
  they just read differently. Check which style a device uses before
  adding an interface, and verify the result in `show ip protocols`
  under `Passive Interface(s)`, not by assuming the style. On the cores,
  Vlan11 and Vlan12 inherited the default *and* were set explicitly;
  both appear in the passive list. (2026-12-13.)
- **A new SVI gets its MAC from PT automatically**, continuing the
  chassis pattern (HQ-CORE1 `0009.7c39.88xx`, HQ-CORE2 `00d0.bc0a.21xx`).
  The `mac-address` lines in the saved configs are PT's, not hand-typed —
  do not invent values when adding an SVI. Verified: Vlan11 and Vlan12
  received `.8804`/`.8805` and `.2104`/`.2105`, unique on each switch.
- **An existing OSPF `network` statement can already cover a new
  subnet.** `network 172.16.0.0 0.0.0.127 area 0` on the cores covers
  .0–.127, so the new /27s at .64 and .96 were advertised with no new
  statement — confirmed by `show ip route 172.16.0.64` on HQ-R1 showing
  it learned via OSPF from 172.16.2.243. Read the existing statements
  before adding more; a redundant overlapping statement is a future
  puzzle for no gain.
- **Never retype `switchport trunk allowed vlan <list>` to add a VLAN.**
  The bare form *replaces* the list. Our inter-core trunks carried
  `10,20,99,999` while the access trunks carried `10,99,999`, so one
  "consistent" explicit list across every trunk would have silently
  dropped **VLAN 20** from Fa0/23-24 and split the servers VLAN between
  the cores. Always `add`, and always read back `show interfaces trunk`
  on **both** ends: the inter-core trunks must still show 20.
  (Caught at review before it was applied, 2026-12-13.)
- **PT's startup-config display splits the allowed-VLAN list onto separate
  lines.** A trunk configured as `switchport trunk allowed vlan 10,99,999`
  shows up in the startup-config as three lines — `10`, `99`, `999`. The
  device is configured correctly and `show running-config` shows the proper
  comma form; it is the startup-config rendering that is wrong. Consequence:
  **a startup-config dump cannot be pasted back into a device as-is.** The
  files in `configs/backup/` are written with the comma form for that reason.
  (Found 2026-11-30.)
- **Reloading a 3560 through the MCP crashed Packet Tracer.** Reloading
  HQ-CORE1 worked; reloading HQ-CORE2 immediately afterwards took the whole PT
  process down (no process, no AppImage mount, nothing in `~/pt/saves/`). Any
  unsaved topology was lost. **Save a `.pkt` snapshot before any reload**, and
  prefer not to reload two devices back to back. (Found 2026-11-30.)
- **Save a `.pkt` snapshot before anything risky, even mid-layer.** A snapshot
  is a cheap safety net, not a claim that the layer is finished. Losing an
  hour of verified configuration to a crash is entirely avoidable.
  (Learned the hard way 2026-11-30.)
- **Packet Tracer forwards data over an EtherChannel but does not run
  spanning tree across it** (observed in our PT 9.0.1 build). Both ends report
  the Port-channel as `Desg`, so no BPDUs are exchanged over it, the far core
  picks an absurd high-cost root path through an access switch, and the
  resulting ring is never blocked. Full evidence in D-25. If you need a
  bundle between two switches *and* a redundant path around it, expect this.
  (Found 2026-11-30.)
- **The securityk9 licence cannot be enabled through the MCP bridge.**
  `license boot module c2900 technology-package securityk9` returns `[ok]`
  and stores **nothing** — it never appears in `show running-config`, and
  `show version` still reports `security  disable  None  None` after a
  reload. The command needs an interactive EULA answer (`ACCEPT? yes`) that
  the bridge cannot supply, and no prompt is ever shown. **Type it in the PT
  GUI CLI instead**, accept the EULA, `write memory`, reload. Confirmed
  working that way. Note also that `show license all` claims
  "Active, EULA accepted" while `show version` says `disable` — the two
  disagree, and `show version` is the one telling the truth.
  (Found 2026-11-30.)
- **PT hides `encryption aes 256` from `show running-config` under
  `crypto isakmp policy`,** even though it is NOT a default (the IOS default
  is DES). `show crypto isakmp policy` confirms AES-256 is really applied.
  **Verify phase 1 with `show crypto isakmp policy`, never with the running
  config** — reading the config alone would suggest DES, and would hide a
  genuine encryption mismatch between two peers, which stops a tunnel from
  negotiating. (Found 2026-11-30.)
- **OSPF does not run SPF when a tunnel interface is added — you must
  `clear ip ospf process` on BOTH ends.** After a GRE tunnel came up and the
  adjacency reached FULL, both routers had a *fully synchronised* LSDB and
  **zero** OSPF routes. Flooding worked; SPF never ran. The giveaway was the
  LSA ages: the far router's router-LSA was 1198 s old with **3 links**,
  generated before the tunnel existed. After the clear it became age 7 with
  **5 links** and routes appeared instantly. Clearing one end only fixes that
  end. **A FULL adjacency is not evidence that routing works** — check
  `show ip route ospf`. (Found 2026-11-30.)
- **`passive-interface default` does not cover interfaces created later.**
  `show ip protocols` lists the passive set as a snapshot from when the
  command was issued; a Tunnel created afterwards never appears in it. Also
  `no passive-interface Tunnel1` is **rejected outright** — PT will not accept
  a Tunnel interface as an argument. Convenient here, but it means the command
  is not the blanket guarantee it is on real IOS. (Found 2026-11-30.)
- **`description` and `keepalive` are both rejected on a Tunnel interface**
  in PT. No tunnel descriptions, and no way to detect a dead tunnel faster
  than the OSPF dead interval. (Found 2026-11-30.)
- **`copy running-config startup-config` can silently not happen.** On two
  devices the console reset mid-command (`con0 is now available / Press
  RETURN`) and the save never completed, even though nothing looked like an
  error. Always verify afterwards with `pt_backup_config` — an `[OK]` is not
  proof. `write memory` is the safer form because it has no filename prompt
  to answer. (Found 2026-11-30.)

---

## 2026-11-29 — Environment and tooling setup

### Environment

| Item | Value |
|---|---|
| OS | Zorin OS 18.1 (Ubuntu 24.04 "noble" base) |
| Kernel | 7.0.0-44-generic (#44~24.04.1-Ubuntu, x86_64) |
| Machine | ThinkPad X1 Carbon 7th gen |

### Versions installed

| Component | Version | Notes |
|---|---|---|
| Cisco Packet Tracer | 9.0.1 | AppImage at `/opt/pt/packettracer.AppImage`, launcher `/usr/local/bin/packettracer`; installed from `CiscoPacketTracer_901_Ubuntu_64bit.deb` |
| Claude Code | 2.1.251 | `~/.local/bin/claude` |
| uv / uvx | 0.13.10 (x86_64-unknown-linux-gnu) | installed 2026-11-29 via the official script to `~/.local/bin` |
| packet-tracer-mcp | 0.12.0 | run on demand by `uvx` (37 packages in the uv cache), not permanently installed; matches the extension release |
| MCP-Control-Center.pts | v0.12.0 (release "PKA Builder: custom exams for CCNA classes", published 2026-11-11) | 28,666 bytes, sha256 `d2ef03725f0c7128583a8b2a5f6a5e84c477f1ba125c28123da9a9930981f1d0`, saved to `~/Downloads/` |
| libopengl0 | 1.7.0-1build1 | already present |
| libts0t64 | not installed | not needed — PT runs without it, see below |

### What was done

1. Confirmed the OS and kernel (`/etc/os-release`, `uname -a`).
2. Read the project's `llms-install.md` (written for AI agents) and followed the
   Linux + Claude Code path. It matched the plan given, with one difference
   worth noting: the guide states that the Linux AppImage has no extensions
   folder, but this install *does* have `~/pt/extensions/` (currently empty).
   The extension is still being added through the PT GUI, as planned.
3. Installed `uv` 0.13.10 with the official script
   (`curl -LsSf https://astral.sh/uv/install.sh | sh`). No `sudo` was needed —
   it installs to `~/.local/bin`, which is already on `PATH`.
4. Registered the MCP server at user scope:
   `claude mcp add --scope user --transport stdio packet-tracer -- uvx packet-tracer-mcp --stdio`
   → written to `~/.claude.json`. `claude mcp list` reports
   `packet-tracer: uvx packet-tracer-mcp --stdio - ✔ Connected`.
5. Installed the agent skill: `uvx packet-tracer-mcp install-skill`
   → `~/.claude/skills/packet-tracer/` (`SKILL.md` + `reference/`).
6. Downloaded `MCP-Control-Center.pts` v0.12.0 from GitHub Releases into
   `~/Downloads/`.
7. Scaffolded this project folder and initialised a git repository.

### Packet Tracer state

`~/pt/` is populated (`saves/`, `templates/`, `nets`, `PT.conf`,
`PT-77540B8C.conf`) with logs from 2026-11-29 18:27, which is consistent with
PT having been launched successfully and the EULA accepted. The log files
themselves are encrypted by PT, so the EULA flag could not be read directly.
No GUI was launched by the agent.

### Libraries

The guide mentions `libopengl0` and `libts0t64` for recent Ubuntu.
`libopengl0` 1.7.0-1build1 is already installed; `libts0t64` is not, and PT
runs anyway. No `apt install` was run. If PT later fails to start or reports a
missing shared library, the fix to propose is
`sudo apt install libopengl0 libts0t64` — to be approved first.

### Problems and fixes

- The first `uvx packet-tracer-mcp` invocation took over two minutes because it
  was downloading the package and its 37 dependencies into the uv cache;
  subsequent runs start from cache. Not an error, just slow the first time.
- `uvx packet-tracer-mcp --version` is not a recognised flag — it starts the
  server and hangs instead of printing a version. The version was read from the
  uv cache (`packet_tracer_mcp-0.12.0.dist-info`) and confirmed against PyPI.

### Still to do by hand

- Restart Claude Code so the new MCP server and skill are loaded.
- Add the `.pts` in Packet Tracer:
  Extensions → Scripting → Configure PT Script Modules → Add… →
  `~/Downloads/MCP-Control-Center.pts`, then enable it and open its window.
- Verify with `pt_bridge_status`.

---

## 2026-11-29 (later) — MCP bridge verification and smoke test

### What was done

Verified the MCP → Packet Tracer bridge end to end, then ran a throwaway
connectivity test in a new empty PT file. Nothing in this entry touches the
real project topology.

### Problem 1 — the two "connected" checks disagreed

`claude mcp list` reported `packet-tracer … ✔ Connected` while
`pt_bridge_status` reported **"Packet Tracer is NOT connected over any
channel."** These measure different things, and only the second one matters:

- `claude mcp list` only proves the MCP **server process** launches and answers
  the protocol handshake. It never contacts Packet Tracer, and would say
  "Connected" even with PT uninstalled.
- `pt_bridge_status` tests the real chain:
  MCP server → bridge on `127.0.0.1:54321` → PT extension → PT Script Engine.

**Cause:** Packet Tracer was not running (no process, no `/tmp/.mount_packet*`
mount) and the `.pts` extension had not yet been added through the GUI. The
server half was healthy throughout — the Python process was listening on
`127.0.0.1:54321` with a token at `~/.local/state/packet-tracer-mcp/bridge_token`.
The bridge opens **lazily**: nothing listens until the first `pt_*` call, so
"not connected" immediately after a restart is not by itself a fault.

**Fix:** launch PT and add the script module by hand. No code change needed.

### Problem 2 — the "MCP BUILDER" menu entry does not exist

The bundled skill documentation says to open **Extensions → MCP BUILDER**. That
name is outdated. What `MCP-Control-Center.pts` actually registers is
**MCP Control Center**. Looking for "MCP BUILDER" finds nothing.

Also worth recording: **the extension window does not need to be open.** With
the window closed, the bridge falls back to a file-bridge through
`~/PacketTracerMCP/` and everything works, just slightly slower than HTTP.
Opening the window buys the HTTP channel and a log panel, nothing more.
After adding the script, `pt_bridge_status` reported:
`CONNECTED over file-bridge (the window is closed, but PT is still open with the extension).`

Note that `~/pt/extensions/` stays **empty** even after a successful add — PT
records the module elsewhere, so an empty folder there is not evidence of a
failed install.

### Problem 3 — `pt_screenshot` ignores an absolute `output_dir`

Called with `output_dir=<project>/screenshots` and `filename=smoke-test.png`,
the tool wrote to:

```
~/PacketTracerMCP/_home_<user>_Documents_..._labs_subnetting_sc/smoke-test.png.png
```

It flattened the absolute path into a directory **name** (truncated at `_sc`)
under its own bridge folder, and appended a second `.png`. The image itself was
fine (valid PNG, 1034×504).

**Workaround:** let it write where it wants, then move the file into
`screenshots/` and fix the name. Worth remembering for every later phase
screenshot.

### Smoke test

New empty file (confirmed `DEVICES:0|LINKS:0` and `saved_filename: ""` before
touching anything). PT version reported: **9.0.1.0858**.

Built by hand with `pt_add_device` / `pt_add_link` — deliberately **not**
`pt_full_build` or `pt_plan_topology`, per CLAUDE.md rule 2, so the test
exercises the same tools the real build will use.

| Device | Model | Port | IP |
|---|---|---|---|
| SW-SMOKE | 2960-24TT | Fa0/1, Fa0/2 | — |
| PC-A | PC-PT | FastEthernet0 → SW Fa0/1 | 192.168.99.10/24 |
| PC-B | PC-PT | FastEthernet0 → SW Fa0/2 | 192.168.99.11/24 |

Cables: `straight` (the correct type host↔switch; the MCP rejects "crossover",
the accepted spelling is `cross`). `pt_fast_forward()` was run after cabling so
STP converged at once instead of the usual ~30 s.

Results — **all passed:**

- `PC-A → 192.168.99.11`: 4 sent, 4 received, **0 % loss**, avg 0 ms.
- `PC-B → 192.168.99.10`: 4 sent, 4 received, **0 % loss**, avg 0 ms.
- No dropped first packet in either direction. Normally the first ping times
  out while ARP resolves; the fast-forward had already settled STP, so the ARP
  exchange completed inside the first timeout.
- `pt_read_mac_table(SW-SMOKE)`: 2 dynamic MACs in VLAN 1 —
  `000A.4139.8AB7` on Fa0/1, `00D0.BCD6.A586` on Fa0/2. These match the EUI-64
  link-local addresses returned when the IPs were set, confirming the switch is
  genuinely learning and forwarding rather than the pings succeeding some other
  way.

Artifacts: `scratch/smoke-test.pkt` (43,525 bytes), `screenshots/smoke-test.png`
(link lights green on all four ends).

### Conclusion

The toolchain works end to end: the MCP can create devices, cable them, address
hosts, run commands inside PT and read switch state back. Ready to start the
real build.

---

## 2026-11-30 — Layer 1: devices and cabling

### What was done

Built the physical topology from docs/05-topology-and-cabling.md: 31 devices
and 36 links, in a fresh Packet Tracer file. **No configuration at all** — no
IOS commands, no hostnames set on the devices themselves, no VLANs, no IP
addresses. Device names are Packet Tracer display names only.

The device and link list was approved before anything was built, as required
by CLAUDE.md rule 5 (paper first).

Built by hand with `pt_add_device` and `pt_add_link`, not `pt_full_build` or
`pt_plan_topology` (rule 2).

### Devices created (31)

| Type | Model | Count | Names |
|---|---|---|---|
| Routers | 2911 | 6 | HQ-R1, HQ-R2, DLA-R1, BAF-R1, ISP-A, ISP-B |
| Core switches | 3560-24PS | 2 | HQ-CORE1, HQ-CORE2 |
| Switches | 2960-24TT | 7 | HQ-ACC1–3, HQ-DMZ-SW, DLA-SW1, DLA-SW2, BAF-SW1 |
| Servers | Server-PT | 4 | SRV-APP, SRV-DB, SRV-NET, SRV-WEB |
| PCs | PC-PT | 12 | HQ-PC01–06, DLA-PC01–04, BAF-PC01–02 |

Two representative PCs per access switch, on Fa0/1 and Fa0/2, per D-10.

### Links created (36)

All 36 links were created on exactly the interfaces in the port map, with the
cable types from the plan: 14 crossover, 22 straight-through. `pt_query_topology`
confirms every one; the list matches the design row for row.

### Result: 25 links up, 11 links down — this is expected

`pt_health_check` reported "22 link(s) down". Those 22 are *port endpoints*,
which is 11 links, and every one of them has a router on at least one end:

| Link | Reason |
|---|---|
| HQ-R1 ↔ ISP-A, HQ-CORE1, HQ-DMZ-SW | router ports |
| HQ-R2 ↔ ISP-B, HQ-CORE2, HQ-DMZ-SW | router ports |
| DLA-R1 ↔ ISP-A, DLA-SW1 | router ports |
| BAF-R1 ↔ ISP-B, BAF-SW1 | router ports |
| ISP-A ↔ ISP-B | router ports |

**This is not a fault.** On a Cisco router every interface is
administratively shut down by default, and stays down until someone types
`no shutdown`. Switch ports are the opposite — they come up enabled. So a
freshly cabled network always looks like this: every switch-to-switch,
switch-to-PC and switch-to-server link is up, and every router link is down
until the interfaces are turned on.

Turning them on is configuration, so it belongs to the layer that addresses
the interfaces, not to this one. **Noted honestly:** a wrong cable type would
*also* show as a down link, so for these 11 links the cabling is verified
against the design on paper (the cable type recorded on each link matches the
plan) but not yet proven by Packet Tracer. They will be proven the moment the
interfaces are enabled. This is recorded as test 1.9 in docs/04-test-plan.md.

The 25 switch-side links are proven up now.

### Verification by spanning tree

`pt_read_stp` turned out to be the most useful check, because the port count
per switch proves which links are really up:

| Switch | Ports in STP | Expected |
|---|---|---|
| HQ-CORE1 | 7 | Fa0/1,2,3 (access) + Fa0/10,11 (servers) + Fa0/23,24 (to CORE2) ✓ |
| HQ-CORE2 | 6 | Fa0/1,2,3 + Fa0/10 (SRV-NET) + Fa0/23,24 ✓ |
| HQ-ACC1/2/3 | 4 each | 2 PCs + 2 uplinks ✓ |
| HQ-DMZ-SW | 1 | SRV-WEB only (both router ports down) ✓ |
| DLA-SW1 | 3 | 2 PCs + link to DLA-SW2 ✓ |
| DLA-SW2 | 3 | 2 PCs + link to DLA-SW1 ✓ |
| BAF-SW1 | 2 | 2 PCs only (router port down) ✓ |

Every count matches the design exactly.

STP reported "Not converged: VLAN 1: 4 different root IDs". **Also expected,
and also not a fault.** With all router links down the switches form four
separate layer-2 islands, and each island elects its own root:

1. HQ main island (CORE1, CORE2, ACC1, ACC2, ACC3) — one root, agreed by all five
2. HQ-DMZ-SW on its own
3. Douala (DLA-SW1 + DLA-SW2) — one root
4. BAF-SW1 on its own

Separate islands are *supposed* to have separate roots. They will merge into
one STP domain only once the routers are up and routing, and in fact they will
stay separate at layer 2 even then, because a router breaks a broadcast
domain. The four islands are the correct picture.

### Two findings worth keeping

**HQ-ACC3 was elected root, not HQ-CORE1.** No priorities are configured yet,
so the election falls back to the lowest bridge MAC address, and HQ-ACC3
happens to have it (0002.4A06.4639). This is the wrong switch to be root — an
access switch should never be the root — and it confirms why
docs/05-topology-and-cabling.md section 6 says the root has to be set
explicitly in the HSRP/STP/EtherChannel layer. Left as it is for now, on
purpose, so the "before" state is recorded.

**The core-to-access uplinks really are running at 100 Mbps.** HQ-ACC1 reports
a root path cost of 38 to reach HQ-ACC3, which is 19 + 19 — and a cost of 19
is the standard STP cost for a 100 Mbps link (a 1 Gbps link would be 4). This
confirms the note made during planning: a FastEthernet port on the core meeting
a Gigabit port on the access switch negotiates down to 100 Mbps. It is forced
by the hardware (the 3560-24PS has only two Gigabit ports and one is taken by
the router), not a mistake, but it is worth a sentence in the report.

Also visible in the screenshot: spanning tree is currently blocking one of the
two cables between HQ-CORE1 and HQ-CORE2. That is correct for right now,
because EtherChannel has not been configured yet, so STP sees two parallel
links and must block one to avoid a loop. Bundling them into an EtherChannel
in a later layer is exactly what stops that waste.

### Problem: Packet Tracer invents extra devices

`pt_query_topology` reports **34** devices, not 31. The extra three are called
`Power Distribution Device1`, `2` and `3`, and Packet Tracer created them on
its own as devices were added — one appeared during the smoke test too.

They are artifacts of PT's Physical workspace (rack power), they have no links,
and they do not appear on the logical canvas at all, as the screenshot shows.
They were left in place rather than deleted: they are not part of the design,
but they are PT's own objects and deleting things in the simulator that we do
not fully understand is more risk than the tidiness is worth. Recorded here so
the device count discrepancy is not a mystery later.

### Artifacts

- `pkt/phase-01-devices-cabling.pkt` (137,441 bytes)
- `screenshots/phase-01-devices-cabling.png` (1796×731)

The screenshot shows green triangles on all 25 switch-side links, red on the
11 router links, and amber on the STP-blocked ports.

### Next layer

VLANs and trunks, which needs docs/01-addressing-plan.md and
docs/06-interface-addressing.md complete and approved first (rule 5).
docs/06 is still an empty template.

---

## 2026-11-30 (later) — Two documents drifted apart; the cross-check caught it

### What happened

docs/06-interface-addressing.md was written from the tutor-verified step 5
numbers. Before committing it, every address in it was cross-checked against
docs/01-addressing-plan.md. Five disagreements came out:

| # | docs/01 (stale draft) | docs/06 (verified) |
|---|---|---|
| 1 | DMZ = 172.16.0.160/29 | DMZ addresses .177–.180, i.e. 172.16.0.176/29 |
| 2 | no VPN pool recorded | VPN pool .161–.174 = 172.16.0.160/28 |
| 3 | Douala management /28 | /29 |
| 4 | Bafoussam management /28 | /29 |
| 5 | — | HQ-DMZ-SW had no management address, with no explanation |

docs/01 was the stale one: it still held the early draft from before the VPN
pool existed. Items 1 and 2 turned out to be two halves of the same change —
adding a /28 for the VPN pool and allocating largest-first pushed the DMZ /29
from .160 up to .176.

### What was done

docs/01 was rewritten with approval: the corrected HQ layout, the step 2
host-count table (devices, gateways, reserve, maximum if every port is used,
prefix chosen, spare), the full step 3 allocation with per-site subnet tables,
the infrastructure and public ISP breakdown, and the summary routes. The VLAN
ID table is filled in, and per-interface addresses now live only in docs/06 so
there is one place for them instead of two.

HQ-DMZ-SW having no management IP was confirmed as deliberate and written up
as D-13 in docs/02-design-decisions.md: the DMZ is the most exposed zone, so
there is no management path into it, and the switch is managed over the console
from the HQ server room.

### Why this is worth recording

**Nothing had been built yet.** The cabling layer does not use IP addresses, so
the error sat in the documents without doing any harm, and it was caught by
comparing two files rather than by debugging a broken network.

Items 3 and 4 are the ones that would have hurt. A /28-versus-/29 mismatch is
nasty precisely because every address involved is valid under both masks —
.65, .66 and .67 are inside 172.16.1.64/28 *and* inside 172.16.1.64/29. If the
router subinterface had been configured /29 and the switch SVIs /28, every ping
between the three management addresses would have succeeded and the fault would
only have surfaced later, at the edges of the subnet, where the two devices
disagree about the broadcast address (.71 versus .79) and about which addresses
are local. That is the kind of bug that costs an afternoon.

**The lesson for the rest of the project:** the same numbers written in two
places will drift. Either keep them in one place, or compare the places
mechanically before building. From here on, per-interface addresses live only
in docs/06, and docs/01 holds the subnets — one fact in one file.

### CLAUDE.md

Added to rule 3: when I say numbers were verified with my tutor, that is
approval to write them into the docs.

---

## 2026-11-30 (later still) — Layer 2: VLANs and trunks

### What was done

VLANs created, access ports assigned and trunks configured on all nine
switches. **200 IOS commands, none rejected.** The commands were shown and
approved before anything was typed (rule 1).

Deliberately **not** done in this layer: SVI addresses, `ip default-gateway`,
router subinterfaces, `no switchport` on the core uplinks, HSRP, EtherChannel,
STP priorities, portfast, port security, shutting unused ports.

### Method

Applied with `pt_cli`, sending the exact command lines that were approved,
rather than `pt_apply_vlan`. The reason: `pt_apply_vlan` builds its own CLI and
has no field for interface descriptions, so what ran would not have been what
was shown. `pt_cli` reports a status per command, which gives the same
rejected-line detection.

**HQ-CORE1 was done first as a canary** and verified with `pt_read_vlans`
before the other eight were touched. If the command set had been wrong, it
would have been wrong on one switch instead of nine.

### What was configured

| Switch | VLANs | Trunks | Access ports |
|---|---|---|---|
| HQ-CORE1 | 10, 20, 99, 999 | Fa0/1-3 (10,99,999), Fa0/23-24 (10,20,99,999) | Fa0/10-11 → VLAN 20 |
| HQ-CORE2 | 10, 20, 99, 999 | Fa0/1-3 (10,99,999), Fa0/23-24 (10,20,99,999) | Fa0/10 → VLAN 20 |
| HQ-ACC1/2/3 | 10, 99, 999 | Gi0/1-2 (10,99,999) | Fa0/1-20 → VLAN 10 |
| HQ-DMZ-SW | 30 | none | Fa0/1, Fa0/2, Fa0/10 → VLAN 30 |
| DLA-SW1 | 10, 99, 999 | Gi0/1, Gi0/2 (10,99,999) | Fa0/1-15 → VLAN 10 |
| DLA-SW2 | 10, 99, 999 | Gi0/1 (10,99,999) | Fa0/1-15 → VLAN 10 |
| BAF-SW1 | 10, 99, 999 | Gi0/1 (10,99,999) | Fa0/1-20 → VLAN 10 |

Every trunk has native VLAN 999, which is the VLAN with no ports in it
anywhere (D-11).

### Verification

`pt_read_vlans` on all nine switches: every VLAN present with the right name,
every access port in the right VLAN, every trunk showing native VLAN 999, and
`ports_in_missing_vlan` empty everywhere (no port stranded in a VLAN that does
not exist).

`pt_read_stp` was the stronger check. Before this layer there was one spanning
tree per switch; now there is **one instance per VLAN**, which only happens if
the VLANs really exist and really are being carried on the trunks. Two results
are worth keeping:

- **VLAN 20 has exactly one root in the whole network (HQ-CORE1), and only the
  two core switches have a VLAN 20 instance at all.** HQ-CORE2 reaches it with
  root port Fa0/23, i.e. across the core-to-core trunk. That is the proof that
  the `switchport trunk allowed vlan` pruning works: VLAN 20 crosses between
  the cores, where the servers need it, and does not go down to the access
  switches, where it has no business being.
- **VLAN 30 exists only on HQ-DMZ-SW**, which is its own root with one port
  (SRV-WEB). The DMZ is isolated exactly as designed.

### Something worth understanding: the STP priorities

The priorities read 32769 for VLAN 1, 32778 for VLAN 10, 32788 for VLAN 20,
32798 for VLAN 30, 32867 for VLAN 99 and 33767 for VLAN 999. That is not
random: the default priority is 32768 and PVST+ adds the VLAN ID to it
(32768 + 999 = 33767). This is the *extended system ID*, and it is how one
switch runs a separate spanning tree per VLAN while still having a unique
bridge ID in each one.

### Still outstanding from Layer 1, unchanged

- **HQ-ACC3 is still the STP root** for VLANs 1, 10, 99 and 999 at HQ, because
  no priorities are configured and it has the lowest MAC. An access switch
  should not be the root. To be fixed in the HSRP/STP/EtherChannel layer.
- STP still reports multiple roots for VLANs 1, 10, 99 and 999, because the
  router links are down and HQ, Douala and Bafoussam are still separate
  layer-2 islands. Expected.
- One of the two CORE1-CORE2 cables is still blocked, because EtherChannel is
  not configured yet.

### Problems hit

- **`terminal length 0` is not supported in Packet Tracer.** Harmless — PT does
  not page `show` output anyway — but the command is rejected.
- **The CLI session drops back to user mode (`Switch>`) between `pt_cli`
  calls.** A `show running-config` sent on its own fails with "% Invalid input
  detected". Every `pt_cli` call has to start with `enable`.

### Two things left open

**`vtp mode transparent` was offered and not answered, so it was not applied.**
All nine switches are still VTP servers on the default (null) domain. Worth
deciding before more switches are added: the classic failure is a switch
joining with a higher VTP revision number and overwriting the VLAN database
everywhere.

**Nothing has been written to startup-config.** The configuration exists only
in running-config, so a device reload inside Packet Tracer would lose it. The
`.pkt` snapshot preserves everything, so no work is actually at risk, but
`copy running-config startup-config` has not been run because it was not in
the approved command set.

**Also noted:** the IOS hostname on every switch is still the default
`Switch` — only the Packet Tracer display name is set. This shows up in the
config backups. Setting hostnames belongs with hardening, and is a
prerequisite for SSH because the RSA key name is derived from the hostname and
domain name.

### Artifacts

- `pkt/phase-02-vlans-trunks.pkt` (142,262 bytes)
- `screenshots/phase-02-vlans-trunks.png`
- `configs/backup/*.cfg` — nine files, one per switch

---

## 2026-11-30 (end of day) — Layer 2 housekeeping: VTP, hostnames, saved configs

Three decisions from the end of Layer 2, applied to **15 devices** (9 switches
and, for the first time, the 6 routers).

### What was applied

Per switch:

```
hostname <NAME>
no ip domain-lookup
vtp mode transparent
```

Per router — the same minus VTP, which is a switching concept:

```
hostname <NAME>
no ip domain-lookup
```

Then `copy running-config startup-config` on all 15.

### running-config vs startup-config

These are two separate files and nothing moves between them on its own.

- **running-config lives in RAM.** It is what the device is doing *right now*.
  Every command takes effect the instant you press Enter — and every bit of it
  is gone if the device loses power or reloads.
- **startup-config lives in NVRAM.** It is what the device reads when it boots.
  It only changes when you explicitly copy the running-config over it.

So everything configured in Layer 2 existed only in RAM until now. A reload
would have thrown away all 200 commands. `copy running-config startup-config`
(or its short form `write memory`) is what makes the configuration survive.

Worth knowing the failure mode this creates in real life: a change that works
but is never saved will quietly disappear the next time the device reboots,
possibly months later, and the person debugging it will be looking at a device
whose behaviour does not match the change log.

### Why VTP transparent

Recorded as D-14 in docs/02-design-decisions.md. Short version: VTP decides
whose VLAN database wins by configuration revision number, so plugging in a
spare switch with a higher revision number can wipe the VLAN database across
the whole site. With nine switches and five VLANs, the typing VTP would save
is about fifteen lines, once. Not worth the failure mode.

The useful side effect showed up immediately: in server mode VLANs live only
in `vlan.dat` and never appear in `show running-config`, so the Layer 2 backup
files silently omitted every VLAN. In transparent mode the VLAN definitions
are part of the running configuration, so the backups taken today actually
contain them.

### Hostnames — this should have been Layer 1

Being honest about this: setting the IOS hostname belonged in Layer 1, with
the devices. Up to now only the **Packet Tracer display name** was set, which
is a label on the canvas and completely invisible from inside the device.
Every switch's prompt said `Switch#` and every router's said `Router#`, and
the Layer 2 config backups were nine files that all claimed to be from a
device called "Switch".

That was a real defect in those backups — if they had ever been needed, there
would have been no way to tell which file belonged to which device except by
reading the interface descriptions. It has been fixed and the backups
regenerated, but the lesson is that "the name on the diagram" and "the name in
the configuration" are two different things and both have to be set.

The hostname also matters later: `crypto key generate rsa` builds the key name
from hostname plus domain name and refuses to run while the hostname is still
the default, so SSH would have failed at the hardening layer.

### Why `no ip domain-lookup`

When you mistype a command in exec mode, IOS assumes the unrecognised word is
a hostname you want to telnet to, and tries to resolve it by DNS. With no DNS
server reachable it sits there for 30–60 seconds, ignoring the keyboard, and
the only escape is Ctrl+Shift+6. Disabling DNS lookup makes the typo fail
instantly instead.

### Problem: two saves silently did not happen

`copy running-config startup-config` printed `Building configuration... [OK]`
on 13 devices. On **DLA-R1 and ISP-B** the console reset mid-command instead
(`con0 is now available / Press RETURN`), and the session dropped back to user
mode.

Checking with `pt_backup_config` showed both were reported as:

> 'DLA-R1' has no saved startup-config. Run `write memory` on the device
> before backing it up.

So the copy never completed on those two, and the only visible symptom was a
console reset that is easy to read as cosmetic. Both were re-saved with
`write memory` (which has no filename prompt to answer) and then re-verified:
85 lines each.

**The lesson:** a command that returns without an error is not proof that it
did anything. All 15 devices were then individually verified with
`pt_backup_config` rather than trusting the `[OK]`. Worth doing every time
configs are saved.

### Verification

| Check | Result |
|---|---|
| `show running-config \| include hostname` | all 15 correct, matching the PT display names |
| `no ip domain-lookup` present | all 15 |
| `vtp mode transparent` present | all 9 switches |
| `show vtp status` | Operating Mode **Transparent**, Configuration Revision **0** (a transparent switch keeps no revision number) |
| startup-config exists | all 15, verified individually: 169–172 lines on the cores, 101–170 on the other switches, 85 on each router |
| VLANs present in saved config | yes — confirmed in every switch's startup-config |

### Two more Packet Tracer quirks found

- **`show vtp status | include ...` and `show startup-config | include ...`
  are rejected.** PT supports the pipe on `show running-config` but not on
  those two. Use them unfiltered.
- **PT's startup-config export mangles the allowed-VLAN list.** It renders
  `switchport trunk allowed vlan 10,99,999` as three separate lines, `10`,
  `99` and `999`. The device itself is configured correctly —
  `show running-config` shows the proper comma form — but a startup-config
  dump cannot be pasted back as-is. The backup files in `configs/backup/` are
  written with the correct comma form and carry a note about this.

### CLAUDE.md

Rule 11 added, recording the standing approvals: saving running-config to
startup-config after a verified layer, and read-only verification commands,
no longer need a fresh "go". New configuration still does.

### Artifacts

- `configs/backup/*.cfg` — now **15** files, with real hostnames, VTP mode and
  the VLAN definitions included
- `pkt/phase-02-vlans-trunks.pkt` re-saved (147,174 bytes)

---

## 2026-11-30 — Layer 3: inter-VLAN routing

### What was done

Inter-VLAN routing at all three sites. **136 IOS commands across 10 devices,
none rejected.** Shown and approved before anything was typed (rule 1).
HQ-CORE1 was done first as a canary and verified before the other nine.

HQ-DMZ-SW was deliberately skipped — it has no IP address by design (D-13).

| Devices | What |
|---|---|
| HQ-CORE1, HQ-CORE2 | `ip routing`, SVIs for VLAN 10/20/99, `ip helper-address` on Vlan10 |
| DLA-R1, BAF-R1 | `no shutdown` on G0/1, subinterfaces .10, .99 and .999 |
| HQ-ACC1–3, DLA-SW1, DLA-SW2, BAF-SW1 | VLAN 99 management SVI + `ip default-gateway` |

### The one command that decides whether this layer works

```
ip routing
```

A 3560 ships as a **layer-2 switch**. Without `ip routing` you can create
SVIs, give them addresses, watch them come up, and the switch still will not
forward a single packet between them. Everything looks configured and nothing
works. It is the classic multilayer-switch trap and it is a single line.

The proof it took effect: `pt_read_routes` on HQ-CORE1 immediately showed
three **connected** routes (172.16.0.0/25 via Vlan10, 172.16.0.128/28 via
Vlan20, 172.16.0.144/28 via Vlan99). A pure layer-2 switch has no routing
table at all.

### Router-on-a-stick: three things that matter

**`no shutdown` on the physical interface.** Subinterfaces inherit the parent
interface's state, so configuring G0/1.10 perfectly and leaving G0/1 shut
leaves everything down. This also brought up the first 2 of the 11 router
links that had been administratively down since Layer 1.

**`encapsulation dot1Q` must come before `ip address`.** IOS rejects an
address on a subinterface that has no encapsulation yet.

**The .999 subinterface carries no IP on purpose.** It exists only to claim
the native VLAN with `encapsulation dot1Q 999 native`, so the router expects
those frames untagged and agrees with the switch. Leave it out and you get a
native VLAN mismatch.

### ⚠ A temporary deviation from docs/06 that MUST be corrected

docs/06 says the HQ access switches use **172.16.0.145** — the HSRP virtual IP
— as their default gateway. That address **does not exist yet**, because HSRP
is the next layer. So HQ-ACC1, HQ-ACC2 and HQ-ACC3 were given:

```
ip default-gateway 172.16.0.146      ← HQ-CORE1's real Vlan99 SVI
```

**This must change to 172.16.0.145 when HSRP is configured.** If it is
forgotten, all three access switches keep pointing at one specific core and
lose management reachability the moment that core fails — precisely the
failure HSRP exists to prevent, and it would not show up in any test until
somebody simulated a core failure. It is recorded as an open item in
docs/04-test-plan.md and flagged in the three config backup files.

The same applies to the HQ test PC, which used 172.16.0.2 rather than
172.16.0.1 as its gateway. The branch gateways (.65 and .161) are router
subinterfaces with no HSRP, so those are final.

### Test PCs — temporary, and reverted

One PC per site was given a static address **from the reserved block of its
subnet**, not from the DHCP range, so nothing can collide when DHCP arrives:

| PC | Address | Gateway |
|---|---|---|
| HQ-PC01 | 172.16.0.4/25 | 172.16.0.2 (temporary) |
| DLA-PC01 | 172.16.1.4/26 | 172.16.1.1 |
| BAF-PC01 | 172.16.1.132/27 | 172.16.1.129 |

**All three were reverted to DHCP after testing.** They now show
`0.0.0.0` with no lease, which is correct — SRV-NET has no address and no DHCP
service yet. The relay is configured and pointing at an address that does not
answer.

### Results — everything passed

| Test | Result |
|---|---|
| HQ-PC01 → 172.16.0.2 (its gateway) | 4/4 |
| HQ-PC01 → 172.16.0.130 (VLAN 20 SVI, CORE1) | 4/4 — **inter-VLAN routing works** |
| HQ-PC01 → 172.16.0.131 (VLAN 20 SVI, CORE2) | 2/4 then **4/4** on retry — ARP, see below |
| HQ-CORE1 → .3 / .131 / .147 (all CORE2 SVIs) | 4/5, 5/5, 4/5 |
| HQ-CORE1 → 172.16.0.148 (HQ-ACC1 management) | 3/5 |
| DLA-PC01 → 172.16.1.1 then .65 | 4/4, 4/4 |
| DLA-PC01 → 172.16.1.67 (DLA-SW2 management) | 2/4, **TTL 254** |
| BAF-PC01 → 172.16.1.129 then .161 | 4/4, 4/4 |
| BAF-PC01 → 172.16.1.162 (BAF-SW1 management) | 2/4, **TTL 254** |

### Why several pings started with timeouts — and why it is not a fault

Every partial result above follows the same shape: the first one or two
packets fail, then everything succeeds. On the IOS pings it shows as
`.!!!!` — one dot, then four exclamation marks.

That is **ARP**, not a problem. Before a device can send to an address on a
connected subnet it needs the MAC address, so it broadcasts an ARP request and
waits. The ping timeout is shorter than the time that takes on a first
attempt, so packet one is lost while the ARP resolves. Once the MAC is in the
ARP cache, every subsequent packet goes straight out. Re-running
`HQ-PC01 → 172.16.0.131` gave a clean 4/4, which confirms it.

The lesson for the test plan: **a first ping that starts with a dot or two and
then succeeds is a cache miss, not a failure.** A real failure is `.....` —
all dots, every time, no matter how often you repeat it.

**TTL is the other thing worth reading.** The replies from DLA-SW2 and BAF-SW1
came back with **TTL 254**, one less than the 255 from a directly connected
device. That single decrement is proof the packet was *routed* — it crossed
the branch router on its way from VLAN 10 to VLAN 99 — rather than simply
switched. Inter-VLAN routing on a stick, demonstrated by one number.

### Routing tables

| Device | Routes |
|---|---|
| HQ-CORE1 / HQ-CORE2 | 3 connected: /25 Vlan10, /28 Vlan20, /28 Vlan99 |
| DLA-R1 | 172.16.1.0/26 and 172.16.1.64/29, both connected, plus their /32 local routes |
| BAF-R1 | 172.16.1.128/27 and 172.16.1.160/29, same |

The **L** (local) /32 entries on the routers are the router's own interface
addresses. IOS 15 adds them automatically so the router can recognise traffic
addressed to itself without consulting the connected route. The 3560s run IOS
12.2 and do not show them.

### Saved and verified

`write memory` on all 10 devices, then **each one individually checked** with
`pt_backup_config` rather than trusting the `[OK]` — the standing practice
since two saves silently failed earlier today. All 10 confirmed in NVRAM:
HQ-CORE1 190 lines, HQ-CORE2 187, HQ-ACC1–3 176 each, DLA-SW1 161, DLA-SW2
155, BAF-SW1 170, DLA-R1 and BAF-R1 100 each. No failures this time.

### What is still deliberately broken

- **No HQ↔branch traffic.** No WAN addressing, no tunnels, no routing
  protocol. The three sites are still separate islands, by design.
- **DHCP gives no lease.** SRV-NET has no address and no services yet.
- **Servers have no addresses.** They come in the services layer.
- **The HQ-R1/R2 ↔ core routed links are not configured** (172.16.2.0/30 and
  .4/30). They carry traffic out of HQ, so they belong to the WAN layer. None
  of this layer's tests needed them.
- HQ-ACC3 is still STP root; one CORE1↔CORE2 cable is still blocked.

### Artifacts

- `pkt/phase-03-intervlan-routing.pkt` (149,838 bytes)
- `screenshots/phase-03-intervlan-routing.png`
- `configs/backup/*.cfg` — the 10 changed devices updated


---

## 2026-11-30 — Layer 4 attempt 1: HSRP / STP / EtherChannel, and a PT crash

### Honest summary

The layer was configured and almost entirely verified working. Then Packet
Tracer crashed during a troubleshooting step, **before a `.pkt` snapshot had
been taken**, and all of it was lost. The newest file on disk is
`pkt/phase-03-intervlan-routing.pkt`. The layer has to be redone.

**This was my process failure, not bad luck.** CLAUDE.md rule 6 says to
snapshot after a layer, and I was holding off because the layer was not
finished — the EtherChannel was still broken and I did not want to record a
half-working state as complete. That reasoning was right for the *git commit*
and wrong for the *snapshot*. A `.pkt` file is a safety net, not an assertion
that the work is done. It is now in the traps list.

### What had been applied and verified before the crash

All nine switches, 100+ commands, none rejected:

| Item | Result |
|---|---|
| Rapid PVST+ on all nine | ✅ confirmed (`protocol rstp`) |
| HQ-CORE1 STP root, VLANs 1/10/20/99/999 | ✅ priority 4097/4106/4116/4195/5095; HQ-ACC3 dethroned |
| HSRP groups 10/20/99 | ✅ CORE1 Active, CORE2 Standby, VIPs .1/.129/.145, preempt on both |
| PortFast + BPDU guard | ✅ all access ports on seven switches |
| DLA-SW1 made Douala root | ✅ priority 4097/4106/4195/5095 |
| **Open item 3.13 closed** | ✅ HQ-ACC1/2/3 `ip default-gateway 172.16.0.145` |
| EtherChannel | ❌ see D-25 |

### Preempt on both cores — why the correction mattered

The original plan put `preempt` only on HQ-CORE1, reasoning that preempt on
the standby would just cause argument. That was wrong, and it was corrected
before anything was applied.

Preempt only lets a router take over when its priority is **higher** than the
current active's. HQ-CORE2 at 100 will therefore never preempt HQ-CORE1 at
110 under normal conditions — so putting preempt on CORE2 costs nothing. But
once interface tracking is added, a failure on CORE1 drops its priority to 90,
and at that point **CORE2 can only take over if it has preempt configured**.
Without it, tracking would detect the failure, lower the priority, and nothing
would happen. Both cores now have it.

### The EtherChannel investigation

Summarised in D-25 with the evidence. In short: LACP would not bundle even
with byte-identical member configs on both sides; PAgP bundled; but spanning
tree did not run over the bundle, producing a layer-2 loop through HQ-ACC3
that was visible in the MAC tables as both core MACs learned on the wrong
ports. VLAN 20 (whose only path is the bundle) worked perfectly; VLANs 10 and
99 (which also cross the access trunks) failed 0/5 between the cores.

### The split-brain, and why it is worth understanding

While the bundle was down, VLAN 20 split into **two separate segments with two
STP roots and two HSRP actives both answering for 172.16.0.129**.

The cause is a dependency created two layers earlier. In Layer 2 we pruned
VLAN 20 from the core-to-access trunks, because the servers VLAN has no
business going down to the access switches (correct, and still correct). The
consequence is that **the inter-core link is VLAN 20's only path**. VLANs 10
and 99 survived the outage by going the long way round through an access
switch; VLAN 20 had nowhere to go.

So pruning a VLAN tightly is a security and hygiene win that quietly makes
that VLAN wholly dependent on one path. **That is exactly why the inter-core
link is two physical cables, not one** — and why, with EtherChannel
unavailable, keeping both cables as trunks with STP failover is not optional.
It is the thing protecting VLAN 20.

### The crash

To give STP one last chance to build correctly with Po1 already in place, both
cores were saved and reloaded. HQ-CORE1 reloaded cleanly and Po1 came up.
Reloading HQ-CORE2 immediately afterwards killed the Packet Tracer process
outright — no process, no AppImage mount, `~/pt/saves/` empty, no autosave or
recovery file of any kind.

### Plan for attempt 2

Reopen `pkt/phase-03-intervlan-routing.pkt` and re-apply the layer. The redo
is faster and cleaner than the original, because the EtherChannel question is
already answered: go straight to two plain trunks (D-25) and skip the whole
LACP/PAgP investigation. **Snapshot immediately after the configuration is
applied**, before any verification that could disturb anything.

---

## 2026-11-30 — Layer 4 attempt 2: HSRP / STP, complete and verified

Rebuilt from `pkt/phase-03-intervlan-routing.pkt` after the crash. This time
a `.pkt` snapshot was taken **immediately after the configuration was
applied, before any verification** — the lesson from attempt 1.

### What is built

| Item | Result |
|---|---|
| STP mode | **classic PVST+** on all nine switches (not Rapid — see D-04 amendment) |
| STP root | HQ-CORE1 priority 4096 (VLANs 1/10/20/99/999), HQ-CORE2 8192 |
| Douala root | DLA-SW1 priority 4096 |
| HSRP | groups 10/20/99, VIPs .1/.129/.145, CORE1 110 Active, CORE2 100 Standby, **preempt on both** |
| PortFast + BPDU guard | every access port on seven switches |
| Inter-core | **two plain trunks**, STP blocking one — no EtherChannel (D-25) |
| Open item 3.13 | **closed** — HQ-ACC1/2/3 now use 172.16.0.145 |

### The two PT limitations, and how we separated them

Attempt 1 had Rapid PVST+ and an EtherChannel in play at the same time, and I
blamed the EtherChannel for the resulting layer-2 loop. **That was wrong**,
and the correction is worth recording because it is a lesson about
diagnosis: *when two things are new, do not attribute the symptom to one of
them until you have tested them apart.*

Testing them apart gave two independent findings:

1. **Rapid PVST+ does not converge correctly in our PT 9.0.1 build.** Full
   evidence, including the capture that disproves my own overstated claim
   that it "never blocks", is in the D-04 amendment. Classic PVST+ works
   perfectly and consistently.
2. **No EtherChannel will form**, in any of the four
   protocol × STP-mode combinations. Matrix and log output in D-25.

### H4c — inter-core redundancy, measured

Shut HQ-CORE2's Fa0/23 (the forwarding inter-core link) with a VLAN 20 ping
running:

```
Fa0/24  Root LIS      <- took the Root role instantly, but listening
...ping 172.16.0.131 -> 0/5...
Fa0/24  Root FWD      <- after the forward-delay walk
...ping 172.16.0.131 -> 5/5...
```

**Outage observed, then recovery**, consistent with a listening → learning →
forwarding transition. This proves plain trunks keep the redundancy and lose
only the bandwidth aggregation.

**What this does NOT prove: how long the outage lasted.** The two pings were
discrete five-packet runs separated by simulated-time fast-forwards, so they
establish that connectivity dropped and came back, and nothing about
duration. An earlier version of this entry claimed "5 pings lost, consistent
with 30–50 s" — that was an inference the method cannot support, and it has
been removed. Measuring the real outage needs a continuous ping running
across the failure, which needs DHCP so a PC has an address. That is now part
of **F2**.

### H5 — HSRP failover and preemption

Shut HQ-CORE1's access and inter-core links. HQ-CORE2 became Active on all
three groups and STP root; **HQ-ACC1's Gi0/2 moved from `Altn BLK` to
`Root FWD`**, which is the access layer switching to the surviving core. On
restore, preempt returned HQ-CORE1 to Active on all three groups and to root.

Worth understanding for the report: **HSRP and STP converge on different
clocks.** HSRP notices a dead peer on its own hold timer, but an HQ user's
traffic cannot reach HQ-CORE2 until their access switch has walked its
blocked uplink through listening and learning. Those are independent, and the
slower one is what a user actually experiences — so quoting the HSRP timer
alone as "the failover time" would understate it.

**We have not measured either number**, and an earlier version of this entry
asserted a ratio between them that the testing did not support. F2 is the
test that will measure the real figure, with a continuous ping across the
failure once DHCP is working.

### Still outstanding

- **Open item 4.1**: HSRP interface tracking, for the WAN layer. Without it a
  core that loses its uplink stays Active — costing an extra hop via the
  other core rather than black-holing, **provided OSPF has an adjacency
  between the cores over a shared VLAN**, so not every core SVI can be
  `passive-interface`. Both cores already have `preempt`, which tracking
  needs in order to act.
- **H4d**: rerun H4c as SRV-APP → SRV-NET once the servers have addresses.
- VLAN 998 will need the same core STP priorities when the security layer
  creates it (noted in docs/08).

### Another PT display quirk

`spanning-tree vlan 1,10,20,99,999 priority 4096` is stored and shown in the
startup-config split across five lines, the same way the allowed-VLAN list
is. The device is configured correctly; the export cannot be pasted back.
Same root cause as the trunk quirk already in the traps list.

---

## 2026-11-30 — Layers 5 and 6: ISP, WAN addressing and OSPF

Done together, because OSPF needs the WAN addressing underneath it.
**10 devices**, HQ-CORE1 first as a canary, `.pkt` snapshot taken immediately
after configuration and before verification.

### Headline result

`pt_health_check`: **`healthy: true`, `down_links: []`**. Every one of the 36
links is up, including all **11 router links** that had been administratively
down since Layer 1.

### HSRP tracking: PT only accepts the bare form, and that changed a priority

The plan was `standby <grp> track GigabitEthernet0/1 decrement 20`. Testing
on the canary:

| Syntax | Result |
|---|---|
| `standby 10 track Gi0/1 decrement 20` | rejected, caret on `decrement` |
| `standby 10 track Gi0/1 20` | rejected, caret on `20` |
| `standby 10 track Gi0/1` | **accepted** |

So PT supports only the bare form, which uses the **default decrement of 10**.

That matters. With HQ-CORE1 at 110 and HQ-CORE2 at 100, a tracked failure
would take CORE1 to exactly **100 — a tie**. IOS breaks an HSRP priority tie
by the higher IP address, and HQ-CORE2 happens to hold the higher address in
all three groups (.3, .131, .147), so it *would* take over — but only by
winning a tiebreak that nobody designed and that nothing in the
configuration expresses. A design should not depend on which switch got the
larger address.

**HQ-CORE1 was therefore set to priority 105**, keeping HQ-CORE2 at 100.
105 − 10 = 95, which is unambiguously below 100, so the outcome is decided by
the design rather than by an accident of addressing.

**Tracking proved itself during the build, by accident.** After configuring
HQ-CORE1 but before configuring HQ-R1, `show standby brief` showed:

```
Vl10   10   95  P Active   local   172.16.0.3   172.16.0.1
```

Priority **95**, not 105 — because HQ-R1's Gi0/1 was still shut from Layer 1,
so the tracked interface was down and the decrement had already applied. Once
HQ-R1 was configured and the link came up, it returned to **105**. That is
the decrement value confirmed empirically, not from documentation.

### What the verification showed

| Check | Result |
|---|---|
| All 11 router links up | ✅ `down_links: []` |
| Public reachability across both ISPs | ✅ BAF-R1 → 203.0.113.2 and → 203.0.113.10 |
| CORE1 ↔ CORE2 OSPF | ✅ **FULL over Vlan99** — D-26 working as designed |
| Core ↔ edge OSPF | ✅ CORE1↔R1 and CORE2↔R2 FULL over Gi0/1 |
| Default route on the cores | ✅ two `O*E2 0.0.0.0/0`, via HQ-R1 and via HQ-CORE2 |
| Route to the DMZ | ✅ `O 172.16.0.176 [110/2] via 172.16.2.1` |
| DMZ HSRP group 30 | ✅ HQ-R1 Active (105), HQ-R2 Standby, VIP .177 |
| Core HSRP | ✅ CORE1 Active at 105 on all three groups |

The cores having **two** default routes is worth noticing: one directly from
HQ-R1 and one from HQ-CORE2 which learned it from HQ-R2. That is the
redundancy actually visible in a routing table.

### R1 and R2 recorded as partially met

Both are written in docs/04 as tests of adjacencies and routes **over the
tunnels**, which do not exist yet. The HQ half is fully met; the branch half
cannot be until the VPN layer. Marked ⚠️ rather than passed, because marking
them green would be claiming something untested.

Branch routers correctly show **no OSPF neighbours**. They have their LANs
and loopbacks in OSPF and nobody to tell.

### Three notes carried forward

**For the NAT layer:** ISP-B will need `ip route 198.51.100.0 255.255.255.0
203.0.113.17` once INTERNET-PC exists behind ISP-A, or replies to the test
host will have no way back. Written into `configs/backup/ISP-B.cfg` as a TODO
comment so it is visible where the work happens.

**For the VPN layer:** the branch routers' static default routes (`ip route
0.0.0.0 0.0.0.0 <ISP>`, administrative distance 1) must **not** be removed
once OSPF starts advertising a default over the tunnels. The tunnel's own
destination is reached *via* the default route; if the default were learned
through the tunnel, the tunnel would depend on itself — recursive routing,
and the tunnel flaps up and down forever. AD 1 keeps the static default
preferred over anything OSPF offers. Noted in both branch config backups.

**On summarisation:** single-area OSPF has no area boundary, so the per-site
summary routes from docs/01 are not in use. Written up as D-28 — the point
being that the *addressing* had to support summarisation now, because that
cannot be retrofitted, while actually using it is a change available at any
time.

### A design problem found while writing the NAT notes

Writing up the DMZ HSRP pair surfaced something that would have failed
confusingly in testing: **only 203.0.113.2 can serve the website at any one
time.** SRV-WEB has one default gateway (the DMZ VIP), so its replies always
leave via whichever router is HSRP active, translated to *that* router's
public address. A visitor using .6 while HQ-R1 is active gets a reply from
.2 and drops it.

Written up as D-27, and N1's expected result changed **before** testing:
.2 loads, .6 does not while HQ-R1 is active, and reaching the site on .6 is
tested by failing HQ-R1 over first.

### Still to do

- **H6**: dedicated shut/no-shut of HQ-CORE1 Gi0/1 to demonstrate tracking
  deliberately rather than incidentally.
- **H7**: DMZ group 30 failover (shut HQ-R1 G0/0).
- Both are recorded ⚠️ in docs/04 with what has already been observed.


---

## 2026-11-30 — H6 and H7: tracking failovers, deliberately this time

Both run with expected results already written down, and both behaved exactly
as written.

### H6 — core tracking

```
shut HQ-CORE1 Gi0/1
  HQ-CORE1   Vl10/20/99   Pri 95   Standby
  HQ-CORE2   Vl10/20/99   Pri 100  Active
no shutdown HQ-CORE1 Gi0/1
  HQ-CORE1   Vl10/20/99   Pri 105  Active   (preempt)
```

This is the chain working end to end: tracked interface fails → priority
decrements by PT's default 10 → the decremented value is **unambiguously**
below the standby's → the standby preempts. The 105 chosen earlier is what
makes the last step certain rather than a tiebreak.

### H7 — DMZ group 30

```
shut HQ-R1 G0/0
  HQ-R1   Gig0/2 Grp 30   Pri 95   Standby
  HQ-R2   Gig0/2 Grp 30   Pri 100  Active
no shutdown HQ-R1 G0/0
  HQ-R1   Gig0/2 Grp 30   Pri 105  Active
```

Worth connecting to D-27: when HQ-R2 holds group 30, SRV-WEB's replies leave
through HQ-R2 and are translated to **203.0.113.6**. That is precisely when
`.6` becomes the working website address and `.2` stops being one. H7 is
therefore also the setup step for testing N1's second half.

### Low-priority observation: two default routes installed, not one

`show ip route 0.0.0.0` on HQ-CORE1:

```
Known via "ospf 1", distance 110, metric 1, candidate default path
  Tag 1, type extern 2, forward metric 1
  Routing Descriptor Blocks:
  * 172.16.2.1, from 172.16.2.241, via GigabitEthernet0/1
      Route metric is 1, traffic share count is 1
    172.16.0.147, from 172.16.2.242, via Vlan99
      Route metric is 1, traffic share count is 1
```

**Observed in our PT 9.0.1 build**, not stated as textbook behaviour: PT
installs **both** paths and load-shares across them, reporting
`forward metric 1` for both.

Real IOS would be expected to differ here. For external type-2 routes the
metric is the external cost, identical for both, so the tie is broken on the
**forward cost to each ASBR** — and those are not equal: HQ-R1 is one hop
away over Gi0/1, while HQ-R2 is reached through HQ-CORE2 over Vlan99 and is
further. On real equipment CORE1 would normally install only the HQ-R1 path.

PT appears not to apply that tie-break, reporting the same forward metric for
both. The effect here is benign — both paths genuinely reach the internet, so
load-sharing works — but it is a difference between the simulation and real
behaviour, and it is the kind of thing worth not asserting from a textbook
when the device in front of you says otherwise.


---

## 2026-11-30 — Stage 2: four GRE tunnels, OSPF over them, R1/R2 met

### The licence, resolved

Covered in the traps list: `license boot module c2900 technology-package
securityk9` cannot be applied through the MCP bridge — it needs an
interactive EULA answer that never appears. Typed in the PT GUI CLI with the
EULA accepted, it works. All four routers now show
`security  securityk9  Evaluation  securityk9`, and crypto keywords parse.

### The canary, and the finding that mattered

HQ-R1 ↔ DLA-R1 first. The tunnel came up, the OSPF adjacency reached FULL —
**and neither router had a single OSPF route.**

The LSDB was complete on both sides: router LSAs from all five routers,
network LSAs, the type-5 external defaults. So flooding was fine and SPF
simply had not run. The evidence was in the LSA ages:

```
172.16.2.245  172.16.2.245   106   0x80000005   5 links   <- DLA-R1, regenerated
172.16.2.241  172.16.2.241  1198   0x80000009   3 links   <- HQ-R1, STALE
```

HQ-R1's own router LSA still described the router as it was **before** the
tunnel existed — three links, no tunnel — so the topology graph had no edge
to Douala and SPF could not compute a path. `clear ip ospf process` on HQ-R1
regenerated it (age 7, **5 links**) and HQ immediately learned Douala's
routes. DLA-R1 still had none until it was cleared too.

**Lesson, now in the traps list: a FULL adjacency is not evidence that
routing works.** Check the route table.

### Rollout

The other three tunnels built the same way, clearing OSPF on both ends of
each. **Clearing OSPF on HQ-R1 and HQ-R2 also briefly drops their adjacencies
to the cores** — expected and self-healing, but worth knowing before doing it
on a live network.

| Branch | Adjacencies | → HQ servers | → other branch |
|---|---|---|---|
| Douala | HQ-R1 FULL (Tu1), HQ-R2 FULL (Tu2) | 5/5 | 5/5 |
| Bafoussam | HQ-R1 FULL (Tu1), HQ-R2 FULL (Tu2) | 5/5 | 5/5 |

**R1 and R2 are now fully met**, upgraded from the ⚠️ recorded in Layer 5/6.
Douala and Bafoussam reach each other through HQ, which is hub-and-spoke
(D-02) working as designed.

BAF-R1's table shows the redundancy directly — every HQ prefix has two
equal-cost paths, one per tunnel:

```
O  172.16.0.0  [110/1002] via 172.16.2.17, Tunnel1
               [110/1002] via 172.16.2.21, Tunnel2
```

Inter-branch prefixes cost 2001 against 1002 for HQ, correctly reflecting two
tunnel hops instead of one.

### Correction: the tunnel cost of 1000 is standard IOS, not a PT quirk

I had described the 1000 cost as something PT invents. That was wrong. OSPF
cost is **reference bandwidth ÷ interface bandwidth**, and a tunnel's default
bandwidth is 100 kbit/s:

```
100,000 kbit/s  /  100 kbit/s  =  1000
```

Real IOS does exactly the same. The useful consequence is unchanged: anything
reached over a tunnel is naturally far less preferred than a local path,
which is what we want.

### Keepalive test: rejected

`keepalive 10 3` on a Tunnel interface is rejected by PT. There is therefore
no way to make a tunnel notice a dead far end faster than OSPF does.
**V4's expected result stands**: detection by OSPF dead interval, ~40 s.

(Noted honestly: this test was in the canary plan and I skipped it while
chasing the SPF problem. It was only run when asked for a second time.)

### ⚠ VLAN 999 is looping — observation, with a hypothesis

Prompted by spotting on the canvas that only HQ-ACC1's uplink to HQ-CORE2
showed an amber marker while ACC2's and ACC3's looked green.

**Observed:**

| Port | VLAN 10 | VLAN 99 | VLAN 999 |
|---|---|---|---|
| HQ-ACC1 Gi0/2 | `Altn BLK` | `Altn BLK` | `Altn BLK` |
| HQ-ACC2 Gi0/2 | `Altn BLK` | `Altn BLK` | **`Desg FWD`** |
| HQ-ACC3 Gi0/2 | `Altn BLK` | `Altn BLK` | `Altn BLK` |
| HQ-CORE2 Fa0/24 | `Altn BLK` | `Altn BLK` | **`Desg FWD`** |

For VLAN 999 alone, two ports that should block are forwarding, leaving two
unbroken loops. Every other VLAN converges correctly on every switch.

**Hypothesis, not a proven cause:** VLAN 999 is the native VLAN, so its
frames — including PVST+ BPDUs — cross the trunks **untagged**, and PT may
not reliably associate untagged BPDUs with VLAN 999. A switch that never
hears its neighbour's VLAN 999 BPDU would declare itself designated, which is
exactly what we see. We have not proved this and are not asserting it.

**Why it matters even though VLAN 999 has no hosts:** any untagged frame
arriving on a trunk lands in VLAN 999, and with a loop present the first such
broadcast becomes a storm. It also undermines the reason the VLAN exists.

### VLAN 999: what we tried, and the decision

We tried the standard fix: prune the native VLAN from every trunk with
`switchport trunk allowed vlan remove 999`.

**It fixed VLAN 999 and broke everything else.** With 999 gone from the
allowed lists, HQ-CORE2 Fa0/24 went `Desg FWD` for **VLANs 10 and 20** on the
inter-core trunks — a real loop in the user and server VLANs — and
core-to-core unicast stopped working. We reverted with
`switchport trunk allowed vlan add 999`. The STP state did not come back on
its own; the port had to be bounced by hand in the GUI before the network
recovered.

**Decision (verified with my tutor): accept and document. No further
attempts.**

The residual risk is **theoretical here**. A loop only hurts if something
puts traffic into the looping VLAN. On our trunks the only untagged traffic
is switch control traffic — BPDUs, CDP, DTP — which is addressed to switch
multicast addresses and is **consumed by the receiving switch, not flooded
onward**. No host is in VLAN 999 (D-11) and no access port is in it (D-22),
so nothing can generate an untagged data frame. The loop has nothing to
carry.

In a real network we would prune the native VLAN from the trunks, which is
standard practice and is exactly what we attempted. We are not doing it here
only because this simulator responds by breaking VLANs 10 and 20, and a
broken user VLAN is far worse than a dormant loop in a VLAN carrying nothing.

The untagged-BPDU explanation above **stays a hypothesis**. The pruning
result is weak supporting evidence for it — changing whether VLAN 999 rides
the trunk changed the VLAN 999 STP outcome, which is what the hypothesis
predicts — but the same experiment also showed PT's STP is unstable under
native-VLAN changes generally, so it proves nothing on its own.

Written up as a decision in D-11, with the storm-containment half in D-22.

### ⚠ `passive-interface default` and tunnels: a build-order trap

**Symptom.** After saving the `.pkt`, closing it and reopening it, all four
GRE tunnel adjacencies were down. Nothing in the configuration had changed.

**What was actually going on.** The four routers ran
`passive-interface default`, and we never typed
`no passive-interface Tunnel1`. The tunnels worked anyway, so we assumed
tunnel interfaces were exempt from the default. They are not.

`passive-interface default` applies to interfaces that exist, or are created,
*while it is in effect*. We typed it during the WAN layer, when no tunnel
existed, and created the tunnels interactively afterwards — so they were
never caught by it. But on reopen, PT replays the **startup-config from the
top**, and in that file `router ospf 1` with its `passive-interface default`
is parsed **before** the tunnel interfaces come up. This time they did
inherit passive, and every adjacency stayed down.

So the same configuration behaves differently depending on whether it was
typed or replayed. A live test cannot catch this.

**PT rejects the obvious fix.** `no passive-interface Tunnel1` inside
`router ospf` is not accepted — the Tunnel keyword is refused there. There is
no way to carve the tunnels out of the default.

**The fix we applied (Option A, verified with my tutor).** Drop the default
on HQ-R1, HQ-R2, DLA-R1 and BAF-R1 and list the passive interfaces by hand.
Only interfaces that actually exist on each router were listed:

```
! HQ-R1 and HQ-R2
router ospf 1
 no passive-interface default
 passive-interface GigabitEthernet0/0
 passive-interface GigabitEthernet0/2
 passive-interface Loopback0
 passive-interface Vlan1

! DLA-R1 and BAF-R1 (these have the user subinterfaces)
router ospf 1
 no passive-interface default
 passive-interface GigabitEthernet0/0
 passive-interface GigabitEthernet0/1
 passive-interface GigabitEthernet0/1.10
 passive-interface GigabitEthernet0/1.99
 passive-interface GigabitEthernet0/1.999
 passive-interface GigabitEthernet0/2
 passive-interface Loopback0
 passive-interface Vlan1
```

The three cores and HQ-DMZ-SW keep `passive-interface default`: they have no
tunnels and no interface that could be created after the OSPF block is
parsed.

**Durability test — the point of the exercise.** A live `show` proves
nothing, because the bug only appears on a cold start. So we reloaded DLA-R1
completely:

```
00:00:24: %OSPF-5-ADJCHG: Process 1, Nbr 172.16.2.242 on Tunnel2 from LOADING to FULL, Loading Done
00:00:24: %OSPF-5-ADJCHG: Process 1, Nbr 172.16.2.241 on Tunnel1 from LOADING to FULL, Loading Done
```

Both adjacencies back **24 seconds after boot, with no manual command**. That
is the proof.

**Verification after the reload:**

| Check | Result |
|---|---|
| `show ip protocols`, HQ-R1 | passive: Vlan1, Gi0/0, Gi0/2, Lo0 — **no Tunnel** |
| `show ip protocols`, HQ-R2 | passive: Vlan1, Gi0/0, Gi0/2, Lo0 — **no Tunnel** |
| `show ip protocols`, DLA-R1 | passive list as configured — **no Tunnel** |
| `show ip protocols`, BAF-R1 | passive: Vlan1, Gi0/0, Gi0/1, Gi0/1.10/.99/.999, Gi0/2, Lo0 — **no Tunnel** |
| HQ-R1 neighbours | `.245` Tu1 FULL, `.246` Tu2 FULL, `.243` Gi0/1 FULL |
| HQ-R2 neighbours | `.245` Tu1 FULL, `.246` Tu2 FULL, `.244` Gi0/1 FULL |
| DLA-R1 neighbours | `.241` Tu1 FULL, `.242` Tu2 FULL |
| BAF-R1 neighbours | `.241` Tu1 FULL, `.242` Tu2 FULL |
| **All eight tunnel adjacencies** | **FULL** |
| DLA-R1 → 172.16.2.9 (HQ-R1 Tu1) | **5/5** — this was 3/5 before, now clean |
| DLA-R1 → 172.16.0.130 (HQ server VLAN) | 5/5 |
| DLA-R1 → 172.16.1.129 (Bafoussam users) | 5/5 |
| BAF-R1 → 172.16.2.9 / 172.16.0.130 / 172.16.1.1 | 5/5, 5/5, 5/5 |

**Standing rule from now on:** every new interface must either be added to
the passive list, or be explicitly justified as one OSPF is allowed to speak
on. With the default gone, forgetting an interface now means OSPF leaks onto
it instead of silently refusing to form an adjacency. The failure is louder,
which is why we chose it — but it is no longer automatic.

Written up as the D-26 amendment.

## 2026-11-30 — Layer 7 (VPN): IPsec canary, HQ-R1 <-> DLA-R1

### Rollback, written down before the risky step

```
! on HQ-R1 and on DLA-R1
configure terminal
interface GigabitEthernet0/0
 no crypto map BANK-MAP
end
```

Removing the map from the outside interface restores **plaintext GRE**
immediately. The tunnel interfaces, their addresses and OSPF are untouched
by this, so the adjacency comes straight back; if it has already dropped it
re-forms on the next hello.

Everything else (the ISAKMP policy, the key, the transform set, the ACL and
the crypto map itself) can stay in place — none of it does anything until a
map is attached to an interface. `show crypto map` proves this: the
`Interfaces using crypto map BANK-MAP:` line is **empty** until we apply it.

Behind that, `pkt/phase-07-pre-ipsec.pkt` is the snapshot taken before any
crypto was typed, and we have deliberately **not** saved to startup-config
yet, so a `reload` is also a clean rollback to no crypto at all.

### Blocks 1-4: everything except applying the map

**What went wrong first (worth recording).** The first attempt applied
nothing at all. The console was sitting in **user mode** (`DLA-R1>`) after
the earlier reload, so `configure terminal` was itself rejected, and every
command after it was typed at a `>` prompt where it meant nothing. Two
lines even came back `[ok]` despite having done nothing, which is a reminder
that `[ok]` from the bridge means "no error text", not "the device accepted
this".

**Lesson: always start a config batch with `enable`,** and read the prompt
in the output, not the status.

**Second problem: `exit` logged the console out.** In PT,
`crypto ipsec transform-set ...` is a **one-liner that does not open a
submode** — unlike real IOS, where it drops you into `(cfg-crypto-trans)`.
Our `exit` after it therefore left global config, and the next `exit` left
the session entirely. Count the modes, do not assume.

**What is now configured on both ends:**

| Piece | HQ-R1 | DLA-R1 |
|---|---|---|
| ISAKMP policy 10 | already present | newly added |
| Pre-shared key | `BankVPN2026` to 203.0.113.10 | `BankVPN2026` to 203.0.113.2 |
| Transform set BANK-TS | already present | newly added |
| Crypto ACL | VPN-TO-DLA-R1 | VPN-TO-HQ-R1 |
| Crypto map BANK-MAP 10 | created, **not applied** | created, **not applied** |

**Verified by reading back, not by trusting the `[ok]`:**

```
HQ-R1# show crypto isakmp policy          DLA-R1# show crypto isakmp policy
  AES 256 / Secure Hash Standard /          AES 256 / Secure Hash Standard /
  Pre-Shared Key / DH #5 (1536 bit) /       Pre-Shared Key / DH #5 (1536 bit) /
  lifetime 86400                            lifetime 86400
```

Identical at both ends, which is what phase 1 requires. Note we checked this
with `show crypto isakmp policy` and **not** the running config, for the
reason recorded earlier in this log.

The crypto ACLs are exact mirrors:

```
HQ-R1   permit gre host 203.0.113.2  host 203.0.113.10
DLA-R1  permit gre host 203.0.113.10 host 203.0.113.2
```

Source and destination swapped, nothing else different. This is the single
most common place to get GRE-over-IPsec wrong.

**State before applying the map** — nothing has changed yet, as intended:

| Check | Result |
|---|---|
| `show crypto map`, both routers | `Interfaces using crypto map BANK-MAP:` **empty** |
| DLA-R1 OSPF neighbours | `.241` Tu1 FULL, `.242` Tu2 FULL |
| `show crypto isakmp sa` | **no SA** - correct, nothing is negotiating yet |
| DLA-R1 -> 172.16.0.130 | 5/5, still in clear |

Stopping here as planned, before step 3.

### Step 3-5: applying the maps, and the result

Both maps went on in the same simulation tick:

```
DLA-R1(config-if)#crypto map BANK-MAP
*Jan  3 07:16:26.785: %CRYPTO-6-ISAKMP_ON_OFF: ISAKMP is ON

HQ-R1(config-if)#crypto map BANK-MAP
*Jan  3 07:16:26.785: %CRYPTO-6-ISAKMP_ON_OFF: ISAKMP is ON
```

Identical timestamps, so the asymmetric window we were worried about was
effectively zero and **Tunnel1 never went down**. The OSPF adjacency stayed
FULL throughout and the routes never aged out — they still showed
`00:33:39` afterwards, meaning SPF never re-ran.

**One ping was lost**, and it is the expected one:

```
DLA-R1#ping 172.16.0.130
!.!!!
Success rate is 80 percent (4/5)
```

That single dot is the packet sacrificed while IKE negotiated. IPsec has no
way to protect a packet before the SA exists, so the first packet that
matches the crypto ACL triggers the negotiation and is dropped. HQ-R1
records it as `#send errors 1`. Every ping after that was 5/5. This is
normal IPsec behaviour, not a fault.

**V1 — phase 1:**

```
DLA-R1#show crypto isakmp sa
dst             src             state     conn-id slot status
203.0.113.2     203.0.113.10    QM_IDLE      1014    0 ACTIVE
```

`QM_IDLE` means phase 1 finished and the channel is sitting idle, ready to
negotiate phase 2 SAs. It is the healthy steady state, not a stuck one.

**V2 — phase 2, read twice with two pings in between:**

| | first read | second read |
|---|---|---|
| `#pkts encaps` | 2 | **8** |
| `#pkts decaps` | 1 | **7** |

Both climbing, which is the only thing that proves data is really being
encrypted rather than the SA merely existing.

The line that confirms we protected the right thing:

```
local  ident (addr/mask/prot/port): (203.0.113.10/255.255.255.255/47/0)
remote ident (addr/mask/prot/port): (203.0.113.2/255.255.255.255/47/0)
```

**Protocol 47 is GRE.** We are encrypting the tunnel itself between two
single hosts (/32 masks), not the inner user subnets — exactly what
GRE-over-IPsec is supposed to do, and the reason one ACL line covers every
VLAN at the branch.

**BAF is untouched:** `show crypto ipsec sa` on HQ-R1 returns **one** block,
for 203.0.113.10. Nothing for 203.0.113.14. The canary stayed a canary.

**No OSPF clear was needed.** The SPF quirk from the GRE canary did not
reappear; routes were present via both tunnels the whole time, so we did not
run `clear ip ospf process`.

### V3 — proving it is really encrypted

Written up in full in `screenshots/v3-esp-vs-gre-evidence.md`. The short
version: because only Douala was encrypted, ISP-A and ISP-B gave a
**before/after comparison in the same capture, at the same moment**.

| Link | Source shown | Destination shown | Type |
|---|---|---|---|
| ISP-A (Douala) | DLA-R1 | **203.0.113.2** | **IPsec** |
| ISP-B (Bafoussam) | BAF-R1 | **224.0.0.5** | **OSPF** |

On the encrypted link an eavesdropper reads two public addresses and nothing
else. On the plaintext link they read the inner OSPF multicast address
straight out of the GRE payload.

HQ-R1's own decision log shows the whole onion being built:

```
The device multicasts out an OSPF Hello packet on Tunnel1.
The packet received on Tunnel1 needs to be encapsulated in GRE.
The traffic is interesting traffic and needs to be encrypted ...
ESP encrypts the received packet.
An IPSEC (ESP/AH) message is sending out of GigabitEthernet0/0.
```

and DLA-R1's shows it taken apart again (`ESP finds a matching SPI ... The
GRE header of the packet is removed and sent to port Tunnel1`). **ISP-A's
log contains no OSPF line and no GRE line at all** — it reads the outer
header, decrements the TTL and forwards. That absence is the proof.

**Caveat, recorded honestly.** The readable inner address we can show is the
OSPF multicast `224.0.0.5`, not a `172.16.x.x` unicast, because no PC or
server has an IP address until the DHCP and server layers. The principle is
the same, but the demo will be stronger re-done later — added as **V3b**.

### ⚠ PT limitation: no PDU Details screenshot on Linux

`pt_ui_mode("ui")` answers:

> the GUI is not available (presenting in PT's GUI only works on Windows);
> the tools will stay headless

So PT's Simulation panel and its "PDU Details" window cannot be captured
through the MCP on this machine — `pt_screenshot` only ever returns the
topology canvas.

**Workaround used:** `pt_read_packet_trace` returns the same per-OSI-layer
text that the PDU Details panel shows, and we saved it to
`screenshots/v3-esp-vs-gre-evidence.md` with the canvas alongside it. For
the written report the two packets can be opened by hand in the PT GUI if an
image is wanted.

### Also noticed: PT's Simple PDU would not fire from a switch SVI

`pt_send_pdu` from BAF-SW1 (Vlan99 172.16.1.162) to HQ-CORE1 reported
`added` but produced **zero frames** in the event list. The same call
between two routers worked. Not chased further — the OSPF hellos gave
better evidence anyway, since they are traffic the tunnel genuinely carries
rather than traffic we injected.

### State at the end of the canary

| Check | Result |
|---|---|
| V1 phase 1 | `QM_IDLE` / `ACTIVE` both ends ✅ |
| V2 phase 2 | encaps 2→8, decaps 1→7 ✅ |
| Phase 1 parameters | AES-256 / SHA / pre-share / DH 5 / 86400, identical both ends ✅ |
| Tunnel1 adjacency | **FULL**, never dropped ✅ |
| DLA-R1 → 172.16.0.130 | 5/5 ✅ |
| DLA-R1 → 172.16.1.129 (Bafoussam) | 5/5 ✅ |
| HQ-R1, anything for 203.0.113.14 | **nothing** — BAF still plaintext ✅ |
| V3 ESP vs GRE | captured ✅ |

Saved to startup-config on both routers and verified in NVRAM: HQ-R1 140
lines, DLA-R1 153 lines, both containing `crypto map BANK-MAP` on G0/0.
Snapshot `pkt/phase-07-ipsec-canary.pkt`.

**Stopping before the other three tunnels.**


## 2026-12-01 — "the VPN is gone": wrong file, and a correction to our V3 proof

### What was reported

A capture at ISP-A of a packet from 203.0.113.10 to 203.0.113.2 — the
canary tunnel — showed `PRO 0x2f` with a readable GRE section and a
readable inner IP header. Plain GRE on the wire, not ESP. A capture at
DLA-R1 from 203.0.113.2 showed readable GRE too.

That observation was **correct**, and stopping the rollout was the right
call.

### What was actually wrong: Packet Tracer had the wrong file open

```
pt_project_metadata -> saved_filename:
  .../pkt/phase-07-pre-ipsec.pkt
```

That is the rollback snapshot taken **before** blocks 1-4 were configured.
The IPsec canary was never in it.

Diagnosis, in order:

| Evidence | What it showed |
|---|---|
| Console state | both routers in **user mode**, "console primed" |
| `show version` | uptime 4m40s, `System returned to ROM by power-on` |
| `show crypto map` | **empty** on both routers |
| `show crypto isakmp sa` | no SA on either |
| HQ-R1 `running \| include crypto` | policy 10 + transform set only |
| DLA-R1 `running \| include crypto` | **nothing at all** |

**The asymmetry was the fingerprint.** HQ-R1 keeping the policy and
transform set while DLA-R1 had nothing is exactly the pre-IPsec state:
HQ-R1 had those two left over from the earlier licence test, and DLA-R1
had never been touched. No other explanation produces that pattern.

`show startup-config` on HQ-R1 clinched it — 1936 bytes, with the policy
and transform set but **no** `crypto isakmp key`, **no** `crypto map
BANK-MAP`, and no binding on G0/0. Running and startup matched exactly, so
nothing had been rejected during replay.

### The three suspects, each ruled out

- **"Crypto lost after a save/reload."** No. The save was real and
  verified (140 and 153 lines in NVRAM). This NVRAM simply belongs to a
  different file.
- **"SAs expired and were not renegotiated."** No. An expired SA leaves
  the crypto map in place and renegotiates on the next interesting packet.
  Here the whole map was absent from the configuration.
- **"PT showing the inner layers of an ESP packet."** No. The reading was
  literal and correct; it really was plain GRE in that file.

A fourth suspect we also cleared, because it would have been the serious
one: a **licence replay failure**, where `license boot module ...
securityk9` is parsed from startup but only takes effect after a reboot,
so every `crypto` line in the same startup-config gets rejected. That
would have made the whole VPN layer fragile. It is not what happened, and
the cold-load test below proves it cannot happen here.

### Cold-load durability test — a result we did not have before

With `pkt/phase-07-ipsec-canary.pkt` opened fresh, at **27 seconds**
uptime on both routers:

```
HQ-R1#  show crypto map
        Interfaces using crypto map BANK-MAP:
                GigabitEthernet0/0
DLA-R1# show crypto map
        Interfaces using crypto map BANK-MAP:
                GigabitEthernet0/0
```

All five crypto lines present in the running-config on both routers. **The
crypto configuration survives a Packet Tracer file reopen**, including the
interface binding. Last night's canary was never cold-tested; now it has
been.

### Re-verification from zero

| Check | Result |
|---|---|
| Crypto map bound to G0/0 | both routers ✅ |
| V1 `show crypto isakmp sa` | HQ-R1 `QM_IDLE / ACTIVE` ✅ |
| V2 counters, DLA-R1 | encaps **42 → 49**, decaps **47 → 54** ✅ |
| SPIs | `0x3BACE1FB` / `0x60DD8DAC` — **new**, renegotiated after boot ✅ |
| Both tunnel adjacencies | FULL ✅ |
| DLA-R1 → 172.16.0.130 | 5/5 ✅ |
| DLA-R1 → 172.16.1.129 | 5/5 ✅ |
| HQ-R1 crypto map entries | only entry 10 — nothing for 203.0.113.14 ✅ |

**No `clear ip ospf process` was needed.** Immediately after the cold load
DLA-R1 had FULL adjacencies but `% Subnet not in table` for 172.16.0.128,
which looks exactly like the SPF quirk. It was not — HQ-R1's own routes
were only 8 seconds old at that point, so the network was still
converging. After a `pt_fast_forward`, the route appeared via both tunnels
on its own. **Waiting was the right move; clearing would have hidden the
fact that it recovers unaided.**

### ⚠ Correction: our V3 proof was built on an unsound reading

The V3 write-up argued from the Simulation event list's **Type** column —
`IPsec` meaning encrypted, `OSPF` meaning plaintext. **That inference does
not hold.**

On the cold load, frame 116 is an OSPF hello on **Tunnel1** whose own
decision log says `ESP encrypts the received packet`. It is encrypted.
The identical packet appears at ISP-A (frame 117, same sim_time) labelled
**`OSPF` / `224.0.0.5`** — the very labelling we had treated as proof of
plaintext. A later Tunnel1 packet (frame 172) *was* labelled `IPsec`.

So PT labels the same kind of packet inconsistently, and the Type column
cannot decide the question. The conclusion was right but the reasoning was
weak, and a weak proof of a security property is worth correcting.

**The replacement proof compares Tunnel1 and Tunnel2 on the same router,
out of the same interface, in the same second:**

```
Frame 116 (Tunnel1):  ... The traffic is interesting traffic and needs to
                          be encrypted and encapsulated in IPSec PDUs.
                          ESP encrypts the received packet.
                          An IPSEC (ESP/AH) message is sending out of G0/0.

Frame 137 (Tunnel2):  ... The packet received on Tunnel2 needs to be
                          encapsulated in GRE.
                          [no ESP line anywhere]
                          GigabitEthernet0/0 sends out the frame.
```

Every variable is held constant except whether the crypto ACL matched.
Full text in `screenshots/v3-esp-vs-gre-evidence.md`.

### A trap this leaves for anyone capturing later

On the DLA-R1 ↔ ISP-A link, **plaintext GRE legitimately exists**: it is
Tunnel2 traffic to HQ-R2 (`203.0.113.10 → 203.0.113.6`), deliberately not
encrypted yet. A capture there will show a mixture. Tell them apart by the
**outer destination**: `→ 203.0.113.2` is the encrypted canary tunnel,
`→ 203.0.113.6` is not. This disappears once the rollout is finished.

### Minor: a stale ISAKMP entry on DLA-R1

DLA-R1 showed `QM_IDLE ... ACTIVE (deleted)` while HQ-R1 showed a clean
`ACTIVE`, and phase 2 was demonstrably healthy on both (counters climbing,
ESP SAs ACTIVE with fresh SPIs). Recorded as a cosmetic PT oddity; the
phase 2 evidence is what matters and it is unambiguous.

## 2026-12-01 — Layer 7 complete: all four tunnels encrypted

Rolled out one tunnel at a time. Before starting, `pt_project_metadata`
confirmed `pkt/phase-07-ipsec-canary.pkt` was the open file.

### The thing that made each tunnel different: which end was already live

A crypto map does nothing until it is bound to an interface, but once it
**is** bound, any new entry added to it goes live **the moment that entry
is complete**. So the risk changed at every step, and the order had to
change with it.

| Tunnel | HQ end bound already? | Branch end bound already? | Live as typed |
|---|---|---|---|
| HQ-R1 ↔ DLA-R1 (canary) | no | no | neither — bind both at the end |
| HQ-R2 ↔ DLA-R1 | no (HQ-R2 blank) | **yes** | **DLA-R1 entry 20** |
| HQ-R1 ↔ BAF-R1 | **yes** | no (BAF-R1 blank) | **HQ-R1 entry 20** |
| HQ-R2 ↔ BAF-R1 | **yes** | **yes** | **both entry 20s** |

The pattern each time: build the *unbound* end completely first (inert,
nothing changes), then land the live piece and the binding **together** as
parallel commands so they fall in the same simulation tick. That worked —
the canary's two `%CRYPTO-6-ISAKMP_ON_OFF` messages carried identical
timestamps, and no tunnel adjacency ever dropped during the whole rollout.

For the last tunnel there was no unbound end at all: both entry 20s went
live as typed, so both had to land together.

**The safety net was always the other tunnel.** Each branch has two, and
we never touched both at once, so each site kept a working path to HQ
throughout. This is the redundancy from D-04 earning its keep during a
maintenance window, not just during a failure.

### Rollback, and a trap inside it

```
no crypto map BANK-MAP 20       <- correct: removes one tunnel
no crypto map BANK-MAP          <- WRONG once a map has two entries
```

Once a crypto map holds two entries, unbinding it from the interface takes
**both** tunnels down, including a working one. The rollback for any live
map is always the single entry number.

### Verification

| Check | Result |
|---|---|
| ISAKMP SAs, DLA-R1 | 2 — `203.0.113.2` and `203.0.113.6`, both `QM_IDLE` ✅ |
| ISAKMP SAs, BAF-R1 | 2 — `203.0.113.2` and `203.0.113.6`, both `QM_IDLE` ✅ |
| Canary SA undisturbed | encaps **109 → 116**, decaps **114 → 121** ✅ |
| New SA (203.0.113.6) | encaps **9 → 16**, decaps **9 → 16** ✅ |
| All four adjacencies | FULL ✅ |
| DLA-R1 → HQ, Bafoussam | 5/5, 5/5 ✅ |
| BAF-R1 → HQ cores, Douala | 5/5, 5/5, 5/5 ✅ |
| NVRAM after `write memory` | HQ-R1 149, HQ-R2 148, DLA-R1 162, BAF-R1 162 ✅ |

### V3 after the rollout — using the decision log, not the Type column

The old proof compared Tunnel1 (encrypted) against Tunnel2 (plaintext) on
DLA-R1. That control is gone now, by design — so the new proof is the
**same tunnel before and after**.

`DLA-R1`, inbound from HQ-R2 on **Tunnel2**, *before* the rollout:

```
The GRE header of the packet is removed and sent to port Tunnel2.
The device receives an OSPF packet.
```

The same frame *after*:

```
ESP receives a ESP PDU which requires to be authenticated and decrypted.
ESP finds a matching SPI for the encrypted packet and decrypts it.
The GRE header of the packet is removed and sent to port Tunnel2.
The device receives an OSPF packet.
```

Two ESP lines appear where there were none. That is the whole change.

We also caught **real user traffic** being encrypted, which is better
evidence than an OSPF hello. `BAF-SW1` (VLAN 99 SVI, 172.16.1.162) pinging
HQ-CORE1, as seen on BAF-R1:

```
The subinterface GigabitEthernet0/1.99 accepts frames from this VLAN.
The destination network can be reached via 172.16.2.17.
The packet received on Tunnel1 needs to be encapsulated in GRE.
The traffic is interesting traffic and needs to be encrypted ...
ESP encrypts the received packet.
An IPSEC (ESP/AH) message is sending out of GigabitEthernet0/0.
```

and the reply coming back decrypted and forwarded to the LAN. This is a
**172.16.x.x unicast between two real devices**, so it partly answers the
V3b caveat already — though V3b stays open for a PC-to-server test after
DHCP.

At ISP-A, all four tunnels now appear with only their public addresses:

```
HQ-R2  -> 203.0.113.10      HQ-R1  -> 203.0.113.10
DLA-R1 -> 203.0.113.6       DLA-R1 -> 203.0.113.2
BAF-R1 -> 203.0.113.2       HQ-R1  -> 203.0.113.14
```

**No plaintext GRE remains anywhere between the sites.** The mixture that
previously made captures confusing is gone.

### The Type column quirk, reconfirmed

Even with every tunnel encrypted, frames still appear in the event list
typed `OSPF` with destination `224.0.0.5` — frame 385 is labelled that way
while its own decision log shows ESP decryption. This is the same
inconsistency recorded on 2026-12-01 and it is now doubly confirmed.
**Read the decision log, never the Type column.**

### ⚠ PT counter bug: recv errors misattributed between SAs on one map

Once DLA-R1 had two peers, the canary's SA started reporting `#recv
errors` climbing from 0:

| Read | `203.0.113.6` SA decaps | `203.0.113.2` SA **recv errors** |
|---|---|---|
| first | 9 | 9 |
| second | 16 | 16 |

**Exactly equal, including the starting value.** DLA-R1 is tallying the
*new* peer's inbound packets as errors against the *canary's* SA.

It is not real loss: HQ-R1 reports `#recv errors 0` and its `encaps 123`
matches DLA-R1's `decaps 121` (two in flight), so every packet is arriving
and being decrypted. Supporting evidence that this is a PT defect: the
`show crypto ipsec sa` output is visibly malformed with two peers (the
`.6` SA details are printed nested inside the `.2` peer's block), and the
two SAs collide on `conn id: 2008`.

**Consequence for marking:** on a router with more than one peer in one
crypto map, `#recv errors` in PT cannot be trusted. Compare the far end's
`encaps` with the local `decaps` instead.

## 2026-12-01 — Layer 8: DHCP, DNS, servers, NTP and Syslog

### What was built

| Server | Address | Services ON |
|---|---|---|
| SRV-NET | 172.16.0.134 /28, gw .129 | DHCP, DNS, Syslog, NTP |
| SRV-APP | 172.16.0.132 /28, gw .129 | HTTP, HTTPS |
| SRV-DB | 172.16.0.133 /28, gw .129 | **none** |
| SRV-WEB | 172.16.0.180 /29, gw .177 | HTTP, HTTPS |

TFTP, FTP, SMTP and POP3 were switched **off** on all four, item by item,
and HTTP/HTTPS off on SRV-NET and SRV-DB. Least functionality is a real
step, not a formality — a Server-PT arrives with several of these on.

The servers' gateway `172.16.0.129` is the **VLAN 20 HSRP virtual IP**
(`show standby brief` confirms `Vl20 ... Virtual IP 172.16.0.129`), for the
same reason the PCs get `172.16.0.1`: it survives a core switch failing.

### ⚠ The factory DHCP pool was a live hazard

Creating `HQ-USERS` revealed PT's default `serverPool`, which it had seeded
from the server's own subnet:

```
serverPool  network 172.16.0.128  mask 255.255.255.240
            start   172.16.0.128  end  172.16.2.127   max_users 512
            gateway 0.0.0.0       dns  0.0.0.0
```

Three things wrong with it: it covers the **servers** subnet where every
address is static and pointed at by DNS records; its range **runs past the
end of its own mask** (a /28 ending at .143, but claiming through
172.16.2.127, which is our infrastructure range); and it would hand out
gateway and DNS of `0.0.0.0`, breaking a client in a way that looks like a
routing fault.

It should never match, because our relayed requests carry a giaddr of
172.16.0.2/.3 which selects `HQ-USERS`. But "should never match" is what
fails during a demo. **Deleted** — PT allowed it, no fallback needed.

### DHCP: the pool is expressed differently on a server and a router

A router pool is the whole network with `ip dhcp excluded-address` ranges
carved out. A PT server takes a **start address and a maximum number of
users**. So HQ excludes nothing and instead starts at `.6` with 121 users.
PT computed the end itself as `.126`, independently confirming
`6 + 121 − 1 = 126`.

The mask inside the pool is the **client's** mask (`255.255.255.128`), not
the server's own `/28`. A server can serve a subnet it is not on — that is
what the relay is for.

### D1–D3: pass

| | Address | Mask | Gateway | DNS |
|---|---|---|---|---|
| HQ-PC01–06 | .7 .9 .11 .12 .13 .15 | /25 | **172.16.0.1** | .134 |
| DLA-PC01–04 | 172.16.1.6 .7 .8 .10 | /26 | 172.16.1.1 | .134 |
| BAF-PC01–02 | 172.16.1.135 .136 | /27 | 172.16.1.129 | .134 |

The HQ gateway is the **HSRP virtual IP**, not .2 or .3 — D1's real point.
Douala's first lease was `.6`, proving the `.1–.5` exclusion took effect
**despite PT reporting `Excluded addresses: 1` instead of 5**. The lease is
the evidence; that counter is wrong.

### S1–S4: pass

- **S1** `http://app.bank.internal` loads at HQ, Douala and Bafoussam.
- **S2** `nslookup www.bank.internal` → **172.16.0.180**, the private DMZ
  address, from both an HQ and a branch PC. No NAT hairpinning.
- **S3** Syslog collecting, with millisecond timestamps.
- **S4** `Clock is synchronized, stratum 2, reference is 172.16.0.134` on a
  router, a multilayer switch, an access switch **and both branch devices**
  — which reach the server through the encrypted tunnels. Offsets −7 to
  +9 ms; clocks agree to ~0.2 s.

**We nearly got S4 wrong.** At first every client showed
`Clock is unsynchronized, stratum 16` with an offset of 1065081491001 ms
(~33.8 years), because the devices boot to March 1993. The conclusion drawn
was that IOS would refuse to step an offset that large and that `clock set`
would be needed as a bootstrap. **That was wrong.** Given more polling
cycles (`reach` climbing 37 → 377) PT stepped the clocks by itself, and no
`clock set` was needed. The lesson is to let NTP poll several times before
judging it: a single early `show ntp status` says nothing.

### Syslog showed exactly why NTP matters

Before the clocks converged, the collector held this:

```
01:32:05  172.16.2.10   (DLA-R1)
04:17:07  172.16.2.5    (HQ-R2)
06:47:48  172.16.0.130  (HQ-CORE1)
07:07:37  172.16.0.148  (HQ-ACC1)
```

Those events were seconds apart in reality and the devices disagree by
**hours**. That is the log-correlation failure docs/07 §6 describes, visible
in our own data. After NTP converged, the V4 timeline below correlates
across four devices to the millisecond.

Also worth noting: the branch routers log from their **tunnel** addresses
(172.16.2.10, .14, .18, .22), so syslog from Douala and Bafoussam travels
inside the encrypted tunnels.

### V3b: pass — the caveat from V3 is now closed

Real PC to real server, `172.16.1.6` → `172.16.0.132`, at DLA-R1:

```
The subinterface GigabitEthernet0/1.10 accepts frames from this VLAN.
The packet received on Tunnel1 needs to be encapsulated in GRE.
The traffic is interesting traffic and needs to be encrypted ...
ESP encrypts the received packet.
```

and the reply `ESP finds a matching SPI for the encrypted packet and
decrypts it.` This is the inner **172.16.x.x unicast** that V3 could not
show before DHCP existed.

### ⚠ V4: the lost-ping measurement is NOT obtainable through this bridge

The plan was a continuous ping from a Douala PC while HQ-R1's G0/0 is shut,
counting lost replies. **It does not work, and the reason is worth
recording.**

The MCP bridge **serialises calls**. A long `pt_host_command` ping and a
`pt_cli` shutdown issued as "parallel" tool calls do not overlap — they run
one after the other. Three attempts:

| Attempt | Result | Why it proves nothing |
|---|---|---|
| ping -n 150 + shutdown | 150/150, 0 lost | never overlapped the failure |
| ping -n 120 + shutdown | 120/120, 0 lost, **TTL 125 throughout** | TTL never changed, so the path never moved during the run |
| shutdown, then ping -n 90 | 89/90, **TTL 124 throughout** | failover already complete before the ping started |

The TTL is the giveaway: 125 on the short path via HQ-R1, **124** via HQ-R2
(one extra hop, HQ-CORE2 → HQ-CORE1 to reach SRV-APP). A run that spans the
failover must show the TTL change. None did.

This also corrects an earlier guess: PT's `ping -n` is **not** faster than
1/second. Bracketing a 200-ping run between two NTP-synced `show clock`
reads gave 213 s for 200 pings, so ~1.07 s each. The problem is purely the
serialisation, not the ping rate.

**The log timestamps are the sound measurement**, and they are now precise
because NTP works.

### V4 measured from the logs — two independent runs

**Run 1**

| Time | Device | Event | Δ from failure |
|---|---|---|---|
| 15:13:34.953 | HQ-R1 | G0/0 administratively down, both tunnels down | 0 |
| 15:13:36.715 | HQ-R2 | HSRP Grp 30 Standby → **Active** | **+1.76 s** |
| 15:14:05.573 | BAF-R1 | Tunnel1 FULL→DOWN, *Dead timer expired* | **+30.62 s** |
| 15:14:05.627 | DLA-R1 | Tunnel1 FULL→DOWN, *Dead timer expired* | **+30.67 s** |
| 15:15:53.329 | HQ-R1 | G0/0 up (restore) | — |
| 15:15:53.812 | HQ-R1 | HSRP Grp 30 Standby → **Active** (failback) | +0.48 s |
| 15:16:03.34–.40 | all | four adjacencies LOADING → FULL | **+10.0 s** |

**Run 2**

| Time | Device | Event | Δ from failure |
|---|---|---|---|
| 15:22:08.886 | HQ-R1 | G0/0 administratively down | 0 |
| 15:22:11.653 | HQ-R2 | HSRP Grp 30 Standby → **Active** | **+2.77 s** |
| 15:22:43.448 | DLA-R1 | Tunnel1 *Dead timer expired* | **+34.56 s** |
| 15:22:43.482 | BAF-R1 | Tunnel1 *Dead timer expired* | **+34.60 s** |
| 15:24:18.394 | HQ-R1 | G0/0 up (restore) | — |
| 15:24:19.751 | HQ-R1 | HSRP Standby → **Active** (failback) | +1.36 s |
| 15:24:28.386–.397 | all | adjacencies LOADING → FULL | **+10.0 s** |

**Do the two measurements agree?** There is only one measurement — the
logs — because the ping count could not be obtained. But the **two runs
agree with each other**, which is the next best thing: detection at 30.6 s
and 34.6 s, recovery at 10.0 s both times, DMZ failover at 1.76 s and
2.77 s.

**Detection is 30–35 s, not the ~40 s predicted.** That is consistent with a
40 s dead interval: the timer had already been counting since the last
hello, 5–9 s before the failure. The dead interval is the **maximum**;
average detection is dead interval minus half the hello interval.

**V4's design prediction is confirmed:** the tunnel interface does *not* go
down by itself (the static default route keeps a path to 203.0.113.2
alive), so detection is entirely OSPF's dead timer. And the second,
independent consequence happened exactly as predicted — the same shutdown
dropped HQ-R1's DMZ HSRP priority to 95 and moved group 30 to HQ-R2 in
under 3 s. **One link failure, two failovers, at very different speeds.**

### F2 — run by hand in the PT GUI, and it did not test what F2 intended

**Method actually used.** The 3560 has no power button in Packet Tracer, so
instead of a power failure every port on HQ-CORE1 was shut from its CLI
(`interface range Fa0/1 - 24, Gi0/1 - 2` / `shutdown`). Recorded honestly:
this is a **gentler test than a power failure**, because the switch stayed
running, kept its configuration and kept its clock. A real power loss would
also have cost the time it takes to boot and re-learn.

**Timeline from HQ-CORE2's log** (NTP-synchronised, so these correlate):

| Time | Event | Δ |
|---|---|---|
| 15:36:38.36 | Fa0/23 and Fa0/24 down (both inter-core links) | 0 |
| 15:36:45.36 | HSRP **Vlan99** Standby → **Active** | **+7.0 s** |
| 15:36:46.36 | HSRP **Vlan10** Standby → **Active** | **+8.0 s** |
| 15:36:46.36 | HSRP **Vlan20** Standby → **Active** | **+8.0 s** |
| 15:37:16.37 | OSPF Nbr 172.16.2.243 on Vlan99 FULL→DOWN, *Dead timer expired* | +38.0 s |
| 15:37:17.37 | Fa0/23, Fa0/24 back up (restore) | — |
| 15:37:57.37 | HSRP Vlan99/10/20 Speak → Standby; OSPF .243 LOADING→FULL | +40 s |

**The gateway failover took 8 seconds**, not the 30-50 s the test predicted.
That is HSRP's own timers (3 s hello, 10 s hold) doing their job, and it is
*independent of spanning tree*. The 30-50 s figure in the test plan was
about STP forward delay on the access switches' blocked uplinks — but those
uplinks never had to move, because HQ-ACC1/2/3 each keep a second uplink to
HQ-CORE2 that was already in the topology.

### ⚠ F2's premise was wrong: SRV-APP is single-homed to HQ-CORE1

The ping used was HQ-PC01 → **172.16.0.132 (SRV-APP)**, and the topology is
`HQ-CORE1:Fa0/10 <-> SRV-APP:Fa0`. Shutting every port on HQ-CORE1
**disconnected SRV-APP itself**.

So the outage measured was not "how long until the gateway fails over" but
"how long SRV-APP was unplugged" — essentially the whole window from
15:36:38 to 15:37:17, about **39 s**, which is the duration of the induced
fault rather than any convergence time.

**This is a real design finding, not just a test artefact.** HSRP and the
dual uplinks protect the *default gateway* and the *path*; they do nothing
for a server with a single cable into a single switch. Losing HQ-CORE1
takes SRV-APP and SRV-DB with it (both on HQ-CORE1), while SRV-NET survives
on HQ-CORE2.

Options for the report: dual-home the servers with EtherChannel to both
cores, or at least split SRV-APP and SRV-DB across the two cores so one
core failure cannot remove the application and its database together.
Logged as an open item; it belongs in docs/02 as an amendment to D-04.

**A valid F2 would** ping something reachable independently of HQ-CORE1 —
for example HQ-PC01 → 172.16.0.134 (SRV-NET, on HQ-CORE2) — which isolates
the gateway failover from the server's own attachment.

### `%SPANTREE` messages: none were logged

Checked as asked. HQ-CORE2's buffer contains `%LINK`, `%LINEPROTO`,
`%HSRP-6-STATECHANGE` and `%OSPF-5-ADJCHG` for the event, and **no
`%SPANTREE` entries at all**. IOS does not log listening/learning/forwarding
transitions by default, so STP convergence leaves no timestamped trace.
`spanning-tree logging` would be needed. Consequence: **STP timing cannot be
measured from the logs** — only HSRP and OSPF can.

### Recovery verified

| Check | Result |
|---|---|
| HQ-CORE1 HSRP | **Active** on Vlan10, Vlan20, Vlan99 (priority 105, preempt) ✅ |
| HQ-CORE1 STP | **root** for VLANs 10/20/99/999 (4106/4116/4195/5095) ✅ |
| HQ-CORE2 root port | Fa0/23 again ✅ |
| HQ-ACC1 Gi0/1 / Gi0/2 | `Root FWD` / **`Altn BLK`** ✅ |
| HQ-CORE1 NTP | still `synchronized, stratum 2`, offset −2 ms ✅ |

HQ-CORE1 was never reloaded (ports shut, not powered off), so its
configuration and clock were never lost — consistent with the gentler
method recorded above.

### H4c follow-up: pass

With the forwarding inter-core link `Fa0/23` shut on HQ-CORE2,
SRV-APP → SRV-NET answered **8/10** (the two losses are STP settling and
ARP immediately after the link went down). VLAN 20 survived across Fa0/24,
which is what the test asks. No duration measured, as agreed.

## 2026-12-01 — Layer 9 (NAT/ACL) step 1: PT crashed during the SVI ACL test

### The corrected test

The first version of this test was wrong, and the correction is worth
keeping because the mistake is an easy one:

- a `permit ip any any` ACL **looks identical whether it is enforced or
  silently ignored**, so it cannot detect the thing we are testing for;
- the ping chosen to probe it, SRV-APP → SRV-NET, is **intra-VLAN**. Both
  are in VLAN 20, so the frame is switched and never passes through the
  Vlan20 SVI at all, in or out.

The corrected test uses a rule whose effect is visible, and traffic that
genuinely crosses the SVI outbound (VLAN 10 → VLAN 20):

```
ip access-list extended ACL-SVI-TEST
 deny icmp any host 172.16.0.132
 permit ip any any
!
interface Vlan20
 ip access-group ACL-SVI-TEST out
```

From **HQ-PC01** (VLAN 10): ping `172.16.0.132` must **fail** and ping
`172.16.0.134` must **succeed**. Applied to **both** cores, because
HQ-PC01's traffic may route through either.

### What happened

`HQ-CORE1` accepted all of it (`ip access-group ACL-SVI-TEST out` returned
ok). The identical batch sent to `HQ-CORE2` returned:

```
HQ-CORE2: could not use the console - No answer from PT (bridge timeout).
```

and every subsequent call returned "Packet Tracer is not connected over any
channel". `pgrep` finds **no Packet Tracer process**, and `~/pt/saves/` is
empty — the same signature as the crash recorded on 2026-11-30.

**This is the second PT crash of the project, and both involved a 3560.**
The first was reloading HQ-CORE2 immediately after HQ-CORE1; this one was
applying an outbound ACL to a 3560 SVI on the second core.

**Stated carefully: this is a correlation, not a proven cause.** HQ-CORE1
accepted the same commands seconds earlier without trouble. It may be the
SVI outbound ACL, it may be the second 3560 in quick succession (which is
what the earlier crash looked like), or it may be unrelated. What can be
said is that **both crashes happened on the second 3560 to be touched in
quick succession**, which is a pattern worth respecting.

### Nothing was lost

- `pkt/phase-08-dhcp-services.pkt` was saved **before** the test ACL, so
  reopening it gives a clean state with no `ACL-SVI-TEST` anywhere.
- Startup-configs on all 15 devices were written and committed in
  `926bb39`.
- The only casualty is the throwaway test ACL, which we intended to remove
  anyway.

### Consequence for the layer

The SVI outbound ACL question is **still unanswered**, and it is the
question the whole ACL design depends on (docs/08 §2.5). It has to be
re-run after PT is restarted — carefully, one core at a time, with a
snapshot first.

## 2026-12-01 — Layer 9: SERVERS-PROTECT on both cores

### The SVI outbound ACL works — docs/08 §2.5's worry does not apply

Re-run after the crash, on **HQ-CORE1 only**, with a snapshot first:

```
ip access-list extended ACL-SVI-TEST
 deny icmp any host 172.16.0.132
 permit ip any any
!
interface Vlan20
 ip access-group ACL-SVI-TEST out
```

| From HQ-PC01 (VLAN 10) | Result |
|---|---|
| → 172.16.0.132 with the ACL | **0/4**, `Destination host unreachable` from 172.16.0.2 |
| → 172.16.0.134 with the ACL | **4/4** |
| → 172.16.0.132 after removal | **3/3**, baseline restored |

```
deny icmp any host 172.16.0.132   (4 match(es))
permit ip any any                 (19 match(es))
```

Four matches for four pings. The ACL is **enforced**, and the reply comes
from the core itself (an ICMP unreachable), not a black hole. So the
**outbound SVI design stands** and the §2.5 fallback is not needed.

Note the unreachable is a useful diagnostic in its own right: the source
address of the ICMP error tells you **which core did the filtering**.

### The crash was not caused by the SVI ACL

The identical command sequence — the same ACL, the same
`ip access-group ... out` on `Vlan20` — was later applied to **HQ-CORE2**
without incident. That removes the SVI ACL as the explanation for the
crash recorded earlier, and leaves the "second 3560 touched in quick
succession" pattern as the better one. The trap stays as written:
snapshot before touching the second core, and leave a gap.

### Applied, and a correction to the health checks

The real `SERVERS-PROTECT` (docs/08 §2.2, 13 ACEs) went on HQ-CORE1
first, verified, snapshotted, then HQ-CORE2 as a separate step.

**A correction worth recording**, because it would have produced a false
alarm: `ping 172.16.0.134` is *not* a valid health check from a user PC.
Rule 3 permits only **UDP 53, 123 and 514** to SRV-NET, and ICMP is
permitted only from the management subnet (rule 5). A user ping to .134
therefore falls through to `deny ip any any` **by design**. The valid
health checks from a user PC are:

| Check | Exercises |
|---|---|
| `http://app.bank.internal` | DNS (rule 3) + HTTP (rule 1) |
| `nslookup www.bank.internal` | DNS (rule 3) |
| `ipconfig /renew` | DHCP relay (rule 4) |

All three pass. Ping-based server checks belong to **HQ-ADMIN** (A4) only.

### A1-A3 results

| Test | Expected | Actual |
|---|---|---|
| A1 HQ | ping fails, browse works | ping 0/3, page loads ✅ |
| A1 Douala | ping fails, browse works | ping 0/3, page loads ✅ |
| A2 ping the database | fails | 0/3 ✅ |
| A2 browse the database | fails | no answer ✅ (caveat below) |
| A3 SRV-APP → database | succeeds | 3/3 ✅ |

HQ-CORE1 counters after the run:

```
permit tcp 172.16.0.0/25 ... eq www     (5 match(es))   HQ browsing
permit tcp 172.16.1.0/26 ... eq www     (3 match(es))   Douala browsing
permit udp 172.16.0.0/22 ... eq domain  (2 match(es))   DNS
permit udp 172.16.0.0/22 ... eq 123    (39 match(es))   NTP
deny ip any any                        (20 match(es))   the blocked pings
```

Each rule carries its own traffic — no single rule is quietly covering for
another. The **39 NTP matches** also show the bank's clocks kept
synchronising straight through the new filter, so last layer's work was not
broken by this one.

**The Douala deny came back from 172.16.2.2**, HQ-CORE1's routed link to
HQ-R1, confirming branch traffic really does reach the core and get
filtered there rather than failing somewhere upstream.

**⚠ Honest caveat on A2's browse half.** SRV-DB runs no HTTP service at all
(docs/07 §5), so that browse would fail with or without the ACL. The ACL
blocks it first, but as *evidence* the test proves less than it looks. The
**ping** half is the meaningful one.

### "Protection survives a failover" — the test that matters

With the ACL on one core only, the protection is a coin flip: HQ traffic is
filtered only while **that** core is HSRP active. To prove CORE2's copy
actually works it has to be forced into the path, so the H6 method was used.

1. `shutdown` HQ-CORE1 `Gi0/1` → tracking drops CORE1 to **95**
2. HQ-CORE2 preempts and becomes **Active** for Vlan10/20/99 at 100
3. A1 re-run from HQ-PC01

| Observation | Meaning |
|---|---|
| `Destination host unreachable` from **172.16.0.3** | **HQ-CORE2** did the filtering, not CORE1 |
| `http://app.bank.internal/helloworld.html` loaded | permitted traffic still passes |
| CORE2 `deny ip any any` **(3 match(es))** | exactly the three blocked pings |
| CORE2 `permit tcp ... eq www` (5 match(es)) | the browse |

Then `no shutdown` on CORE1 Gi0/1; CORE1 preempted back to **105** and is
Active again on all three groups.

**This is the test that makes the pair meaningful.** A security control
applied to only one half of a redundant pair is not a control — the first
failover removes it silently, and nothing alerts. Both cores now carry it,
and that has been demonstrated rather than assumed.

Saved to startup-config on both cores; snapshot `pkt/phase-09-acl-cores.pkt`.

## 2026-12-01 — Layer 9: internet edge, HQ-ADMIN and NAT

### ⚠ The HWIC-1GE-SFP does not work — fallback used

docs/08 §6.5 preferred `HWIC-1GE-SFP` with a `GLC-T` copper SFP. The module
installs and the port appears, but **no SFP is available to fit**, and with
an empty cage the port cannot be cabled at all:

```
pt_add_link ISP-A/GigabitEthernet0/0/0 <-> INTERNET-PC
  -> "addLink returned but link not found on GigabitEthernet0/0/0"
```

The port also stayed `down/down` with its address configured. `GLC-T` does
not appear in PT's HWIC catalogue (`pt_list_modules router_model=2911
category=router_hwic` returns only HWIC-1GE-SFP, HWIC-2T, HWIC-4ESW,
HWIC-8A and HWIC-AP-AG-B).

**Fallback applied (pre-approved): `HWIC-4ESW`.** Four switchports
`Fa0/0/0–3`, so the address goes on an SVI instead of the port:

```
interface Vlan1
 ip address 198.51.100.1 255.255.255.0
 no shutdown
```

Cable to INTERNET-PC is **straight-through** (switchport to PC), not
crossover — the module changes the cable rule, because `Fa0/0/0` is a
switch port, not a routed one.

**Which option was used and why:** HWIC-4ESW, because HWIC-1GE-SFP is
unusable in PT without an SFP that the catalogue does not offer. Recorded
as a PT limitation per rule 8. docs/08 §6.5 should be amended to make
HWIC-4ESW the primary choice.

### ISP-A survived two power cycles intact

Modules require a power-off, and power-on reloads from startup-config.
Checked after **both** module changes:

```
Gi0/0  203.0.113.1   YES NVRAM up/up      S 203.0.113.4/30  via 203.0.113.18
Gi0/1  203.0.113.9   YES NVRAM up/up      S 203.0.113.12/30 via 203.0.113.18
Gi0/2  203.0.113.17  YES NVRAM up/up
```

`Method NVRAM` is the evidence it reloaded from startup-config. Both static
routes present both times. The save in `926bb39` is what made this safe.

### Unplanned provider-failure test — full recovery, no manual help

ISP-A's power-off cut Douala off completely (both its tunnels cross ISP-A)
and took Bafoussam's Tunnel1 down, exactly as predicted. After power-on:

| Check | Result |
|---|---|
| All four tunnel adjacencies | **FULL** (DLA-R1 Tunnel1 passed through `INIT`) |
| ISAKMP SAs, DLA-R1 | both `QM_IDLE/ACTIVE`, **new conn-ids 1078/1079** |
| ISAKMP SAs, BAF-R1 | both `QM_IDLE/ACTIVE` (1020/1085) |
| DLA-R1 → HQ-R1 / HQ-R2 loopbacks | 5/5, 5/5 |
| DLA-R1 → Bafoussam | 5/5 |
| DLA-PC01 → `http://app.bank.internal` | loads |

**The IPsec SAs tore down with the provider and rebuilt themselves.** No
`clear` of anything was needed and the SPF quirk did not appear. This is a
better availability test than one we would have designed, because nobody
chose when it happened.

### ⚠ A result that looks like a failure and is not

`DLA-R1# ping 172.16.0.132` returns `UUUUU`. That is **SERVERS-PROTECT
working**, not a routing fault: it is a *router-sourced* ICMP, and rule 1
permits only TCP 80/443 from `172.16.1.0/26`. Nothing matches, so
`deny ip any any` catches it.

Same trap as the `ping .134` correction, one layer out. **From here on,
reachability into VLAN 20 must be tested with permitted traffic** (browse,
nslookup) **or from HQ-ADMIN**. Pings to `172.16.2.x` loopbacks stay valid
— they are not behind the ACL.

### HQ-ADMIN built (D-18), and A4 passes

PC on `HQ-ACC1 Fa0/21`, access VLAN 99, PortFast + BPDU guard,
`172.16.0.151/28`, gateway `172.16.0.145` (the VLAN 99 HSRP VIP).

| From | → .132 | → .133 | → .134 |
|---|---|---|---|
| HQ-ADMIN (172.16.0.151) | **3/3** | **2/3** (one ARP) | **3/3** |
| HQ-PC01 (172.16.0.x user) | 0/3 | 0/3 | denied |

**This pair is the cleanest evidence in the whole ACL layer.** Same ACL,
same destinations, different source subnet. Rule 5
(`permit icmp 172.16.0.144 0.0.0.15 172.16.0.128 0.0.0.15`) is the only
ICMP permit, and it admits exactly the management subnet and nobody else.

### NAT applied, and the exemption reasoning verified

PAT on all four routers; static port-forwarding for SRV-WEB on HQ-R1
(203.0.113.2) and HQ-R2 (203.0.113.6). Inside: HQ `G0/1`+`G0/2`, branches
`G0/1.10`+`G0/1.99`. **Tunnel interfaces deliberately left unmarked.**

**No NAT exemption was added, and the reasoning is confirmed by test.**

Why none is needed, in two independent steps:

1. Traffic from a branch PC to HQ is routed out **Tunnel1/Tunnel2**, which
   carry no `ip nat outside`. NAT fires on an inside→outside interface
   *pair*, so nothing is translated there.
2. GRE then encapsulates it and the outer packet leaves `G0/0` (which *is*
   `ip nat outside`) sourced from the router's **public** address
   (203.0.113.10). `NAT-INSIDE` permits only `172.16.0.0 0.0.3.255`, so the
   outer packet does not match either.

docs/08 §6.3 already scopes the exemption to the plain-IPsec fallback,
which we did not take.

**The proof, in two halves — "no entries" only means something if NAT is
demonstrably working:**

DLA-R1, after a branch PC pinged the internet:

```
icmp 203.0.113.10:4  172.16.1.7:4  198.51.100.10:4   <- PAT IS working
icmp 203.0.113.10:5  172.16.1.7:5  198.51.100.10:5
icmp 203.0.113.10:6  172.16.1.7:6  198.51.100.10:6
icmp 203.0.113.10:7  172.16.1.7:7  198.51.100.10:7
```

**No GRE entry, no tunnel-address entry**, despite both tunnels carrying
OSPF hellos every 10 seconds throughout. And both adjacencies stayed
`FULL` across the whole NAT rollout, on all four routers.

### N1-N3

HQ-R1's translation table holds all three results at once:

```
icmp 203.0.113.2:25  172.16.0.11:25  198.51.100.10:25    <- N3, PAT outbound
icmp 203.0.113.2:26  172.16.0.11:26  198.51.100.10:26
icmp 203.0.113.2:28  172.16.0.11:28  198.51.100.10:28
tcp  203.0.113.2:443 172.16.0.180:443 ---                <- static, idle
tcp  203.0.113.2:80  172.16.0.180:80  ---
tcp  203.0.113.2:80  172.16.0.180:80  198.51.100.10:1025 <- N1, a LIVE session
```

| Test | Expected | Result |
|---|---|---|
| **N1** `http://203.0.113.2` | loads | **loads** ✅ |
| **N1** `http://203.0.113.6` | does **not** load while HQ-R1 is DMZ-active | **does not load** ✅ — D-27 asymmetric NAT, as designed |
| **N2** ping .180, .132 from outside | all fail | `Destination host unreachable` from 198.51.100.1 ✅ |
| **N3** PAT entries | private:port → public:different port | ✅ both HQ and Douala |

The last line of HQ-R1's table is the nicest single piece of evidence in
this layer: an **active** translation with a real outside host,
`198.51.100.10:1025`, which is INTERNET-PC's browser session to the bank's
public site arriving through static NAT.

**Note on N1's second half:** the `.6` failure is a *pass*. SRV-WEB's
default gateway is the DMZ HSRP virtual IP `.177`, held by HQ-R1, so a
session entering via HQ-R2 leaves via HQ-R1 and the translation does not
match. That is D-27, written down before it was built and now observed.

### DMZ-IN on HQ-R1 and HQ-R2 — order is the whole design

```
ip access-list extended DMZ-IN
 permit tcp host 172.16.0.180 eq 80  172.16.0.0 0.0.3.255
 permit tcp host 172.16.0.180 eq 443 172.16.0.0 0.0.3.255
 deny   ip   172.16.0.176 0.0.0.7    172.16.0.0 0.0.3.255
 permit ip   172.16.0.176 0.0.0.7    any
!
interface GigabitEthernet0/2
 ip access-group DMZ-IN in
```

Counters on HQ-R1 after testing:

```
permit tcp host .180 eq www 172.16.0.0 0.0.3.255   (3 match(es))
deny   ip 172.16.0.176 0.0.0.7 172.16.0.0 0.0.3.255 (6 match(es))
permit ip 172.16.0.176 0.0.0.7 any                 (15 match(es))
```

**Six denies for exactly the six blocked pings** (3 to .133, 3 to .146).

**Why HSRP survives, and why it is rule 4 that saves it.** HSRP hellos
between HQ-R1 and HQ-R2 arrive on G0/2 sourced from 172.16.0.178/.179 —
both inside the DMZ block 172.16.0.176/29 — so they are caught by this ACL
like any other DMZ traffic. They are **not** stopped by the `deny`, because
their destination is `224.0.0.102`, which is not inside 172.16.0.0/22. They
fall through to rule 4 (`permit ip <DMZ> any`) and pass. Verified after
applying to each router: group 30 still shows HQ-R1 Active / HQ-R2 Standby.

Had rule 4 been omitted — a tempting "tighten it up" edit — the implicit
`deny ip any any` would have killed HSRP on the DMZ pair, and the symptom
(both routers claiming Active) would have looked nothing like an ACL fault.

### A7 and the expected side-effects

| Check | Result |
|---|---|
| A7: SRV-WEB → 172.16.0.133 | **0/3**, unreachable from 172.16.0.178 ✅ |
| A7: SRV-WEB → 172.16.0.146 | **0/3** ✅ |
| N1 still passes (INTERNET-PC → 203.0.113.2) | loads ✅ |
| Internal browse of www.bank.internal | loads ✅ (rule 1 permits the replies) |
| HSRP group 30 | HQ-R1 Active / HQ-R2 Standby ✅ |

**Expected and not a failure:** an internal user pinging `172.16.0.180` now
times out. The DMZ's *replies* to 172.16.0.0/22 are denied by rule 3 — only
its HTTP/HTTPS replies are allowed back. Browsing the site still works,
which is the whole point: the web service is reachable, the host is not.

### MGMT-ONLY on the twelve

```
ip access-list standard MGMT-ONLY
 permit 172.16.0.144 0.0.0.15
!
line vty 0 4     ! and 5 15 on the switches
 access-class MGMT-ONLY in
```

**Proven both ways**, which matters — "refused" alone could simply mean the
service is broken:

| From | telnet 172.16.0.148 (HQ-ACC1) |
|---|---|
| HQ-PC01 (user VLAN) | `% Connection refused by remote host` |
| HQ-ADMIN (172.16.0.151, management) | `Open` — accepted, then closed as no VTY password exists yet |

That is **A5's mechanism** demonstrated ahead of the hardening layer. The
refusal happens *before* any password is requested, which is the defence in
depth docs/08 §4.2 describes: a stolen password is useless from the wrong
subnet.

`access-class` is the VTY-specific form — `ip access-group` filters traffic
*through* an interface, `access-class` filters connections *to the device*.

Applied to the twelve we administer. HQ-DMZ-SW has no IP (D-13) so has no
VTY to protect; ISP-A and ISP-B are not ours.

## 2026-12-01 — Layer 10: hardening and SSH

### The canary answered the real question first

The worry was not the commands but the **prompts**: `enable secret` makes
`enable` ask for a password interactively, exactly like the securityk9
licence EULA that the bridge could not answer. If the bridge could not
answer this one, every remaining device would have been unreachable.

`pt_cli`'s documentation holds the answer: *"`[yes/no]` and `Password:`
questions are NOT answered automatically: put the answer as the next
command."* Tested on HQ-ACC1 immediately after setting the secret:

```
HQ-ACC1>enable              [WAITING FOR ANSWER]
Password: ********          [ok]
HQ-ACC1#show privilege      Current privilege level is 15
```

**The bridge can answer password prompts.** That single test unblocked the
whole layer, and it is the same mechanism that later made the SSH login
test possible.

### ⚠ PT switches reject `crypto key generate rsa modulus 2048`

```
HQ-ACC1(config)#crypto key generate rsa modulus 2048
                                     ^
% Invalid input detected at '^' marker.
```

Only the **interactive** form exists in PT. Answering the prompt works:

```
crypto key generate rsa
2048
→ The name for the keys will be: HQ-ACC1.bank.internal
→ % Generating 2048 bit RSA keys, keys will be non-exportable...[OK]
```

2048 bits was accepted on all twelve and generated in seconds, so the
1024-bit fallback was not needed. Note the key name is
`hostname.domain-name` — which is why `ip domain-name` must come first.

### ⚠ A multi-line banner costs 90 s per line through the bridge

Entering `banner motd #` puts the console into text-entry mode, where it
returns **no prompt** until the delimiter. The bridge waits the full
timeout on every line:

```
banner motd #                                    [TIMEOUT]
  WARNING: Authorised access only...             [TIMEOUT]
  Disconnect immediately...                      [TIMEOUT]
#                                                [ok]
```

The banner was still set correctly, but it cost 270 s. For the other
eleven devices a **single-line banner** was used —
`banner motd #WARNING: ... authorised user.#` — which is one command, self
terminating, and completed instantly. All 21 lines came back `ok` with no
timeouts.

### Applied to the twelve

`enable secret`, named `admin` account at privilege 15,
`service password-encryption`, `ip domain-name bank.internal`, 2048-bit
RSA key, `ip ssh version 2`, legal banner, and on **every** VTY range that
exists (`0 4` **and** `5 15` on routers as well as switches):
`transport input ssh`, `login local`, `exec-timeout 5 0`, plus the
`access-class MGMT-ONLY in` from the previous layer.

**`exec-timeout` was deliberately left off `line con 0`.** The console is
how the bridge drives every device; an idle timeout there would log the
session out mid-build.

### A5 and A6 — the contrast is the evidence

| From | Command | Result |
|---|---|---|
| HQ-ADMIN (172.16.0.151) | `ssh -l admin 172.16.0.148` | **banner shown, password accepted, privilege 15** |
| HQ-PC01 (user VLAN) | `ssh -l admin 172.16.0.148` | `% Connection refused by remote host` |
| HQ-ADMIN | `telnet 172.16.0.146` | `Open`, then closed — **no banner, no prompt** |
| HQ-ADMIN | `ssh -l admin 172.16.0.146` | banner, prompt, shell |

Two things worth drawing out for the report:

**A5.** HQ-PC01 never sees a password prompt at all, while HQ-ADMIN does.
That is `access-class MGMT-ONLY` acting **before authentication** — the
refusal happens at the transport, so a stolen password is useless from the
wrong subnet. That is what defence in depth means concretely.

**A6.** Telnet and SSH to the *same device* behave differently: telnet is
accepted at TCP level then dropped with no banner, SSH completes. The
telnet result on its own is ambiguous (it looked identical before
hardening, when no VTY password was set); it is only the **pair** that
proves `transport input ssh` is doing the work.

### Final regression — one test per requirement

| # | Requirement | Test | Result |
|---|---|---|---|
| 1 | Secure inter-site communication | DLA-PC01 browses `app.bank.internal` | page loads ✅ |
| 2 | Automatic IP allocation | HQ-PC02 `ipconfig /renew` | 172.16.0.8 /25, gw 172.16.0.1 ✅ |
| 3 | Access to central services from outside | INTERNET-PC → `http://203.0.113.2` | loads ✅ |
| 4 | Secure remote connectivity | SSH HQ-ADMIN → HQ-ACC3 | banner + shell ✅ |
| | | SSH HQ-PC01 → HQ-ACC3 | **refused** ✅ |
| 5 | HQ redundancy | shut HQ-CORE1 Gi0/1 | CORE2 Active on Vlan10/20/99, **HQ-PC01 still browsing** ✅ |
| | | restore | CORE1 preempts back to 105 on all three ✅ |

Every requirement in docs/00 is now demonstrated end to end on the built
network.

### Not done: A8 and A9

Port security (A8) and VLAN 998 PARKING (A9) were agreed as
time-permitting and were **not reached**. They are designed in docs/08
§8.2 and remain the first thing to build if time allows. A8 in particular
needs a second MAC presented to a secured port, which means moving a cable
in the GUI — not something the bridge can do cleanly.

## 2026-12-01 — F2b: the failover measurement F2 could not make

F2 was invalid as a convergence measurement because its ping target,
SRV-APP, is single-homed to the very switch being failed. F2b fixes both
flaws in the method:

- **target**: `172.16.0.134` (SRV-NET), which hangs off **HQ-CORE2**, so it
  stays reachable while HQ-CORE1 is down — the ping then measures the
  gateway failover and nothing else;
- **source**: **HQ-ADMIN**, not a user PC, because SERVERS-PROTECT permits
  ICMP into VLAN 20 only from the management subnet (rule 5). A user PC
  would have been denied by our own ACL and the test would have "failed"
  for the wrong reason.

### Two independent measurements, and they agree

| Method | Result |
|---|---|
| Continuous ping from HQ-ADMIN | **6 replies lost (~6-7 s)**, then steady; TTL 127 throughout |
| HQ-CORE2's log | ports down **18:05:16.055** → HSRP **Vlan99 Standby → Active 18:05:23.055** = **+7.0 s** |

Also logged: Vlan20 at +6.0 s, Vlan10 at +7.0 s, and the OSPF Vlan99
neighbour dropping at +39 s on the dead timer — long after traffic had
already recovered, which is the point: **HSRP, not OSPF, carries the
gateway failover.**

**Which number to quote, and why.** The log timestamp is the precise one.
A timed-out ping line can occupy more wall-clock time than the 1 s send
interval, so a lost-reply count is a **lower-bound estimate** rather than a
stopwatch. Quoting "6 lost replies" as "6 seconds" would be reading more
precision into it than it carries. The two agree to within a second, which
is what makes the pair convincing.

### The restore is the quieter result

Restoring the ports at **18:06:40** cost **no lost replies at all** — only
two slower ones (28 ms, 54 ms). CORE1 preempting back does not interrupt
traffic, because either core can reach SRV-NET; only the virtual IP's owner
changes. A failover costs ~7 s; the failback costs nothing. Worth saying in
the report, because it is not obvious that the two directions differ.

### Independent reproduction

F2b's **+7.0 s for Vlan99** is exactly the figure F2 produced for the same
group from a different run. Two separate tests, days apart in build terms,
agreeing to the tenth of a second — that is as close to a repeatable
measurement as this project gets.

### Recovery verified

| Check | Result |
|---|---|
| HQ-CORE1 HSRP | Active at 105 on Vlan10, Vlan20, Vlan99 ✅ |
| HQ-ACC1 Gi0/1 / Gi0/2 | `Root FWD` / **`Altn BLK`** ✅ |
| HQ-ACC1 Fa0/21 (HQ-ADMIN) | `Desg FWD` ✅ |

## 2026-12-01 — Consistency audit, and a real security gap it found

### Addressing: clean

Checked the built network against docs/01 and docs/06 mechanically:

- **every address configured on a device appears in docs/06** — no
  undocumented addresses;
- **every address inside 172.16.0.0/22 sits in the correct subnet with the
  correct mask** per docs/01's allocation table;
- the PT hosts, which have no `.cfg` file, were verified live: SRV-WEB
  `172.16.0.180/29` gw `.177`, HQ-ADMIN `172.16.0.151/28` gw `.145`. Both
  match docs/06.

Three apparent contradictions turned out to be the documents working
correctly: `172.16.0.160/29` and `172.16.1.64/28` appear **only in the
change-history sections** of docs/01 and docs/06, recording drift that was
caught and corrected. The live allocation is `/28` for the VPN pool and
`/29` for Douala management everywhere it matters.

### ⚠ The gap: `line vty 5 15` on the four routers had no `access-class`

```
line vty 0 4
 access-class MGMT-ONLY in     <- present
 transport input ssh
line vty 5 15
 exec-timeout 5 0              <- access-class MISSING
 transport input ssh
```

**How it happened.** MGMT-ONLY was applied with `access-class` on
`line vty 0 4` for the routers but on **both** ranges for the switches.
The hardening layer later added `transport input ssh`, `login local` and
`exec-timeout` to both ranges on every device — so lines 5-15 looked
configured, and the omission was invisible unless you compared the two
blocks line by line.

**Why it matters.** VTY lines are allocated **lowest-free-first**. An
attacker on a user VLAN who opens five sessions to occupy lines 0-4 would
land on line 5 — which had no source restriction at all. The protection
MGMT-ONLY exists to provide would have been bypassable by anyone patient
enough to open six connections. SSH authentication would still have
applied, but the defence-in-depth layer that makes a stolen password
useless from the wrong subnet would have been gone.

**Fixed** on HQ-R1, HQ-R2, DLA-R1 and BAF-R1 and saved. Verified that
HQ-CORE1 and BAF-SW1 (and therefore the switch set) already had it on both
ranges.

**The lesson for the report:** applying a control to "the VTY lines" is not
the same as applying it to *every* VTY line that exists. Always finish with
`show running-config | begin line vty` and read both blocks. This is the
second time in this project that a control was present but incomplete —
the first was SERVERS-PROTECT on one core only.

## 2026-12-01 — Layer 11: email (SRV-MAIL)

A requirement we had missed. The brief asks for "access to the central
banking services", and an internal mail service is part of what that means
for a bank with staff at three sites. Added as **D-29**.

### Built

SRV-MAIL at **172.16.0.135/28**, gateway .129 (the VLAN 20 HSRP virtual
IP), DNS .134, on **HQ-CORE2 Fa0/11** — access VLAN 20, PortFast, BPDU
guard, straight-through cable. **EMAIL only**; HTTP, HTTPS, TFTP, FTP and
SYSLOG all switched off. Domain `bank.internal`, accounts `hq.user` and
`dla.user`. DNS record `mail.bank.internal -> 172.16.0.135` added on
SRV-NET, and both clients point at the **name**, not the address.

**The subnetting absorbed it with no change at all.** docs/01 sized the
servers subnet for 3 servers + 20% growth = 4. SRV-MAIL is exactly that
fourth server. No subnet, mask, DHCP range or wildcard changed. The growth
allowance was not decoration — it absorbed a real requirement we had
missed, which is the best evidence in the project that the sizing method
was right.

### ⚠ Adding permits above an existing deny

A named ACL **appends**. Typing the six permits normally would have placed
them *after* `deny ip any any`, where nothing reaches them: the ACL would
have looked correct and blocked all email. We removed the explicit deny,
added the permits, then re-added it:

```
ip access-list extended SERVERS-PROTECT
 no deny ip any any
 ... six permits ...
 deny ip any any
```

No exposure in the window: every ACL ends in an **implicit** deny that
cannot be removed, so behaviour is identical while the explicit line is
absent. The explicit line exists only to give a hit counter.

Applied to HQ-CORE1 first, verified, then HQ-CORE2 as a separate step —
the discipline the earlier one-core finding taught us. Both now show the
six permits at positions 13-18 with the deny last.

### S5 passes, and the counters say something extra

| Core | Rule | SMTP | POP3 |
|---|---|---|---|
| HQ-CORE1 | `172.16.0.0/25 -> .135` | **5** | **5** |
| HQ-CORE2 | `172.16.1.0/26 -> .135` | **6** | **5** |
| both | `172.16.1.128/27 -> .135` | 0 | 0 |

DLA-PC01 sent to hq.user, HQ-PC01 received and replied, DLA-PC01 received
the reply. Each core carried its own site's traffic — HQ-CORE1 is HSRP
active for VLAN 10 so HQ-PC01 routes there, while branch traffic arrives
through the tunnels and reaches SRV-MAIL, which sits on HQ-CORE2. So the
test incidentally demonstrates **both** copies of SERVERS-PROTECT doing
real work, which is exactly what the one-core finding was about.

Bafoussam's rules sit at 0, correctly: no mail client is configured there.

**What S5 does not prove.** It shows mail is delivered and the permits
match. It does not show the blocked cases are blocked — we did not try
mail from the DMZ, because SRV-WEB has no mail client. That containment
argument rests on DMZ-IN (A7), not on an email test.

### Mail is not peer-to-peer

Worth stating for the report: DLA-PC01 never talks to HQ-PC01. Both talk
to SRV-MAIL — SMTP (TCP 25) to hand a message over, POP3 (TCP 110) to
collect. That is why one rule pair, to one host, covers the whole bank's
email.

## 2026-12-01 — ⚠ IPsec security associations expired and did not renegotiate

Found while collecting evidence for the report, not caused by any change
we made that day.

### Symptom

HQ-R1 had lost **both** tunnel adjacencies; only its neighbour over the
core link remained. The tunnels were `up/up`, the configuration was
unchanged, and phase 1 looked perfectly healthy on both ends:

```
HQ-R1# show crypto isakmp sa
203.0.113.14    203.0.113.2     QM_IDLE   1035  ACTIVE
203.0.113.10    203.0.113.2     QM_IDLE   1037  ACTIVE
```

### Root cause

Phase 1 was fine; **phase 2 had expired and not been rebuilt**:

```
HQ-R1# show crypto ipsec sa
   current outbound spi: 0x0(0)
     inbound esp sas:      <- empty
     outbound esp sas:     <- empty
```

The IPsec SA lifetime is 3600 seconds. The session had run about that
long. Both ends agreed the SA was gone, and DLA-R1 showed the asymmetry
plainly:

| DLA-R1 peer | Phase-2 SAs |
|---|---|
| 203.0.113.2 (HQ-R1) | empty, `spi 0x0(0)` |
| 203.0.113.6 (HQ-R2) | **ACTIVE**, remaining lifetime 1797 s |

So the HQ-R2 pair renegotiated on expiry and the HQ-R1 pair did not. Same
configuration, same lifetime, different outcome — which is why we record
this as simulator behaviour rather than a configuration error.

### Why it is hard to recover

**Traffic does not trigger a rebuild.** Normally the first interesting
packet starts a new quick-mode negotiation. Here it does not, because the
routers still believe they have a usable phase-1 channel. Pinging across
the tunnel returned 0/5 repeatedly.

**Packet Tracer has no `clear crypto` command at all.** Tested on both
ends, in four forms:

```
clear crypto sa          % Invalid input detected at '^' marker.
clear crypto isakmp      % Invalid input detected
clear crypto ipsec sa    % Invalid input detected
clear crypto session     % Invalid input detected
```

The caret points at `crypto` itself, so the keyword does not exist under
`clear`. On real IOS, `clear crypto sa` is the one-line fix.

**Bouncing the tunnel interfaces does not help either.** `shutdown` /
`no shutdown` on Tunnel1 and Tunnel2 restarts the GRE tunnels but leaves
the stale phase-1 association in place, so phase 2 still does not rebuild.
Verified: still 0/5 afterwards.

### The remaining fix

Re-applying the crypto map to the outside interface:

```
interface GigabitEthernet0/0
 no crypto map BANK-MAP
 crypto map BANK-MAP
```

Note this drops **every** tunnel on that router for the moment it takes,
so it must be done one router at a time and never on both HQ routers at
once.

### What saved us

**Nothing stopped working.** Douala and Bafoussam kept reaching HQ through
their HQ-R2 tunnels the entire time — the application loaded, and the S5
email test ran over exactly that path. This is the third time in the
project that the redundancy absorbed a failure we did not plan, and the
only one where the failure was in the security layer itself.
