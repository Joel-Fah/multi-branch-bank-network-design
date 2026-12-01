# Security policy

## What this repository is

This is a **university coursework project**: a bank network designed and
built in **Cisco Packet Tracer**, a simulator. Nothing here runs on real
hardware, no device in it is reachable from any network, and no real
organisation's data, addresses or credentials appear anywhere in it.

It is published so that other students can read how the design was reasoned
through and how each claim was tested. It is **not** a production
configuration, and it should not be deployed as one.

## Credentials in this repository are deliberate, and are lab-only

The configurations, the documents and the Packet Tracer files contain
passwords in the clear. This is intentional — the project has to be
reproducible by a reader who opens the simulation — and every one of them is
a throwaway string invented for the exercise:

| Credential | Where it appears | What it is |
|---|---|---|
| `BankAdmin2026` | `enable secret` and the `admin` account on all twelve managed devices | Device login for the simulation |
| `BankVPN2026` | `crypto isakmp key` on the four edge routers | IPsec pre-shared key for the simulated tunnels |
| `BankMail2026` | The mailbox accounts configured on the mail server inside the `.pkt` files | Mail client login for the simulation |

**None of these has ever protected anything real.** They were never used on
any other system, account or service, and they are not reused anywhere. Do
not copy them into anything that matters.

You will also find an IOS password hash of the form `$1$...` in the
configuration backups. That is simply the hashed form of `BankAdmin2026`
above, produced by the simulator — it reveals nothing that this file has not
already told you.

The public IP addresses throughout (`203.0.113.0/24` and `198.51.100.0/24`)
are the **RFC 5737 documentation ranges**, reserved precisely so that
examples cannot collide with real addresses. The internal addressing comes
from RFC 1918 private space.

## Known weaknesses — described, not hidden

The project documents several things it did not do, because an honest
account is more useful than a tidy one. These are in
[`docs/09-summary.md`](docs/09-summary.md) and the report, and the main ones
are:

- **Port security and parked unused ports** are specified in the security
  plan but were not built.
- **`login local` on the console line** was deliberately skipped, because the
  console was how every device was reached during the build.
- **The access lists are stateless**, so the DMZ rules have to permit return
  traffic by matching a source port — a real firewall would track the
  connection instead.
- **Servers are single-homed**, so one core switch failing takes the
  application with it. One of the project's own tests exposed this.

If you are reading this repository for ideas, read that list too.

## Reporting a problem

There is nothing here to exploit, so there is no vulnerability disclosure
process. But if you find something that genuinely should not be published —
a real credential, a real address, personal information, anything that looks
like it escaped from somewhere it belonged — please **open an issue** on this
repository saying only that there is a problem and where, without reproducing
the sensitive value in the issue text. I will remove it.

The same applies if you spot a factual error in the design or a test result
that does not hold up. Corrections are welcome.
