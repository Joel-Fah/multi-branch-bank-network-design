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
