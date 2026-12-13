"""The published example panel assesses offline, and --live maps Seiche reads the same way."""
import copy
import json
from pathlib import Path

import pytest

from noisefloor import spectral

PANEL = Path(__file__).resolve().parents[1] / "examples" / "us_dollar_overnight_rates.json"
# Knowledge clocks recorded with the published panel; the newest one is the request's as_of.
KNOWN_AT = {"US.NYFED.SOFR_MEDIAN": "2026-12-11T13:55:27+00:00",
            "US.NYFED.TGCR_MEDIAN": "2026-12-11T13:55:27+00:00",
            "US.NYFED.BGCR_MEDIAN": "2026-12-11T13:55:27+00:00",
            "US.NYFED.EFFR_MEDIAN": "2026-12-11T14:55:50+00:00",
            "US.NYFED.OBFR_MEDIAN": "2026-12-11T14:55:50+00:00"}


def _example():
    from examples import spectral_real_panel
    return spectral_real_panel


def _seiche_reads():
    """Seiche-shaped series reads holding exactly the committed panel's observations."""
    reads = {}
    for item in json.loads(PANEL.read_text(encoding="utf-8"))["series"]:
        reads[item["id"]] = {
            "schema": "seiche.rates.series.v1", "status": "ok", "observation_unit": "%",
            "generated_at": "2026-12-13T12:07:52.613Z",
            "instrument": {"id": item["id"], "unit": "%", "redistribution_status": "allowed",
                           "label": item["id"].split(".")[-1].replace("_", " "),
                           "publisher": "Federal Reserve Bank of New York",
                           "attribution": "Source: Federal Reserve Bank of New York.",
                           "source_url": "https://markets.newyorkfed.org/static/docs/markets-api.html",
                           "knowledge_time": KNOWN_AT[item["id"]]},
            "provenance": [{"redistribution_status": "allowed"}],
            "observations": [[point["observed_at"][:10], point["value"]] for point in item["observations"]],
        }
    return reads


def test_committed_panel_is_published_data_that_assesses_offline():
    example = _example()
    request = json.loads(PANEL.read_text(encoding="utf-8"))
    assert set(request) == {"as_of", "series", "policy"}
    assert [item["id"] for item in request["series"]] == [instrument for instrument, _ in example.INSTRUMENTS]
    for item in request["series"]:
        assert item["source"] == {"id": "seiche:" + item["id"], "rights": "permitted",
                                  "url": example.SERIES_URL.format(instrument=item["id"], days=200)}
    report = spectral.assess(**request)
    assert report["status"] == "assessed"
    assert len(report["windows"]) == 2
    assert report["alignment"]["filled_points"] == 0
    assert report["execution_authority"] is False


def test_live_mapping_reproduces_the_committed_panel():
    example = _example()
    request, provenance = example.build_request(_seiche_reads())
    assert json.dumps(request, indent=2) + "\n" == PANEL.read_text(encoding="utf-8")
    assert provenance["retrieved_at"] == "2026-12-13T12:07:52+00:00"
    assert provenance["publishers"] == ["Federal Reserve Bank of New York"]
    assert provenance["attributions"] == ["Source: Federal Reserve Bank of New York."]
    assert provenance["observed"] == {"from": "2026-05-26", "through": "2026-12-10", "dates_in_every_series": 137}
    assert example.committed_provenance(request)["observed"] == {"from": "2026-05-26", "through": "2026-12-10"}


@pytest.mark.parametrize("change,message", [
    (lambda read: read["instrument"].update(redistribution_status="restricted"), "redistribution"),
    (lambda read: read["provenance"].append({"redistribution_status": "unknown"}), "provenance"),
    (lambda read: read.update(observation_unit="bp"), "percent"),
    (lambda read: read["observations"].insert(1, list(read["observations"][0])), "strictly increasing"),
    (lambda read: read["observations"][3].__setitem__(1, float("nan")), "malformed"),
    (lambda read: read.update(observations=read["observations"][:-10]), "older than the panel allows"),
])
def test_live_rebuild_refuses_reads_it_cannot_publish(change, message):
    example = _example()
    reads = copy.deepcopy(_seiche_reads())
    change(reads["US.NYFED.TGCR_MEDIAN"])
    with pytest.raises(example.BuildError, match=message):
        example.build_request(reads)


def test_live_writes_a_dated_panel_and_never_replaces_one(tmp_path, capsys):
    example = _example()
    reads, fetched, pauses = _seiche_reads(), [], []

    def fetch(url):
        fetched.append(url)
        return copy.deepcopy(reads[url.split("/")[-1].split("?")[0]])

    argv = ["--live", "--output-dir", str(tmp_path)]
    assert example.main(argv, fetch=fetch, pause=pauses.append) == 0
    written = tmp_path / "us_dollar_overnight_rates_2026-12-13.json"
    assert written.read_text(encoding="utf-8") == PANEL.read_text(encoding="utf-8")
    assert fetched == [example.SERIES_URL.format(instrument=instrument, days=200)
                       for instrument, _ in example.INSTRUMENTS]
    assert pauses == [example.PAUSE_SECONDS] * 4
    summary = json.loads(capsys.readouterr().out)
    assert summary["data_status"] == "published_observations"
    assert summary["assessment"]["status"] == "assessed"
    assert summary["execution_authority"] is False
    written.write_text("earlier panel", encoding="utf-8")
    assert example.main(argv, fetch=fetch, pause=pauses.append) == 1
    assert written.read_text(encoding="utf-8") == "earlier panel"
