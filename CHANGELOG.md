# Changelog

## 0.4.5 (2026-12-15)

- Replace the six synthetic product panels in `examples/spectral_products.py`
  with one published panel, `examples/us_dollar_overnight_rates.json`: the
  SOFR, TGCR, BGCR, EFFR and OBFR medians from the Federal Reserve Bank of New
  York, read through Seiche. `examples/spectral_real_panel.py` assesses it
  offline; `--live` rebuilds it into a dated file. The synthetic generator is
  now a test fixture in `tests/conftest.py`. The `noisefloor` package is
  unchanged.
- The README now says the correlation workbench reads its public panel live,
  or its dated copy if the live read fails.

## 0.4.4 (2026-11-23)

- Clean the advertised MCP surface that directory scanners grade without
  reading code. Each tool description now describes only that tool, and the
  server instructions describe the tools by role, never by name. The phrase
  about provider sign-in no longer uses a credential trigger word, the
  forecast coverage note says "adjustment", and three descriptions are back
  under 1,000 characters. Em and en dashes are gone from tool metadata, the
  server title and the registry title.
- Add `tests/test_metadata_hygiene.py`, a gate that fails on another tool's
  name in a tool's metadata, any tool name in the instructions or prompt
  descriptions, credential or personal-data trigger words, model-directed
  imperatives, invisible characters, URLs in tool metadata, an explicit
  `openWorldHint=true`, descriptions of 1,000 characters or more,
  secret-shaped parameters, unbounded free-text parameters and em or en
  dashes.
- Tool names, parameter names, defaults, validation bounds, calculations and
  results are unchanged. Every statistical limit is kept: change statistics
  are descriptive, not e-values or failure probabilities, and no tool gives
  trading advice.

## 0.4.3 (2026-10-18)

- Describe the existing results of all ten tools with typed output schemas,
  including short-history, partial, null and source-rights states. MCP discovery
  and capabilities share the same contract; REST documents successful results
  separately from existing error payloads.
- Preserve caller-named A/B arms, including a valid arm named `error`, and the
  existing structured MCP error object. Calculations, input validation, tool
  names and returned tool payloads are unchanged.
- Validate schemas and actual branch results with a development-only JSON
  Schema validator. Runtime dependencies remain empty. Package publication and
  any hosted deployment require separate verification.

## 0.4.2 (2026-10-18)

- Explain when to choose each of the ten MCP tools, required history, defaults,
  numerical units, result fields, error cases and statistical limits.
- Describe every input property, including nested source, clock and policy
  metadata, across MCP, capability discovery and REST/OpenAPI schemas.
- Preserve tool names, accepted inputs, validation bounds, calculations and
  transport behavior. No source permissions or inference guarantees expand.
- Package publication, hosted-service promotion and third-party marketplace
  evaluations remain separate release and verification steps.

## 0.4.1 (2026-10-18)

- Make the first PyPI workflow self-contained after installation, with synthetic
  narrative triage inputs and matching Python, CLI and local HTTP examples.
- Add task-based links to Financial Evidence, Seiche, LiquiLens, Undertow and
  Palimpsest, plus actionable package metadata and absolute documentation links.
- Keep existing runtime behavior and zero runtime dependencies. This package
  release does not promote the hosted service or expand source permissions.

## 0.4.0 (2026-10-09)

- Add source-gated correlation spectra, iid Marchenko-Pastur reference edges,
  concentration/effective rank, an experimental in-band shrinkage candidate and
  rolling diagnostics. No finite-sample significance or trading claim.
- Add a seeded real-symmetric Brownian matrix simulator for synthetic eigenvalue
  repulsion experiments, expressly separate from market/covariance evidence.
- Expose both through Python, CLI, REST, MCP and capability/OpenAPI discovery.
- Reuse market source/clock gates and existing offline product adapters. Add
  exact interval alignment, missing-panel blockers and constant-series checks.
- Document LiquiLens, Seiche, Undertow, Riptide, Palimpsest and trading-agent
  applications with executable synthetic examples. Native deployment and
  empirical validation remain separate steps.

## 0.3.1

- Update the pinned PyPI publisher to support Core Metadata 2.5 from current
  package builds. Metadata validation and trusted publishing remain enabled.
- This is the first published release of the 0.3 feature set. The immutable
  0.3.0 tag remains recorded; its upload failed before any PyPI publication.

## 0.3.0

### New

- Source-aware market attention assessments: observation/availability clocks,
  freshness, missingness, price-to-return transformation, measurement coverage,
  correlated-movement diagnostics and configurable review priorities.
- Narrative triage retaining original events, source families, changed quantities,
  denials, potential conflicts and deferred items.
- Offline adapters and Financial Evidence integration without its SDK dependency.
- Shared Python/CLI/REST/MCP contracts, capabilities/OpenAPI and structured results.

### Statistical corrections and migration

0.2 made general claims its implementation did not support. Upgrade before
relying on its outputs for market research.

- `change.scan()['evidence']` remains a raw-statistic compatibility alias, **not
  an e-value**. Universal sequential false-alarm claims have been removed.
- `multiple.select` defaults to `valid_evalues=False`, with no selected findings.
  Explicit opt-in requires independently justified e-values. Never opt in for raw
  change statistics. Single-family e-BH is not a repeated-monitoring guarantee.
- `forecast.score` evaluates exactly the forecasts issued on historical prefixes
  and publishes all evaluation records/misses. Coverage is empirical.
- `coverage.check` rejects mismatched arrays, recognizes constant-history jumps,
  and does not treat weak correlation as proof of a real move.
- Finite values, true integer Bernoulli counts, denominators and parameters are
  validated without silent coercion. Statistical assumptions are explicit.
- HTTP accepts declared routes only. Malformed requests, duplicate JSON keys,
  nonfinite values, unknown fields and oversized inputs are rejected.

The six existing MCP tool names remain; their validity contracts are more
restrictive where necessary for correctness. New market/narrative tools support
research attention, not broker execution, feed licensing or alpha certification.
Package publication, host deployment and adoption require separate evidence.
