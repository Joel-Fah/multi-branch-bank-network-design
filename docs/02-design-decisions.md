# Design decisions

Format for every entry: **what was decided**, **what the alternatives were**,
and **why this one won**. A decision without a justification is worth no marks.

## D-01 — Address block: 172.16.0.0/22

> Placeholder.

## D-02 — WAN topology: hub-and-spoke with HQ as hub

> Placeholder. Alternatives: full mesh, partial mesh.

## D-03 — Inter-site security: GRE over IPsec (fallback plain IPsec)

> Placeholder. Why GRE: IPsec alone does not carry multicast, so a dynamic
> routing protocol cannot run across it.

## D-04 — HQ redundancy: 2 edge routers, 2 cores, EtherChannel, HSRP, Rapid PVST+

> Placeholder. Note the alignment of the STP root with the HSRP active device.

## D-05 — DHCP: server-based at HQ, router pools at branches

> Placeholder.

## D-06 — DMZ and NAT for the public web server

> Placeholder.

## D-07 — Remote connectivity

> Placeholder. Baseline SSH + management VLAN; teleworker VPN TO BE DECIDED.

## D-08 — Device models

> Placeholder. 2911 routers (securityk9), 3650-24PS cores, 2960-24TT access,
> Server-PT servers.

## Known Packet Tracer limitations

> Placeholder — anything PT cannot simulate, and the workaround used instead.
