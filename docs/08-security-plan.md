# Security plan

ACLs, VPN parameters and device hardening, planned before being applied
(CLAUDE.md rule 5).

> **Lab passwords only.** Every password and key in this file is for a
> Packet Tracer exercise on a local machine. None of them is a real
> credential, and none of them would be acceptable on real equipment.

## Access control lists

### In plain words first

> TO FILL IN — write each rule as a sentence before writing any IOS. For
> example: "A Douala PC may reach the banking application port on the
> application server, and nothing else in the servers VLAN." Getting the
> sentence right first is what stops the ACL from being wrong in a way that
> still looks plausible.

| # | Rule in plain words | Applies to | Direction |
|---|---|---|---|
| | | | |

### As IOS

| ACL name/number | Device | Interface | Direction | Entries |
|---|---|---|---|---|
| | | | | |

### Notes on order and the implicit deny

> TO FILL IN — ACL entries are read top to bottom and stop at the first match,
> and there is an invisible "deny any any" at the end of every ACL. Record the
> order chosen and why, and anything that had to be permitted explicitly
> because of that final deny.

## Site-to-site VPN

### ISAKMP / IKE phase 1 policy

| Parameter | Value | Notes |
|---|---|---|
| Policy number | | |
| Encryption | | |
| Hash | | |
| Authentication | | |
| Diffie-Hellman group | | |
| Lifetime | | |

### IPsec / phase 2 transform set

| Parameter | Value | Notes |
|---|---|---|
| Transform set name | | |
| Encryption | | |
| Integrity | | |
| Mode | | |

### Peers and pre-shared keys

| Local device | Peer device | Peer address | Pre-shared key | Notes |
|---|---|---|---|---|
| | | | | |

### Interesting traffic

> TO FILL IN — the crypto ACL that decides which traffic goes into the tunnel.
> Note that the two ends must mirror each other exactly.

| Device | ACL | Source | Destination | Notes |
|---|---|---|---|---|
| | | | | |

### Tunnel interfaces

> TO FILL IN — only if GRE over IPsec is used (see D-03). Cross-reference the
> tunnel addresses in docs/06-interface-addressing.md.

## SSH and password policy

| Setting | Value | Applies to | Notes |
|---|---|---|---|
| Hostname | | | |
| Domain name | | | |
| RSA key size | | | |
| SSH version | | | |
| Local username | | | |
| Enable secret | | | |
| Console/VTY timeout | | | |
| Login attempts before lockout | | | |

### Hardening checklist

| Item | Device(s) | Done | Notes |
|---|---|---|---|
| Telnet disabled (`transport input ssh`) | | | |
| Enable secret set (not enable password) | | | |
| Passwords encrypted (`service password-encryption`) | | | |
| Banner warning configured | | | |
| Unused ports shut down | | | |
| Port security on access ports | | | |
