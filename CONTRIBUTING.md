# Contributing

Thanks for looking. This is a **university coursework project**, which makes
it a slightly unusual thing to contribute to — the design decisions in it are
mine to defend to a marker, so I am not looking for pull requests that
redesign the network. But there are several kinds of contribution I would
genuinely welcome.

## What is most useful

**Corrections.** If a subnet boundary is wrong, a wildcard mask does not
match its subnet, a configuration line would not do what the document claims,
or a test result does not actually prove what it is said to prove — please
say so. The whole point of the project is that the reasoning holds up, and a
quiet error is worth more to me found than unfound.

**Reproduction reports.** If you open the Packet Tracer file and something
does not behave as `docs/04-test-plan.md` says it should, that is worth an
issue. Say which Packet Tracer version you used, which `.pkt` file, which
test, and what you saw instead.

**Questions about the reasoning.** If a design decision does not explain
itself well enough, that is a documentation bug. Open an issue and I will
improve the explanation.

**Simulator findings.** The build log keeps a running list of Packet Tracer
quirks — commands that do not exist, commands that are rejected in one form
but accepted in another, things that behave differently after a reload. If
you know one that is not on the list, it would be a useful addition for the
next student who hits it.

## What I would rather you did not open a pull request for

- Rewriting the addressing plan. The subnetting is the assessed part of the
  work and it has to stay mine.
- Changing a design decision without changing its justification. The
  decisions in `docs/02-design-decisions.md` are numbered and argued; a
  change to one is a change to its argument.
- Reformatting the documents. The plain, first-person style is deliberate.

## How to raise something

Open an issue. There are templates for a correction, a reproduction report
and a question. If you would rather send a patch, open the issue first so we
can agree what the fix should be — it saves you writing something I cannot
take.

For anything touching a credential or anything that looks like it should not
be public, read [SECURITY.md](SECURITY.md) first.

## Style, if you do send a patch

- The documents are Markdown, wrapped at about 76 characters, written in
  plain first person. No corporate voice.
- Configuration excerpts are real output or real input — not idealised. If
  the simulator rejected a line, the document says so.
- Every claim about behaviour should point at the test that shows it.

## Licensing of contributions

By contributing you agree that your contribution is licensed on the same
terms as the part of the repository it touches: **MIT** for configurations
and code-like files, **CC BY 4.0** for documentation. See [LICENSE](LICENSE)
and [LICENSE-docs](LICENSE-docs).

Everyone taking part is expected to follow the
[Code of Conduct](CODE_OF_CONDUCT.md).
