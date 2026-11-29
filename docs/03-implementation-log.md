# Implementation log

Dated journal. One entry per working session: what was done, why, what broke,
and how it was fixed.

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
