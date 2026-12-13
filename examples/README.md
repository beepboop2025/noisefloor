# Examples

## Published correlation panel

`us_dollar_overnight_rates.json` is a ready-to-use spectral request built from
published data: the daily volume-weighted medians of SOFR, TGCR, BGCR, EFFR and
OBFR from the Federal Reserve Bank of New York, read through Seiche's public
rate API (`https://api.seiche.info/api/v2/rates`). It was retrieved on
2026-12-13T12:07:52Z and covers observations from 2026-05-26 to 2026-12-10, as
published and including any revisions; missing dates stay missing. It is the
`request` block of the
[LiquiLens workbench panel](https://liquilens.in/agents/correlation/examples/us-dollar-overnight-rates.json),
unchanged. Source: Federal Reserve Bank of New York. Seiche marks these series
as redistributable.

```sh
python examples/spectral_real_panel.py
noisefloor spectral examples/us_dollar_overnight_rates.json
python examples/spectral_real_panel.py --live
```

The first command assesses the committed panel without any network call and
prints the result with its provenance. `--live` reads the five series again
from `api.seiche.info` (`days=200`, one read every 3.5 seconds), maps them the
way the LiquiLens site builder does, writes
`us_dollar_overnight_rates_<retrieval date>.json` to the current directory (or
`--output-dir`) and assesses it. It never replaces an existing file. A read
that is not a complete, redistributable series stops the rebuild before
anything is written. Provenance stays in the printed summary and in this file
because NoiseFloor rejects unknown request fields. The result describes
correlation structure; it is not a rate forecast, a credit view or a trading
signal. See [methods and product fit](../docs/SPECTRAL_RISK.md).

The constructed product panels that used to ship here as
`spectral_products.py` are now synthetic test fixtures in `tests/conftest.py`.

## Synthetic market and headline examples

Every value, market, company and headline in `market.json`, `narrative.json`
and `demo.py` is **synthetic**. The fixtures describe fixed dates, so reruns do
not drift with the current clock. `rights: permitted` on their series describes
these synthetic fixtures, not permission for an external market-data feed.
`example.invalid` URLs are provenance placeholders and are never fetched.

Run from the repository checkout:

```sh
PYTHONPATH=. python3 examples/demo.py
```

The program prints an adapter result summary, market diagnostics and a narrative
queue as JSON. It makes no network calls or file writes. `market.json` and
`narrative.json` are also ready-to-use inputs for the Python, CLI and REST APIs.

The market example includes a persistent rate movement, a quote-count movement
with reduced sampling coverage, and a source with unknown usage rights. The
last case should remain `insufficient_visibility`. No result is a trading signal
or a claim of statistical significance.

The narrative example includes repeated wording from a declared syndication
family, a changed numerical claim, a denial, an unmapped entity, an event outside
the selected entity, and a future publication. Repetition does not establish
corroboration. Distinct quantities and denials must remain visible for review.

`agent_tools.py` exposes framework-neutral callbacks and their owned JSON input
schemas. Register a callback with the framework you already use; these examples
do not install an SDK, invoke a model, start a scheduler, or grant trading access.
