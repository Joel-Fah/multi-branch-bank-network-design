# Services plan

DHCP, DNS and the other network services, planned on paper before anything is
configured (CLAUDE.md rule 5).

## DHCP

HQ VLANs are served by a DHCP server; the branches use pools on their local
router. The reasoning is in D-05 in docs/02-design-decisions.md.

### Pools

| Pool name | Served by | Network | Mask | Excluded addresses | Gateway | DNS | Lease |
|---|---|---|---|---|---|---|---|
| | | | | | | | |

### Exclusions — why

> TO FILL IN — every address that must never be handed out: gateways, HSRP
> virtual IPs, servers, printers, management addresses. Say what each reserved
> range is for, not just the range.

## Servers and static addresses

| Server | Role | VLAN | IP | Mask | Gateway | Services enabled |
|---|---|---|---|---|---|---|
| | | | | | | |

## DNS records

| Name | Type | Value | Notes |
|---|---|---|---|
| | | | |

## NTP

> TO FILL IN — which device is the time source, which devices sync to it, and
> why time matters here (log timestamps and certificate/crypto checks).

| Device | Role | Server address | Notes |
|---|---|---|---|
| | | | |

## Syslog

| Device | Logging to | Level | Notes |
|---|---|---|---|
| | | | |

## Packet Tracer limitations

> TO FILL IN — the real database and the real banking application cannot run
> in PT. Record what we use to stand in for them and what that does and does
> not prove.
