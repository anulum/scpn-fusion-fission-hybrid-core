<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SCPN Fusion Fission Hybrid Core — Threat model
-->

# Threat model

Scoped to the current `architecture_only` state: the executable surface is
the validation tooling under `tools/`; the valuable content is the contract
metadata. The model is revisited whenever a new surface (adapter
implementation, solver seam, federation) is added.

## Assets

| Asset | Why it matters |
| --- | --- |
| `reactor-domain.json` | source of project identity; downstream projects bind to it |
| `studio/portfolio-descriptor.json` | what the portfolio layer would ingest; must never overstate maturity |
| `capability-inventory.json` | public truthfulness of "zero implemented capabilities" |
| `docs/CONTROL_ADAPTER_SPECIFICATION.md` | safety-relevant contract text (no-direct-actuation semantics) |
| Workflow definitions | future execution with hosted credentials |
| Licensing/provenance metadata | legal integrity of the repository |

## Trust boundaries and actors

- **Repository editor** (owner, reviewed contributor): trusted after review;
  every change passes the gate sequence.
- **Downstream consumer** (SPO, CONTROL, STUDIO tooling): trusts the
  manifest only as far as its digest and validator verdicts; must not be
  able to read more authority out of the metadata than the manifest grants.
- **Hosted CI**: untrusted-by-default execution environment; workflows
  therefore carry empty top-level permissions, per-job least privilege,
  pinned action commit objects, and bounded timeouts.
- **Supply chain**: the hash-locked Python toolchain (`uv.lock` and
  `requirements-bootstrap.lock`), the integrity-locked accessibility checker
  (`.github/web-checks/`), the link checker and the development container,
  both pinned by digest, the pinned hook revisions and the pinned GitHub
  Actions are the only third-party code paths.

## Misuse paths and mitigations

| Misuse path | Mitigation |
| --- | --- |
| Editing the descriptor or inventory to imply implemented capability | both files are generated; `--check` drift gates in pre-commit, preflight, and CI fail on any manual edit |
| Adding a capability or claim without evidence | validator fails on non-empty `capabilities`/`claims` at `architecture_only` |
| Re-pinning the SPO registry silently | the validator keeps the project, its configurations and the registry release as reviewed constants; it refuses every other release, a published one included, in every checkout, and a release record with other bytes; a portfolio map, when present, has to agree with the same constants |
| Treating review-only semantics or a Studio request as an actuator command | `spo_semantic_profile.actionable` is `false`; adapter specification defines no actuation verb; machine-protection statement is a required manifest field the validator enforces |
| Workflow tampering towards write authority | scaffold contains no write-authority workflow; permissions are empty at top level; action references must be 40-hex commit objects (the workflow guard enforces this) |
| Dependency substitution | exact version pins; dependabot updates land only through the full gate sequence |
| Malformed or ambiguous document fed to a public parser | strict UTF-8 JSON; NaN and infinity literals, duplicate members, bytes in a second spelling and nesting deeper than the decoder can follow are refused by all three parsers with the error type of the package; property tests and a coverage-guided fuzzer look for a document that breaks this |
| Secret introduction | no secrets exist or are needed; security-audit workflow and review gates scan the diff |

## Fail-closed behaviour

Every validator in `tools/` exits non-zero on the first unrecoverable
finding, treats a missing file, unparseable JSON, duplicate JSON keys, or an
unknown schema as failure (never as "skip"), and prints the exact failing
check. The preflight orchestrator aggregates gate results and fails if any
gate fails or cannot run — a missing tool is a failed gate, not a pass.

## Residual risks

- The ecosystem cross-check against the portfolio map runs only where the
  canonical map file is present (the local canonical checkout); a standalone
  checkout compares the manifest with the constants of the validator and with
  the release record. Accepted: the map is not distributed with the repository
  by design.
- A change that rewrites the constants of the validator, the release record and
  the manifest together passes in a standalone checkout. The control is the
  review of that change.
- Licence-text files and generated JSON carry no in-file provenance header
  (format constraints); REUSE.toml annotations close this gap.
- No cryptographic signing of the manifest exists yet; digest pinning covers
  integrity of derivation, not authorship. Signing is a future portfolio
  decision.
