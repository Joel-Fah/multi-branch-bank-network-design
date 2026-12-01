# How AI was used in this project

I am disclosing this because a reader of the repository deserves to know
which parts of the work are mine and which were produced with help, and
because a course project that hides its tools teaches nobody anything.

## Short version

The requirements analysis, the subnetting, the design decisions and the
judgement about what counted as evidence are mine. Claude (Anthropic) was
used as a tutor while I worked through them, and Claude Code drove the build
in Packet Tracer through the
[MCP-Packet-Tracer](https://github.com/Mats2208/MCP-Packet-Tracer) server.
No configuration was applied to any device until I had read the commands,
understood what each block did, and said so.

## What I did myself

- Read the brief and wrote the requirements document.
- **All the subnetting.** The `172.16.0.0/22` split, the host counts, the
  growth allowance, every subnet boundary, every interface address. This was
  the learning goal of the course, so it would have been self-defeating to
  delegate it. Where I asked Claude to check my arithmetic, the standing rule
  was that it explain any mistake rather than quietly fix it, so that I had to
  find the correction myself. My tutor verified the numbers before they went
  into the addressing plan.
- Chose the topology, the redundancy model and the VPN approach, and wrote
  the reasoning for each as a numbered design decision.
- Approved every configuration before it was applied.
- Ran several of the tests by hand in the Packet Tracer GUI, including both
  failover measurements, because they needed a continuous ping that the
  automation could not produce — the automation runs one command at a time
  and cannot watch a ping while a switch is being failed.
- Corrected the automation's reasoning more than once. Two examples are in
  the build log: a test of an access list that could not have distinguished
  an enforced rule from an ignored one, and a "proof" of encryption that
  turned out to rest on a label in the simulator that does not mean what it
  appeared to mean.

## What Claude did

- Explained concepts when I asked — HSRP tracking, why a GRE tunnel needs
  IPsec to be private, why a stateless access list has to permit replies by
  matching a source port.
- Proposed the command blocks for each layer, with an explanation of what
  each block did and why, for me to approve or reject.
- Typed the approved commands into the devices, read back the results, and
  ran the verification commands.
- Drafted the documents in this repository from the decisions and results,
  in my own voice and to my own structure, which I then read and corrected.

## What the toolchain could not do

Worth recording, because it shaped the build:

- **The `securityk9` licence needs an interactive agreement** that the
  automation cannot answer, so I enabled it by hand on all four routers.
- **Generating an RSA key** has to be done interactively; the single-line
  form of the command does not exist in the simulator.
- **Continuous ping is impossible through the automation**, which is why I
  ran the failover tests myself.
- **The simulator crashed twice**, both times on the second multilayer switch
  touched in quick succession, which forced a save-before-touching habit.

## Credit where it is due

The automation side of this project was only possible because of
**[MCP-Packet-Tracer](https://github.com/Mats2208/MCP-Packet-Tracer)**, an
open-source MCP server by [Mats2208](https://github.com/Mats2208). It
bridges an AI agent to Packet Tracer's built-in scripting engine, so
commands can be typed into devices and `show` output read back without a
human clicking through the GUI twelve times for every layer.

Most of the "traps" recorded in the build log are Packet Tracer's own
quirks rather than the server's — commands IOS rejects in the simulator,
interactive prompts with nothing to answer them, a spanning-tree mode that
would not converge. Where the server itself had a rough edge I wrote that
down too, in the same place and the same tone, because a tool that is
honestly described is more useful than one that is praised.

Thank you to its author for publishing it.

## Why I think this is honest use

The thing I was being assessed on — subnetting, and justifying design
choices — I did. The thing I was not being assessed on — typing the same
configuration block into twelve devices without a typo — was automated. Where
the automation was wrong, I caught it, and where I was wrong, I was told why
rather than corrected silently. Every claim in the documents is backed by a
result I can reproduce in the Packet Tracer files in this repository.
