"""The page must show the same numbers as the report."""

import json

import pytest

from leadfunnel.report import collect
from leadfunnel.site import write_site


@pytest.fixture(scope="module")
def page(real, tmp_path_factory):
    cfg, con, _ = real
    r = collect(con, cfg)
    file = tmp_path_factory.mktemp("site") / "index.html"
    write_site(con, cfg, r, file)
    html = file.read_text(encoding="utf-8")
    line = next(x for x in html.splitlines() if x.startswith("const D = "))
    return html, json.loads(line.removeprefix("const D = ").removesuffix(";")), r


def test_dots_add_up_to_the_report(page):
    _, d, r = page
    funnel = r["funnel"].iloc[0]
    assert len(d["leads"]) == funnel.leads
    assert sum(x[2] >= 0 for x in d["leads"]) == funnel.won
    assert sum(x[3] >= 0 for x in d["leads"]) == funnel.sold
    assert sum(max(0, x[3]) for x in d["leads"]) == pytest.approx(funnel.revenue)
    for row in r["by_source"].itertuples():
        mine = [x for x in d["leads"] if d["sources"][x[1]] == row.source]
        assert (len(mine), sum(x[2] >= 0 for x in mine)) == (row.leads, row.won)


def test_removing_the_top_seller_matches_the_report(page):
    _, d, r = page
    top = max(d["leads"], key=lambda x: x[3])
    source = d["sources"][top[1]]
    mine = [x for x in d["leads"] if x[1] == top[1]]
    expected = r["source_without_top_seller"].set_index("source").loc[source, "without_top_seller"]
    assert (sum(max(0, x[3]) for x in mine) - top[3]) / len(mine) == pytest.approx(expected, abs=0.01)


def test_page_works_offline(page):
    html, d, r = page
    assert len(d["weeks"]) == len(r["weekly_alerts"])
    assert "<script src" not in html and "<link" not in html
    assert html.count("</script>") == 1
