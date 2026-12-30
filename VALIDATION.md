<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SCPN Fusion Fission Hybrid Core — VALIDATION
-->

# Validation

Every gate currently active in this repository, with its exact scope,
followed by the evidence record of each implemented capability.

## Local gates

After [bootstrap](docs/DEVELOPMENT.md), activate `.venv/qualified/bin/activate`
for the direct commands below; Make uses that environment explicitly.

| Gate | Command | Scope |
| --- | --- | --- |
| Toolchain identity | `make toolchain` | owned environment, exact Python and installed uv |
| Source admission | `python3 tools/validate_source_scope.py` | actual Git candidates, maintained roots, exact production/test ownership, strict native profiles |
| Lint | `ruff check .` | all maintained Python, including `conftest.py` and `docs/assets/` |
| Format | `ruff format --check .` | same scope |
| Docstrings | `pydoclint src tools fuzz tests docs/assets conftest.py` | every documented parameter agrees with its signature |
| Security rules | `bandit -q -c pyproject.toml -r src tools docs/assets` | every rule except the two that report each use of `subprocess` with a fixed argument vector; `fuzz/` is left to the security rules of ruff, because its repeatable random numbers protect nothing |
| Import contracts | `env PYTHONPATH=src lint-imports --no-cache --no-logo` | layers of the package, of its physics and of its geometry; no direct import of a CAD back-end or of a neighbouring repository |
| Declared dependencies | `deptry src` | every import is declared and every declared dependency is used |
| Typing | `mypy --strict` | zero errors; configured src/tools/fuzz/tests/root/artwork scope |
| Second type checker | `basedpyright --pythonpath .venv/qualified/bin/python` | zero errors on the same files |
| Tests + coverage | `pytest -q --cov --cov-branch --cov-fail-under=100` | 100 % statement and branch coverage of every configured production root and root conftest; CLI subprocesses included; random order, warnings as errors; the examples of the docstrings and of `docs/tutorials/` run with them |
| Runtime types | `pytest -q --typeguard-packages=scpn_fusion_fission_hybrid_core --typeguard-collection-check-strategy=ALL_ITEMS` | every annotation of the package holds in the tests |
| Domain manifest | `python3 tools/validate_reactor_domain.py reactor-domain.json` | schema, the project, configurations and registry release of this repository, capability inventory shape and ceiling rule, safety boundary |
| Studio descriptor | `python3 tools/derive_studio_descriptor.py --check` | committed descriptor byte-identical to a fresh derivation |
| Capability inventory | `python3 tools/generate_capability_inventory.py --check` | committed inventory byte-identical to a fresh generation |
| Public API | `python3 tools/check_api_changes.py` | no removed name, moved, removed or newly required parameter or changed default against `origin/main` (in CI the commit before the change) unless a `changed` or `removed` fragment names it |
| Licensing | `reuse lint` | REUSE 3.x compliance of the full tree |
| Workflow lint | `actionlint` | all files under `.github/workflows/` |
| Workflow modularity | `python3 tools/audit_workflows.py` | distributed workflow inventory: single ownership per job, coordinator/gate contract, action pinning, size ceilings |
| Documentation | `python3 tools/preflight.py --only docs` | UTF-8 readability and relative-link integrity of every Markdown file |
| Documentation site | `mkdocs build --strict --clean` | every page of `docs/` builds without a warning |
| Site links | `lychee --offline --include-fragments` | every internal link and anchor of the built site |
| Change fragments | `towncrier build --draft --version check` | every fragment in `changelog.d/` renders |
| Orchestrated | `python3 tools/preflight.py` | fail-closed run of all gates above |

`make accessibility` checks every built page against WCAG 2.2 AA with axe. It
needs Node.js and Chrome and is not part of the preflight; `docs.yml` runs it.

`make sbom` additionally generates the installed environment inventory, validates
its CycloneDX schema and compares every component/version with `uv.lock`. The
root has the installed project version. Filesystem paths and missing, extra or
duplicate components refuse before the workflow upload.

`make installed-consumers` separately consumes the exact built wheel in
independent base and CAD environments. It requires isolated execution,
matching installed wheel provenance, source/resource/README equality, the
immutable KERNELS origin and locked installed dependency versions. The base
profile exercises actual optional-backend refusal; the CAD profile produces
real B-rep and STEP evidence. Both exercise public analytic and geometry APIs.

### Dead-code review

`make dead-code` and the static-analysis workflow print the report of vulture
over `src/`, `tools/`, `fuzz/` and `docs/assets/`. It is read by a person: a finding is
wired, or kept with its reason, and nothing is removed automatically. The
review of 2026-12-27 decided on these findings:

| Finding | Decision |
| --- | --- |
| `DeviceConfiguration.consistency_report`, `DiagnosticPlan.consistency_report` | kept: public methods for the caller (ADR 0002), covered by the tests |
| `DeviceModelCAD.faceted_meshes` | kept: public field with the meshes that the facet evidence is computed from |
| `DeviceGeometry.vacuum_gap_cm` and the seven thicknesses of the zones behind it | kept: read by name through `ZONE_THICKNESS_FIELDS` and `GEOMETRY_FIELDS` |
| `DeviceGeometry.outer_radius_cm` | kept: public property for the caller, compared with the printed radius of the source in the tests |
| `FrameKind.MACHINE_CARTESIAN`, `SignalRole.AMPLITUDE`, `SignalRole.AUXILIARY` | kept: values a declared plan may carry, read from a record by value |

### Registry release of the domain manifest

`reactor-domain.json` names one release of the reactor registry of SCPN Phase
Orchestrator (SPO) by version and digest. Which release and which
configurations belong to this repository is fixed by review, as constants in
`tools/validate_reactor_domain.py`. The manifest, the release record and, with
`--map`, the portfolio map have to agree with these constants; none of them
can select another release. The check needs no network, no map and no installed
registry package, and it finds the record beside the tool, whatever folder it
is started from.

The record is `tools/data/spo-registry-release.json`:

| Property | Value |
| --- | --- |
| Release | `1.0.0`, SHA-256 `786d9542ce76c56dd7748fa948b17efed6c073525e527ce90e6d5e29a2d00090` over the bytes of the file |
| Content | the canonical registry record: 32 configurations, and four aliases, which are not configuration identifiers |
| Origin | <https://github.com/anulum/scpn-phase-orchestrator>, `src/scpn_phase_orchestrator/reactor_semantics/registry.py` at commit `e43be147c6c6210f10d27e38ffb9f7bb92a44178` |
| Licence | AGPL-3.0-or-later, same owner as this repository; ownership record beside the file |

The file is one line without a final newline, as the registry encodes the
record that it digests; hooks and editors leave its end alone.

| Finding | Meaning |
| --- | --- |
| `registry record:` | the record is absent, unreadable or has other bytes |
| `spo_registry: unrecognised pair` | version and digest together are no published release |
| `spo_registry: wrong receiver` | a published release that this repository does not use |
| `spo_registry.source_path:` | not the path of the registry in its repository |
| `project:`, `configurations:` | another project, or not exactly the assigned configurations in order; a name that the release does not contain is reported as well |
| `map:` | the portfolio map is absent, malformed or disagrees with the constants |

A new release is taken over in one reviewed change, after the owners of the
registry and of the portfolio map have agreed to it:

1. With the registry package importable, write the record from its public
   lookup:

   ```python
   import hashlib
   import json
   from pathlib import Path

   from scpn_phase_orchestrator.reactor_semantics import (
       resolve_reactor_registry_release,
   )

   version = "1.0.0"
   digest = "786d9542ce76c56dd7748fa948b17efed6c073525e527ce90e6d5e29a2d00090"
   release = resolve_reactor_registry_release(version, digest)
   record = json.dumps(
       release.to_record(),
       ensure_ascii=False,
       allow_nan=False,
       sort_keys=True,
       separators=(",", ":"),
   ).encode("utf-8")
   assert hashlib.sha256(record).hexdigest() == digest
   Path("tools/data/spo-registry-release.json").write_bytes(record)
   ```

2. Change the constants of the validator, the values in
   `tests/test_registry_release.py` and the pair in `reactor-domain.json`.
3. Renew what carries the digest of the manifest: the Studio descriptor and
   the capability inventory with `--write`, and the recorded plan envelopes.
4. Change every other place that names the release. `git grep` with the old
   digest finds them in the code, its tests and examples and the documents,
   this table included.

## Workflow gates

CI definitions are versioned here. Local validation checks source policy;
it does not prove a hosted run or branch-rule settings.

The hosted surface is modular: `ci.yml` is a coordinator that carries
trigger policy, seven category calls and one stable `gate` job. Its exact
required roster is `static-policy`, `tests`, `hooks`, `docs`, `audit`,
`codeql` and `inventory`. All must succeed: failure, cancellation and
unexpected skips fail the gate.

`tools/check_ci_results.py` consumes GitHub's complete `toJSON(needs)`
context through `NEEDS_JSON`. It rejects empty, missing, extra, duplicate or
malformed job identities rather than treating an empty iteration as success.
Job outputs cannot substitute for the job's actual result. Diagnostics do
not print supplied outputs.

Every workflow and job is owned in `.github/workflow-inventory.json`,
schema version `1.1.0`. The guard binds the gate's actual executable and
context to this same nonempty required roster. The two correctness workflows
expose only `workflow_call`; the five callable categories retain their manual
dispatch, and CodeQL and the dependency-policy lane retain their weekly
schedules. Push and pull-request work enters through the coordinator, avoiding
duplicate direct executions. Scorecard retains its standalone assessment.
`compatibility.yml` and `canary.yml` stand beside the gate as well: an
interpreter before its release, or a dependency released since the lock, may
fail without closing the required gate. Both run `make versions`, the first
from the committed lock and the second from a resolution of that run alone.

| Workflow | Purpose |
| --- | --- |
| `ci.yml` | coordinator and stable required gate |
| `reusable-static-policy.yml` | lint, format, security rules, import contracts, dependencies, typing, domain policy, workflow guard |
| `reusable-tests.yml` | tests with complete statement and branch coverage |
| `compatibility.yml` | tests of the package on Linux ARM64 and on the coming CPython |
| `canary.yml` | weekly tests of the package with the dependencies resolved to their lowest and newest versions |
| `fuzz.yml` | changed documents fed to the three public parsers for a minute, and for half an hour every week |
| `pre-commit.yml` | exact pre-commit parity |
| `codeql.yml` | Python code scanning |
| `security-audit.yml` | secrets, dependency, licence, and workflow policy |
| `docs.yml` | documentation site, links, accessibility and change fragments, no deployment |
| `sbom.yml` | reproducible dependency inventory, no release |
| `scorecard.yml` | read-only supply-chain analysis |
| `dependency-review.yml` | dependency changes of pull requests |

Manual category runs keep their existing workflow names. A manual run of
`ci.yml` exercises the complete required graph. These definitions do not
publish packages, deploy services or grant runtime/control admission.

## Maintained source admission

`make scope`, the normal source-admission pre-commit hook, both reusable CI
categories and the preflight plan run `tools/validate_source_scope.py`.
The CLI also accepts `--root PATH` for an actual candidate Git working tree.
Make runs admission before lint, typing or tests. A failing gate stays a
failure; missing Git, tools or files never imply successful validation.

`[tool.source_scope]` in `pyproject.toml` binds the actual `src/`,
`tools/`, `fuzz/` and `docs/assets/` production roots, singleton `conftest.py`,
test roots and each production module's dedicated tests. Existing flat test
names and multiple dedicated observability tests are retained. Test ownership
binds responsibility; execution, assertions and coverage are checked separately.

The same configuration supplies MyPy's strict file cohort, the pytest selection
with the examples of the docstrings and tutorials, and complete production coverage. Statement, branch and CLI subprocess
measurement has no main-guard exclusion. The existing stronger Ruff rule
groups, reasoned exceptions and complexity ceilings are bound by a canonical
configuration digest in `tools/source_profile.py`. Changing that profile
requires reviewing and qualifying its owning implementation together; a
tooling-only profile cannot replace it. The two exceptions of Bandit and the
roots of the dead-code report are bound there too. Ruff ignores no maintained
Python through Gitignore.

Actual tracked candidates and untracked source are inventoried independently
of repository/global Gitignore. Explicit untracked local environment, cache,
build, packaging and private-document exclusions never exempt a tracked copy.
The local `.envrc` bootstrap is excluded only while untracked; committing
it requires an admitted native script profile. Source aliases, invalid module
names, invalid syntax, nested repositories, new formats or language manifests
and source without its complete test ownership are refused. Existing PNG images
and the empty PEP 561 marker are legitimate assets, not code exclusions.

The original artwork generator uses development-only pinned NumPy and
Matplotlib. Its real headless CLI preserves the three original scenes:

```bash
.venv/bin/python docs/assets/generate_header.py --output-dir build/header-preview
```

Omitting `--output-dir` retains generation into `docs/assets/`. The
dedicated test renders and decodes all three distinct 1280x640 PNG images and checks
default/explicit-output equivalence without overwriting canonical assets.

## Execution and evidence boundaries

Use focused, serial tests for a local change; full suite and preflight
commands above are exhaustive qualification entry points, not an instruction
to run them on a shared workstation after each edit. Hosted checks must be
observed at the exact pushed revision before claiming hosted acceptance.
Local scoped qualification does not establish aggregate coverage,
independent scientific acceptance, installed-consumer or optional-CAD
qualification, or permission to publish.

## Device configuration model

Evidence record of the `device_configuration_model` capability
(`computational_prototype`; design record: `docs/adr/0002-device-configuration-model.md`).

What is exercised, all under the 100 % statement-and-branch coverage gate:

- Validated frozen parameter objects (`SubcriticalBlanket`,
  `NeutronSource`, `DeviceConfiguration`) rejecting non-finite values,
  non-positive extents, an unknown fertile class, and any multiplication
  factor outside the strictly subcritical interval `(0, 1)` — the hard
  invariant of a driven hybrid blanket — with every rejection branch
  tested.
- The subcritical multiplication `M = 1 / (1 - k_eff)` (cf. Bethe,
  Phys. Today 32 (1979) 44) as a documented derived quantity, with an
  advisory finding for `k_eff > 0.98` (inside the documented margin to
  criticality), reported and never clamped.
- Canonical serialisation (sorted keys, NaN/infinity rejected on both
  emit and parse), SHA-256 digest identity, and a strict round-trip
  parser that refuses unknown fields.
- A data-only pin equality check binding the model to the SPO reactor
  registry version and digest declared in `reactor-domain.json`.

Bounded claims — what is NOT claimed:

- No parameter set describes, approximates, or validates any real
  machine; every exercised parameter set is a synthetic test fixture.
- Nothing here is a nuclear-safety, criticality-safety, or licensing
  statement; the estimates are advisory bookkeeping checks, not
  neutronics, breeding, or energy-balance results; no benchmark,
  dataset, solver, controller, or experimental correlation exists in
  this repository.

## Diagnostic and clock semantics

Evidence record of the `diagnostic_clock_semantics` capability
(`computational_prototype`; design record: `docs/adr/0003-diagnostic-clock-semantics.md`).

What is exercised, all under the 100 % statement-and-branch coverage gate:

- The nullable `timing_uncertainty_s` member, declared `null` on every
  channel because no event-relative candidate is applicable here; a
  non-null value is refused. This keeps the channel shape identical across
  the portfolio under envelope 1.1.0.
- Validated frozen declaration objects (`ClockModel`,
  `DiagnosticChannelPlan`, `DeferredCandidate`, `DiagnosticPlan`)
  rejecting catalogue misalignment: inapplicable candidates,
  inadmissible carriers, evidence-vocabulary mismatches, incompatible
  clock kinds, and incomplete candidate coverage — every rejection
  branch is tested.
- A data-only pin (`ObservabilityBinding`) to the SPO
  observability-profile catalogue release `1.0.0`
  (`d70c0de696534e5a77066ef8420cf7ca17bc4d7321984b0ac83523dbc1dce609`),
  bound in turn to reactor registry `1.0.0`; a plan pinned to any other
  release is rejected.
- A reference plan mirroring canonical practice with synthetic
  declarations: a blanket thermal-response set and a neutron-flux
  monitor set (noncyclic against the source epoch), and the
  model-owned synthetic oscillator (simulation clock).
- A documented advisory check with its source stated in the code:
  sampling far above the second-scale delayed-neutron and thermal
  response of a subcritical blanket is flagged (Bethe 1979); findings
  are reported, never clamped.
- Canonical serialisation (sorted keys, NaN/infinity rejected on both
  emit and parse), SHA-256 digest identity, and a strict round-trip
  parser that refuses unknown fields.

Bounded claims — what is NOT claimed:

- No channel describes a real diagnostic, measurement, or facility;
  every plan is a synthetic declaration of HOW evidence slots would be
  bound, marked `synthetic=True` by hard invariant.
- No criticality instrumentation, nuclear-safety monitoring, or
  reactivity measurement capability is claimed or implied; independent
  nuclear-safety authority is unaffected by any declaration here.
- No SPO semantic-profile ingress is declared; the profile registry
  `ingress_state` for this device family remains `not_declared`, and
  no adapter, producer, or handoff exists in this repository.

### Portable plan envelope

The `diagnostic_clock_semantics` capability additionally exercises a
producer-owned portable envelope
(`src/scpn_fusion_fission_hybrid_core/plan_envelope.py`,
`scpn.reactor-diagnostic-plan-envelope.v1` version `1.0.0`): one
canonically serialised object carrying the exact project identity and
owned configurations, the capability and its maturity, the
synthetic/review-only/non-actuating statements, both SPO registry pins,
the SHA-256 digest of the inner canonical plan, the producer revision,
and fixed no-observation/no-control non-claims. The committed immutable
fixture (`tests/data/plan_envelope_fixture.json`, byte hash pinned in
the tests) is verified together with positive, tamper, wrong-project,
wrong-configuration, registry-drift, duplicate-member, and non-finite
rejection paths, all under the 100 % coverage gate. The envelope claims
nothing beyond the enveloped synthetic declaration.

### Typed frames, clock relations, and acquisition geometry

The deepened model adds typed reference frames (per-repository allowed
`FrameKind` subset; every noncyclic `coordinate_frame` binding must
reference a declared frame), clock synchronisation relations
(synthetic offset/uncertainty BOUNDS between declared non-simulation
clocks with an explicit method statement — no correlation evidence is
claimed and no clock is mapped to physical wall time), and per-channel
acquisition windows and element counts with device-cited advisory
scales. Both decoders are hardened per the SPO intake architecture:
recursive exact-key refusal in every nested entry, duplicate-member
refusal, and byte-canonical refusal (a document that is not exactly
canonical bytes is rejected). The envelope is `1.1.0`, adding
`manifest_sha256` — the SHA-256 of the committed canonical
`reactor-domain.json` — verified in tests against the committed file.
All declarations remain synthetic; nothing here observes or controls
anything.

### Signal inventories, frame transformations, and clock topology

The depth slice (envelope `1.2.0`; a `1.1.0` document is refused by the
`1.2.0` codec and vice versa — no defaults, no cross-version coercion;
`1.1.0` remains historical custody at the consumer) adds three typed
declaration surfaces, every branch under the 100 % statement-and-branch
gate:

- A per-channel **signal inventory** (`SignalDeclaration`: identifier,
  quantity, unit, role, description). Hard rules: non-empty, unique and
  sorted; exactly one `carrier`; no `timing_marker` (no
  event-relative candidate is applicable); numerical-only
  channels declare a single `phase`/`rad` carrier. Quantity and unit are
  declared tokens — no SI or UCUM validation is performed or claimed —
  and no declaration creates or overrides a candidate, carrier,
  observation, or phase: the candidate profile stays authoritative.
- **Frame transformations** (`FrameTransformation`) between declared
  frames: kind admissibility fixed by frame-kind pair (`flux_mapping`
  for machine↔flux, flux↔Boozer, field-line↔machine; `projection` for
  blanket↔machine; `rigid` for chamber↔beamline), `equilibrium_dependent`
  exactly for flux mappings, at most one transformation per frame pair,
  sorted by source then target, and — with two or more frames — a
  connected transformation graph. Methods are declarations;
  `evidence_claimed` is always `False`.
- A **clock topology** (`ClockDomain`, `ClockTopology`): every physical
  clock in exactly one domain, the simulation clock in none; a domain
  holding a facility clock is rooted there, otherwise at its shot-event
  epoch; every non-root member declares a relation to its root; every
  non-reference root declares a relation to the reference root (star);
  relations must not form a cycle. The reference plan declares one
  domain (`clk_facility` root, `clk_shot` member); multi-domain rules
  are exercised by test-constructed plans. Scopes are declarations;
  `mapping_state` stays `unmapped`.

## Level-0 device physics

Evidence record of the `level0_device_physics` capability
(`computational_prototype`; design record:
`docs/adr/0005-level0-device-physics.md`).

What is exercised, all under the 100 % statement-and-branch coverage gate:

- The four published figures of merit of a fusion-fission hybrid: the
  thermal power ratio (equation 1), the hybrid electrical efficiency
  (equation 2), the off-line and on-line capacity ratios (equations 6
  and 7), and the number of fission reactors supported (equation 4).
- Their agreement where the source states one: equation 7 against the
  form of equation 5, over a sweep of driver and blanket values. The
  agreement is asserted within a relative tolerance and not as an
  equality, because measurement over 6372 parameter points showed 317 of
  them disagreeing in the last places — the two forms group the same
  factors differently, and floating-point multiplication is not
  associative.
- Fail-closed refusal of every declared input outside its documented
  interval, each naming its field, both at the relation and at the
  declaration. Nothing is clamped. A conversion ratio of one or more is
  refused rather than reduced, because a fission reactor that needs no
  fissile makeup supports no hybrid.
- The record's two multiplications reported separately and derived from
  each other in neither direction: the declared blanket **energy**
  multiplication, and the **neutron** multiplication `1 / (1 - k_eff)`
  the configuration's own blanket computes. A test moves one and shows
  the other stand still.
- Canonical serialisation with a SHA-256 digest, its idempotence under
  re-canonicalisation, and its movement under a changed configuration.

Anchors — six numbers ORNL/PPA-79/3 prints, each recovered **from a
built record or a built relation** rather than stored beside one:

| Printed | Where | Recovered |
| --- | --- | --- |
| `1.33` | denominator of equation 17 | exactly, as the same IEEE double |
| `R_o = 68` | equation 19 | 68.15 |
| `Q' ~ 1.4` for electrical self-sufficiency | page 26 | 1.396 |
| thorium supports 3–5× the uranium blankets | page 10, first noteworthy point | 4.70 fresh, 4.03 exposed |
| a larger blanket multiplication reaches its ceiling at a lower `Q'` | page 10, second noteworthy point | asserted as the identity `Q'B/(1+Q'B)` |
| ~3 % fissile buildup roughly halves the reactor number | page 10, third noteworthy point | 2.08 uranium, 2.42 thorium |

The filed copy is a scan whose OCR text layer mangles digits — it renders
the 17.0 of Table 1 as `]7.0` and the 5 of Table C4 as `J`. Every value
above was read off the rendered page image instead.

No parameter set describes any real machine, and nothing in the record
is a criticality-safety, nuclear-safety, licensing, safeguards or
proliferation-resistance statement.

## Device 3D model

Evidence record of the `device_3d_model` capability
(`computational_prototype`; design record:
`docs/adr/0006-device-3d-and-cad-models.md`).
Consumer contract, written from this repository's own code:
`docs/DEVICE_3D_MODEL_CONTRACT.md`.

What is exercised, all under the 100 % statement-and-branch coverage gate:

- Eight bodies in a fixed order — the plasma column and one per material
  zone of the radial build — each a cylinder or an annular tube about `z`
  from the shared kernel library.
- **The anchor, twice over.** Table C1 of the filed report prints both the
  zone thicknesses and the outer radii they produce. The geometry is
  declared from the thicknesses alone, so all eight printed outer radii
  are computed; every one comes back as the same IEEE double, asserted as
  an equality with no tolerance. The stronger form of the same check reads
  the outermost vertex of each built body back out and recovers the same
  eight radii from the tessellation itself.
- The vacuum zone carrying no body, and the first annulus therefore
  beginning at the outer edge of that gap rather than at the plasma edge.
- The tessellation losing exactly the inscribed polygon and nothing else:
  the column volume over its closed form is `(n / 2 pi) sin(2 pi / n)` at
  8, 64 and 256 segments, and the seven annuli together tile the space
  between the gap and the outer radius to the same ratio.
- A geometric fact the first version of its test got backwards: a thinner
  zone further out can enclose more than a thicker one further in. The
  printed reflector is 40 cm against the salt's 42 and encloses about
  18 % more, because an annulus grows as `r_out^2 - r_in^2`.
- Fail-closed refusal of every non-positive or non-finite field and of an
  invalid segment count, each naming its field; a parser that refuses a
  missing, unknown or mistyped field, booleans included.
- The body set and its order validated on the container as well as in the
  builder.
- Canonical serialisation with a SHA-256 digest that moves with the
  geometry, the segment count and the configuration.

## Device CAD model

Evidence record of the `device_cad_model` capability
(`computational_prototype`; design record:
`docs/adr/0006-device-3d-and-cad-models.md`).

What is exercised, all under the 100 % statement-and-branch coverage gate:

- The same eight bodies as exact B-rep solids through the shared library's
  `cad` group, each checked fail-closed by the library's evidence kernel
  against its analytic closed forms and against its tier-G1 twin, and
  exported as normalised STEP bytes with a digest.
- **Which deflection binds, measured for this family rather than copied.**
  At the declared 1e-4 m and 0.02 rad the angular criterion binds: the
  eight bodies span radii from one metre to two and a third and every
  deficit agrees to about seven significant figures.
- A coarser angular deflection of 0.1 rad is **refused**, and not on the
  deficit bound but on the comparison against the tier-G1 reference,
  naming the coolant channel — a five-millimetre annulus at a radius of a
  metre and a half is what a coarse mesher breaks first.
- A finer linear deflection of 1e-5 m is accepted but **narrows** the
  margin, from about five times to about one and a half: it does improve
  the faceting here, unlike in the tokamak family, but not as fast as it
  tightens the bound `2 d / r`. Finer is not safer, and that is asserted.
- Every body inside its declared bound, the narrowest margin at the
  outermost body and still more than four times.
- Fail-closed refusal of a manifest of the wrong schema or body count and
  of bodies out of order, on the container itself.
- STEP bytes present, their digest matching them, and two different builds
  producing different bytes.
- Canonical serialisation with a SHA-256 digest, and the model bound to
  the configuration and geometry digests it was built from.

Determinism of the STEP bytes is claimed within one pinned back-end
environment only, never across back-end versions. No body carries the
material it is named for, nothing here is a nuclear-safety,
criticality-safety or licensing statement, and no value describes any
real machine.
