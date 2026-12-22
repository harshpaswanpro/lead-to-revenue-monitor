"""Run the real command and check what it leaves behind."""

import json
import shutil

import openpyxl
import pytest

from leadfunnel.cli import main

from .conftest import ROOT


@pytest.fixture(scope="module")
def project(tmp_path_factory):
    folder = tmp_path_factory.mktemp("project")
    shutil.copy(ROOT / "config.yml", folder)
    shutil.copytree(ROOT / "data", folder / "data")
    assert main(["run", "--config", str(folder / "config.yml")]) == 0
    return folder


def test_every_output_is_written(project):
    out = project / "results"
    for name in ("report.md", "lead_funnel_report.xlsx", "run_manifest.json", "quarantine.csv",
                 "weekly_alert.png", "conversion_by_source.png", "tables/by_source.csv"):
        assert (out / name).stat().st_size > 0
    manifest = json.loads((out / "run_manifest.json").read_text(encoding="utf-8"))
    assert manifest["weeks_flagged"] == 2
    assert len(manifest["inputs"]["leads"]["sha256"]) == 64


def test_workbook_uses_live_formulas(project):
    wb = openpyxl.load_workbook(project / "results" / "lead_funnel_report.xlsx")
    assert wb["Summary"]["B6"].value == "=B5/B4"
    assert wb["By source"]["B4"].value.startswith("=COUNTIFS(")
    assert wb["Leads"].max_row == 5999


def test_scheduler_exit_codes(project):
    config = str(project / "config.yml")
    assert main(["run", "--config", config, "--fail-on-alert"]) == 2
    assert main(["run", "--config", str(project / "nope.yml")]) == 1


def test_dashboard_runs_without_errors():
    testing = pytest.importorskip("streamlit.testing.v1")
    app = testing.AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    assert not app.exception
    assert app.metric[0].value == "5,998"
    app.multiselect[0].set_value(["email"]).run()
    assert not app.exception
    assert app.metric[0].value == "347"
