<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SCPN Fusion Fission Hybrid Core — CHANGELOG
-->

# Changelog

Each release adds its notes below this paragraph. The older entries were written
by hand.

<!-- towncrier release notes start -->

## [Unreleased]

### Added

- Supply-chain and CI hardening: every workflow job starts with the pinned
  egress-hardening step; the security audit scans the hashed graphs
  (`uv.lock` and the bootstrap lock) with osv-scanner and runs the
  repository's own Semgrep rules
  (`.semgrep.yml`) in a digest-pinned container without network; pull
  requests get a dependency review. `tests/test_ci_hardening.py` keeps the
  arrangement in place.
- Lint hooks for YAML (yamllint), Markdown (markdownlint-cli2) and TOML
  (taplo), and a conventional-commit form check at commit-msg beside the
  trailer check.
- `SECURITY-INSIGHTS.yml`, an OpenSSF Security Insights 2.2.0 document of the
  reporting route, the owner, the licence, the linked policies, the security
  tools the workflows run and the release distribution points, and
  `MAINTAINERS.md` with the bus factor (one).
  `tests/test_security_insights.py` binds every fact the document states to
  the repository.
- The text and data mining reservation of the README is also in a root
  `NOTICE` file, with its REUSE sidecar, as in the group's other
  repositories.
- The Zenodo archive of release 0.1.0 in the README and the citation file:
  a DOI badge for the concept DOI `10.5281/zenodo.24977155`, a citation paragraph naming
  the concept and version DOIs, and both DOIs in `CITATION.cff` (`doi` holds
  the concept DOI, as in the group's other cores).
- The OpenSSF Scorecard badge, now that the Scorecard workflow publishes its
  result.

### Changed

- Markdown and TOML files follow the new linters: table separator rows carry
  spaces; e-mail addresses are autolinked; the NOTICE title is a heading;
  repeated `Added` and `Changed` lists within a release section are one list (no
  entry changed); TOML comments are aligned (`pyproject.toml`; the data are
  unchanged).
- The development toolchain moves to uv 0.13.13 (from 0.13.4) and pip 26.3
  (from 26.2.1) in the bootstrap requirements and their hash lock, the
  Makefile, `pyproject.toml` and the development guide, and to matplotlib
  3.11.2 (from 3.11.1), with `uv.lock` regenerated; the workflows use
  actions/setup-python 7.1.0, pinned to the release's commit.
- The kernel library dependency moves to its 3.0.0 release (commit `f60bd1b4`,
  from the 0.1.0.dev0 commit `9ea9eaee`) in `pyproject.toml`, `uv.lock` and
  the `kernel_library` pin of `reactor-domain.json` (version, source commit
  and the SHA-256 of its `kernel-inventory.json`). The eight kernels this
  repository uses are all in the 3.0.0 inventory. The Studio descriptor, the
  capability inventory and the plan-envelope test fixture, which bind the
  manifest's SHA-256, are re-derived with their own tools.

### Fixed

- `make build` removes `build/distributions` before it builds, so only this
  build's wheel and source archive are there to install or audit; `make
  bootstrap` installs the two measurement tools (coverage and uv) once into a
  throwaway target, so their wheels and registry metadata are in the uv cache
  for the offline child environments even when the environment was already
  complete and the cache had been cleared.

## [0.1.0] - 2026-12-08

### Changed

- The README carries the Buy Me a Coffee badge beside GitHub Sponsors and
  closes with the PROTOSCIENCE, ANULUM and Fortis Studio logos. The owner's
  brand marks are in `docs/assets/brand/` under
  `LicenseRef-Owner-Supplied-Emblem`, each pinned by SHA-256 in
  `tests/test_brand_marks.py`.
- The development and audit tools move to the versions of the group's other
  cores (pre-commit 4.7.0, ruff 0.17.6, mypy 2.4.1, pytest 9.2.0, coverage
  7.18.0, reuse 6.3.0, PyYAML 6.0.4, types-PyYAML 6.0.12.20261206 and
  cyclonedx-bom 9.0.2), with `uv.lock` regenerated; the code-scanning,
  Scorecard, artifact-upload and Go set-up actions and the reuse and typos
  hooks move to their newest releases, and the Scorecard workflow publishes
  its result.
- The XMP sidecar of the README artwork (`docs/assets/repo_header.xmp`)
  drops one subject entry and the source digests of the private master
  illustration and emblem; it keeps the title, the description, the
  remaining subjects, the image digest, the type and the format.
- The README artwork `docs/assets/repo_header.png` carries the house
  metadata set (title, author, description, copyright and licence, and a
  comment naming the collection and the repository) instead of the tool and
  provenance text it carried; the pixel data and every other chunk are
  unchanged, and the XMP sidecar `docs/assets/repo_header.xmp`, now admitted
  by the source inventory, records the new digest.
- The generated header figures (`docs/assets/repo_header_*.png`) carry the
  same house set instead of the plotting library's name;
  `docs/assets/generate_header.py` writes that set, drops the name and no
  longer writes `repo_header.png`, the owner's artwork.
- Add a guarded, pinned development environment and complete dependency locks;
  align Make, hooks and CI, generate a portable installed-environment SBOM and
  consume the exact built wheel in independent base and optional CAD profiles.
- Check both workflow YAML suffixes in the local hook and reject SBOM Git
  origins or commits that differ from the lock, even at the same version.
- Bind the required CI gate to all seven category results using strict JSON
  and the versioned workflow inventory; retain manual and scheduled category
  entry points while centralizing push and pull-request execution.
- Align both architecture views with the five declared capabilities,
  implemented data flow, optional CAD and current source-gate scope;
  distinguish analytic records from future driven-blanket computation.
- Reconcile source admission and strict typing/coverage across the existing
  device package, tooling, root test support and documentation artwork;
  reject unqualified new source through Make, commit hooks, CI and preflight.
- Measure CLI subprocesses without excluding main guards and exercise existing
  tooling CLIs in their dedicated tests. Preserve the stronger Ruff profile,
  package/kernel metadata and optional CAD boundary.
- Add an artwork output-directory option while retaining the original scenes
  and default asset location; pin generation dependencies as development tools.

- Studio portfolio descriptor schema ratified at version 1.1.0 after
  downstream review, before any consumer adoption (1.0.0 superseded
  unconsumed): canonical JSON Schema published in-repository with a strict
  unknown-field policy, explicit source repository, nullable lifecycle
  evidence pointer, nullable versioned control-intent reference, ratified
  capability item shape, and a machine-protection object (independent
  final-veto owner with availability `not_assessed`) replacing the former
  boolean flag.

### Added

- Installation and quick-start sections in the README; a test runs the
  example, compares its output with the README text, checks that every
  install command names the tag of the declared version and that the
  hash-locked install takes its tools from the bootstrap lock by hash and
  everything else from `uv.lock`.
- README badge block for the evidence this repository has earned: the CI,
  CodeQL, pre-commit, security-audit and docs workflows on `main`, the
  AGPL-3.0-or-later licence, the commercial licence route and GitHub
  Sponsors, bound by a contract test; unearned services stay forbidden.
- Diagnostic-plan depth: per-channel signal inventories, frame
  transformations with a fixed kind-admissibility table and connectivity
  rule, and a clock topology partitioning the physical clocks into rooted
  domains with a star of relations to the reference root. Envelope
  `scpn.reactor-diagnostic-plan-envelope.v1` bumped to `1.2.0`; the
  fixture is regenerated from the public surface and re-pinned. All new
  members are declarations: no observation, phase, mapping, or control
  authority is created.

- Local gate parity with the wider ecosystem: the pre-commit chain now
  also runs REUSE licensing compliance and a typographical checker
  (`_typos.toml` carries the deliberate reactor vocabulary), and adds
  the upstream YAML, TOML, large-file and private-key guards. Licensing
  and spelling were previously verified only in hosted CI, so a broken
  REUSE annotation — including the aggregate annotation that covers the
  binary header images — could reach a push before being caught.
- Generated repository header artwork: `docs/assets/generate_header.py`
  renders three deterministic 1280x640 images from the repository's own
  domain surface (the driven subcritical blanket used by the README, the
  strictly open k_eff interval, and the declared neutron economy); every
  image carries the repository's nuclear non-claim in its text panel.
- Modular hosted-workflow surface per the ecosystem workflow-modularity
  standard: `ci.yml` reduced to a coordinator with a stable fail-closed
  `gate` job, single-responsibility reusable workflows for static
  analysis/repository policy and for tests, a versioned machine-readable
  inventory (`.github/workflow-inventory.json`,
  `scpn.workflow-inventory.v1` `1.0.0`), and a fail-closed modularity
  guard (`tools/audit_workflows.py`) enforced locally (preflight gate,
  pre-commit hook) and in hosted CI. The duplicate documentation-links
  step was removed from the CI chain; `docs.yml` remains the single
  owner of documentation validation.

- Typed reference frames, clock synchronisation relations (synthetic
  bounds only; no correlation evidence claimed), and per-channel
  acquisition windows and element counts in the diagnostic model;
  hardened decoders (recursive exact-key, duplicate-member, and
  byte-canonical refusal in both codecs); envelope `1.1.0` adding
  `manifest_sha256` over the committed canonical `reactor-domain.json`
  (fixture regenerated; byte hash re-pinned in tests).

- Portable diagnostic-plan envelope
  (`src/scpn_fusion_fission_hybrid_core/plan_envelope.py`,
  `scpn.reactor-diagnostic-plan-envelope.v1` version `1.0.0`): a
  producer-owned, canonically serialised wrapper carrying project
  identity, exact owned configurations, capability and maturity,
  synthetic/review-only/non-actuating statements, both SPO registry
  pins, the inner plan's SHA-256, the producer revision, and fixed
  no-observation/no-control non-claims; strict parsers refuse unknown,
  duplicate, and non-finite members, and an immutable committed fixture
  exercises the exchange end to end.

- Diagnostic and clock semantics model
  (`src/scpn_fusion_fission_hybrid_core/observability.py`), the second
  implemented capability at `computational_prototype`: frozen clock,
  channel, deferral, and plan objects aligned fail-closed with the
  pinned SPO observability-profile catalogue (candidate applicability,
  carrier admissibility, exact class-fixed evidence vocabularies,
  clock-kind compatibility); a cited advisory blanket-sampling check;
  canonical serialisation with SHA-256 digests and strict NaN-rejecting
  round-trip parsing (design record
  `docs/adr/0003-diagnostic-clock-semantics.md`).

- Device configuration model (`src/scpn_fusion_fission_hybrid_core/`), the first implemented
  capability at `computational_prototype`: validated frozen parameter
  objects with device-specific invariants and documented, cited
  consistency estimates; canonical serialisation with SHA-256 digests
  and strict NaN-rejecting round-trip parsing; a data-only pin to the
  SPO reactor registry; and the reactor-domain validator branch
  enforcing populated capability inventories with the ADR 0002
  evidence-maturity ceiling rule (design record
  `docs/adr/0002-device-configuration-model.md`).

- Architecture-only repository scaffold: governance, security, licensing,
  REUSE metadata, contribution and support policies, and citation metadata.
- Machine-readable domain manifest `reactor-domain.json` binding the project
  to SCPN Phase Orchestrator reactor registry `1.0.0`
  (configuration `fusion_fission_hybrid`).
- Device-owned CONTROL adapter specification and threat model.
- Derived Studio portfolio descriptor (`not_federated`) and generated
  capability inventory (zero implemented capabilities).
- Validation tooling: domain-manifest validator, descriptor derivation and
  inventory generation with drift checks, and a fail-closed preflight
  orchestrator, each with statement- and branch-complete tests.
- Continuous-integration, code-scanning, security-audit, documentation,
  SBOM, pre-commit, and Scorecard workflow definitions (read-only
  permissions; no publication or deployment workflows).

### Fixed

- `requirements-dev.txt`, the compatibility list of the direct development
  requirements, names the versions of the `dev` dependency group again, and
  a test keeps the two equal; the threat model names the hash-locked
  toolchain and the hosted CI as they are.
- The strict dependency audit audits every locked dependency again: the
  export excludes the first-party kernel library, which is pinned to a
  commit of its own repository and audited there, as in the group's other
  cores. Every dependency the audit then reported moves to a release with
  the fixes: virtualenv 21.7.8 to 21.16.0 (CVE-2026-113717), with
  python-discovery 1.6.0 to 1.9.10, and filelock 3.32.5 to 4.3.3, for the
  hook runner and the audit cache; pillow 12.3.0 to 13.0.0 for the plots;
  and, for the CAD viewer, aiohttp 3.14.3 to 3.14.5, multidict 6.7.1 to
  7.2.1, yarl 1.24.5 to 1.25.1 and msgpack 1.2.2 to 1.2.4.
- Added the nullable `timing_uncertainty_s` channel member (always `null`;
  no event-relative candidate is applicable) so the diagnostic-plan
  channel shape matches the portfolio-uniform envelope 1.1.0 contract;
  fixture regenerated and re-pinned.
