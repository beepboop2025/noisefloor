#!/usr/bin/env python3
"""Assess a published correlation panel: five US dollar overnight reference rates.

us_dollar_overnight_rates.json holds the daily volume-weighted medians of SOFR,
TGCR, BGCR, EFFR and OBFR published by the Federal Reserve Bank of New York,
read through Seiche's public rate API on 2026-12-13T12:07:52Z (observations
2026-05-26 to 2026-12-10). It is the request block of the LiquiLens workbench
panel https://liquilens.in/agents/correlation/examples/us-dollar-overnight-rates.json.
Source: Federal Reserve Bank of New York.

  python examples/spectral_real_panel.py
      assess the committed panel; nothing is fetched or written
  python examples/spectral_real_panel.py --live [--output-dir DIR]
      read the five series again from api.seiche.info (days=200, one paced read
      per series), write us_dollar_overnight_rates_<retrieval date>.json and
      assess it; an existing file is never replaced

--live maps each read the way the LiquiLens site builder does
(scripts/build_correlation_examples.py in liquilens-site). A read that is not a
complete, redistributable series stops the rebuild before anything is written.
Dates are kept as published; nothing is filled or interpolated. Provenance is
printed with the result, not added to the request: NoiseFloor rejects unknown
request fields. The result describes correlation structure only. It does not
forecast rates or authorize credit or trading decisions.
"""
import argparse
import json
import math
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from noisefloor import __version__, spectral

PANEL = Path(__file__).resolve().with_name("us_dollar_overnight_rates.json")
STEM = "us_dollar_overnight_rates"
SERIES_URL = "https://api.seiche.info/api/v2/rates/series/{instrument}?days={days}"
CATALOG_URL = "https://api.seiche.info/api/v2/rates"
DAYS = 200
# Secured repo rates first, then unsecured rates; each is the published volume-weighted median.
INSTRUMENTS = (
    ("US.NYFED.SOFR_MEDIAN", "SOFR"),
    ("US.NYFED.TGCR_MEDIAN", "TGCR"),
    ("US.NYFED.BGCR_MEDIAN", "BGCR"),
    ("US.NYFED.EFFR_MEDIAN", "EFFR"),
    ("US.NYFED.OBFR_MEDIAN", "OBFR"),
)
# Two non-overlapping windows over the common contiguous suffix of observation dates.
POLICY = {"window_points": 50, "step_points": 50, "max_windows": 2}
# Business-day series: a weekend plus a market holiday is the longest regular gap.
MAX_GAP_SECONDS = 5 * 86400
MAX_AGE_SECONDS = 5 * 86400
PAUSE_SECONDS = 3.5
MAX_BYTES = 2 * 1024 * 1024
USER_AGENT = f"noisefloor-example/{__version__} (+https://github.com/beepboop2025/noisefloor)"
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
STAMP = re.compile(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.(\d{1,6}))?(Z|[+-]\d{2}:\d{2})")
# What the committed panel cannot carry in its request.
COMMITTED = {
    "publishers": ["Federal Reserve Bank of New York"],
    "attributions": ["Source: Federal Reserve Bank of New York."],
    "publisher_documentation": "https://markets.newyorkfed.org/static/docs/markets-api.html",
    "read_through": CATALOG_URL,
    "retrieved_at": "2026-12-13T12:07:52+00:00",
    "redistribution": "allowed",
    "panel_record": "https://liquilens.in/agents/correlation/examples/us-dollar-overnight-rates.json",
}
BOUNDARY = ("Research context only. NoiseFloor describes the panel's correlation structure; "
            "it does not forecast rates or authorize credit or trading decisions.")


class BuildError(RuntimeError):
    """A read that cannot become a complete, redistributable panel."""


def fetch_json(url):
    """One read; after a 429 it waits as asked (at most two minutes) and tries once more."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    for attempt in (1, 2):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                body = response.read(MAX_BYTES + 1)
        except urllib.error.HTTPError as error:
            code, retry_after = error.code, error.headers.get("Retry-After", "30")
            error.close()
            if code == 429 and attempt == 1:
                try:
                    wait = int(retry_after)
                except ValueError:
                    wait = 30
                time.sleep(min(max(wait, PAUSE_SECONDS), 120))
                continue
            raise BuildError(f"{url} answered HTTP {code}") from None
        if len(body) > MAX_BYTES:
            raise BuildError(f"{url} returned more than {MAX_BYTES} bytes")
        return json.loads(body)
    raise BuildError(f"{url} did not answer")


def validate(capture, instrument):
    """Refuse anything but a complete, redistributable series read for the expected instrument."""
    if not isinstance(capture, dict) or not isinstance(capture.get("instrument") or {}, dict):
        raise BuildError(f"{instrument}: the read is not a series object")
    meta = capture.get("instrument") or {}
    if capture.get("schema") != "seiche.rates.series.v1" or capture.get("status") != "ok":
        raise BuildError(f"{instrument}: not a complete seiche.rates.series.v1 read")
    if meta.get("id") != instrument:
        raise BuildError(f"{instrument}: the read names {meta.get('id')!r}")
    if meta.get("redistribution_status") != "allowed":
        raise BuildError(f"{instrument}: redistribution is {meta.get('redistribution_status')!r}, not allowed")
    provenance = capture.get("provenance")
    if (not isinstance(provenance, list) or not provenance
            or any(not isinstance(p, dict) or p.get("redistribution_status") != "allowed" for p in provenance)):
        raise BuildError(f"{instrument}: a provenance entry is not marked redistributable")
    if capture.get("observation_unit") != "%" or meta.get("unit") != "%":
        raise BuildError(f"{instrument}: expected percent observations")
    for key in ("publisher", "attribution", "source_url", "label", "knowledge_time"):
        if not isinstance(meta.get(key), str) or not meta[key]:
            raise BuildError(f"{instrument}: the read has no {key}")
    if not isinstance(capture.get("generated_at"), str):
        raise BuildError(f"{instrument}: the read has no generated_at")
    rows = capture.get("observations")
    if not isinstance(rows, list) or not rows:
        raise BuildError(f"{instrument}: no observations")
    previous = ""
    for row in rows:
        if (not isinstance(row, list) or len(row) != 2 or not isinstance(row[0], str) or not DATE.fullmatch(row[0])
                or isinstance(row[1], bool) or not isinstance(row[1], (int, float)) or not math.isfinite(row[1])):
            raise BuildError(f"{instrument}: malformed observation {row!r}")
        if row[0] <= previous:
            raise BuildError(f"{instrument}: observation dates are not strictly increasing at {row[0]}")
        previous = row[0]


def utc(value):
    match = STAMP.fullmatch(value) if isinstance(value, str) else None
    if not match:
        raise BuildError(f"{value!r} is not an ISO timestamp with a time zone")
    fraction = "." + match[2].ljust(6, "0") if match[2] else ""
    zone = "+00:00" if match[3] == "Z" else match[3]
    return datetime.fromisoformat(match[1] + fraction + zone).astimezone(timezone.utc)


def stamp(value):
    return value.astimezone(timezone.utc).isoformat(timespec="seconds")


def observed_at(day):
    return f"{day}T00:00:00+00:00"


def contiguous_common_dates(date_sets):
    """The newest run of dates that every series published, unbroken by a date only some published."""
    common = set.intersection(*date_sets)
    suffix = []
    for day in sorted(set.union(*date_sets), reverse=True):
        if day not in common:
            break
        suffix.append(day)
    return suffix[::-1]


def read_series(fetch=None, pause=None):
    """Read every series first, one paced request at a time. Nothing is written here."""
    fetch, pause = fetch or fetch_json, pause or time.sleep
    reads = {}
    for index, (instrument, _short) in enumerate(INSTRUMENTS):
        if index:
            pause(PAUSE_SECONDS)
        body = fetch(SERIES_URL.format(instrument=instrument, days=DAYS))
        validate(body, instrument)
        reads[instrument] = body
    return reads


def build_request(reads):
    """Map validated reads to one NoiseFloor request and its provenance, as the site builder does."""
    for instrument, _short in INSTRUMENTS:
        validate(reads.get(instrument), instrument)
    # The assessment clock is when the newest of these observations was known to Seiche.
    as_of = max(utc(reads[instrument]["instrument"]["knowledge_time"]) for instrument, _ in INSTRUMENTS)
    retrieved = max(utc(reads[instrument]["generated_at"]) for instrument, _ in INSTRUMENTS)
    date_sets, request_series, series = [], [], []
    for instrument, short in INSTRUMENTS:
        body = reads[instrument]
        meta, rows = body["instrument"], body["observations"]
        if (as_of - utc(observed_at(rows[-1][0]))).total_seconds() > MAX_AGE_SECONDS:
            raise BuildError(f"{instrument}: the latest observation {rows[-1][0]} is older than the panel allows")
        date_sets.append({day for day, _value in rows})
        series_url = SERIES_URL.format(instrument=instrument, days=DAYS)
        request_series.append({
            "id": instrument,
            "kind": "rate",
            "unit": "percent",
            "group": "usd-overnight-funding",
            "source": {"id": f"seiche:{instrument}", "url": series_url, "rights": "permitted"},
            "max_age_seconds": MAX_AGE_SECONDS,
            "max_gap_seconds": MAX_GAP_SECONDS,
            "observations": [{"observed_at": observed_at(day), "value": value} for day, value in rows],
        })
        series.append({
            "id": instrument, "short_name": short, "label": meta["label"],
            "publisher": meta["publisher"], "attribution": meta["attribution"],
            "source_url": meta["source_url"], "seiche_url": series_url,
            "redistribution": meta["redistribution_status"],
            "first_observation": rows[0][0], "last_observation": rows[-1][0], "observations": len(rows),
            "latest_published_at": meta.get("published_at"), "latest_known_at": meta["knowledge_time"],
            "revised_points_in_window": (body.get("revisions") or {}).get("revised_points_in_window"),
        })
    aligned = len(contiguous_common_dates(date_sets)) - 1
    needed = POLICY["window_points"] + POLICY["step_points"] * (POLICY["max_windows"] - 1)
    if aligned < needed:
        raise BuildError(f"only {aligned} contiguous common intervals; the policy needs {needed}")
    provenance = {
        "publishers": sorted({item["publisher"] for item in series}),
        "attributions": sorted({item["attribution"] for item in series}),
        "read_through": CATALOG_URL,
        "retrieved_at": stamp(retrieved),
        "redistribution": "allowed",
        "observed": {"from": min(item["first_observation"] for item in series),
                     "through": max(item["last_observation"] for item in series),
                     "dates_in_every_series": len(set.intersection(*date_sets))},
        "series": series,
    }
    return {"as_of": stamp(as_of), "series": request_series, "policy": dict(POLICY)}, provenance


def committed_provenance(request):
    days = [point["observed_at"][:10] for item in request["series"] for point in item["observations"]]
    return {**COMMITTED, "observed": {"from": min(days), "through": max(days)}}


def write_dated(request, retrieved_at, directory):
    """Write the rebuilt request beside, never over, an earlier panel."""
    path = Path(directory) / f"{STEM}_{retrieved_at[:10]}.json"
    text = json.dumps(request, indent=2) + "\n"
    with path.open("x", encoding="utf-8") as stream:
        stream.write(text)
    return path


def summarize(request, provenance, panel):
    report = spectral.assess(**request)
    latest = report["latest"] or {}
    return {
        "data_status": "published_observations",
        "panel": str(panel),
        "provenance": provenance,
        "assessment": {
            "status": report["status"],
            "reasons": report["reasons"],
            "aligned_points": report["alignment"]["aligned_points"],
            "windows": [{"start": window["window_start"], "end": window["window_end"], "status": window["status"]}
                        for window in report["windows"]],
            "leading_variance_share": latest.get("leading_variance_share"),
            "effective_rank": latest.get("effective_rank"),
            "reference_outliers": (latest.get("reference") or {}).get("above_upper_count"),
            "dynamics": report["dynamics"],
        },
        "execution_authority": report["execution_authority"],
        "boundary": BOUNDARY,
    }


def main(argv=None, *, fetch=None, pause=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    parser.add_argument("--live", action="store_true",
                        help="rebuild the panel from api.seiche.info and write a dated copy")
    parser.add_argument("--output-dir", type=Path,
                        help="where --live writes the dated panel (default: the current directory)")
    args = parser.parse_args(argv)
    if args.output_dir is not None and not args.live:
        parser.error("--output-dir applies only with --live")
    if args.live:
        try:
            request, provenance = build_request(read_series(fetch, pause))
            panel = write_dated(request, provenance["retrieved_at"], args.output_dir or Path.cwd())
        except (BuildError, OSError, ValueError) as error:
            print(f"spectral_real_panel: {error}", file=sys.stderr)
            return 1
    else:
        panel = PANEL
        request = json.loads(PANEL.read_text(encoding="utf-8"))
        provenance = committed_provenance(request)
    summary = summarize(request, provenance, panel)
    print(json.dumps(summary, indent=2))
    return 0 if summary["assessment"]["status"] == "assessed" else 2


if __name__ == "__main__":
    raise SystemExit(main())
