<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SCPN Fusion Fission Hybrid Core — CONTRIBUTING
-->

# Contributing

The repository is public and its gates run in CI on every push.
Contributions are coordinated directly with the owner
(<protoscience@anulum.li>).

## Ground rules

1. **Truthful maturity.** `reactor-domain.json` declares the evidence
   maturity and is the only place it is written; this file does not repeat
   it, because a value kept in two places goes stale in one of them. Do not
   add placeholder APIs, toy solvers, fabricated data, empty tests,
   readiness language, or any capability or claim entry without the
   evidence the reactor family standard requires for the maturity the
   manifest declares.
2. **Boundary discipline.** Work stays inside the fusion-fission-hybrid device boundary.
   Solver mathematics belongs to `SCPN-FUSION-CORE`; typed semantics to
   `SCPN-PHASE-ORCHESTRATOR`; control admission to `SCPN-CONTROL`;
   presentation to `SCPN-STUDIO`. Nothing here actuates hardware.
3. **Complete units.** A change ships with its implementation, strict typing,
   NumPy-convention docstrings, tests (statement- and branch-complete for new
   executable code), and documentation in the same commit.
4. **Model fidelity.** When physics models arrive, each must match its cited
   publication exactly within a declared applicability domain; simplified
   proxies cannot carry full-fidelity claims.
5. **Licensing and provenance.** Every file carries the seven-line
   provenance header in its native comment syntax (HTML comment in rendered
   Markdown; `REUSE.toml` annotations where a format has no comments).
   `reuse lint` must pass.
6. **Language and tone.** British English; descriptive names; no
   self-applied quality labels; no internal planning codes in any tracked
   file.

## Workflow

```bash
make bootstrap  # locked .venv/qualified; see docs/DEVELOPMENT.md for prerequisites
make scope      # actual maintained source and native gate enrolment
make lint
make typecheck  # complete configured package/tool/test/root/artwork scope
.venv/qualified/bin/python -m pytest -q tests/test_configuration.py  # choose the changed module
```

The CAD extra remains optional for runtime consumers. The default development
bootstrap includes CAD for its dedicated tests; `CAD=0` selects a static-only
profile. [Development setup](docs/DEVELOPMENT.md) documents protected environment
paths, exact tool versions and native workflow checks. Artwork dependencies are development tools, not runtime
requirements. Every new production module needs an exact dedicated test owner
and complete strict/lint/coverage enrolment in the same change.

The same toolchain is available as a development container
(`.devcontainer/devcontainer.json`). A change that a reader can notice adds a
fragment in [`changelog.d/`](changelog.d/README.md).

Before a commit, run the relevant focused gates, inspect the staged patch and
run the normal hooks. Full `make test validate preflight` qualification is
reserved for hosted CI or an authorised push/resource milestone; a local
scoped result is never a full-suite result. The complete gate contract is
in `VALIDATION.md`. Commits are atomic, descriptive and staged by explicit
pathspec. History is never rewritten.

## Security-relevant changes

Anything touching the threat model, the CONTROL adapter specification, or the
safety-envelope declarations follows `SECURITY.md` and requires owner review.
