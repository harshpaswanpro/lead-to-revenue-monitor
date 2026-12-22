"""Command line: `leadfunnel run` and `leadfunnel backtest`."""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import sys
from datetime import UTC, datetime

from . import __version__, charts
from .backtest import backtest
from .config import Config, ConfigError, load_config
from .pipeline import DataError, build
from .report import collect, weekly_report
from .site import write_site
from .workbook import write_workbook

log = logging.getLogger("leadfunnel")


def _manifest(cfg: Config, checks, alerts: int) -> dict:
    """What went in and what came out, so any number can be traced to its input files."""
    return {
        "version": __version__,
        "run_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "inputs": {n: {"file": cfg.path(n).name, "sha256": hashlib.sha256(cfg.path(n).read_bytes()).hexdigest()}
                   for n in ("leads", "deals", "orders")},
        "windows": {k: str(v) for k, v in cfg.windows.items()},
        "checks": [c.as_dict() for c in checks],
        "weeks_flagged": alerts,
    }


def run(cfg: Config) -> int:
    """Write every output and return how many weeks were flagged low."""
    con, checks = build(cfg)
    r = collect(con, cfg)
    out = cfg.path("output")
    (out / "tables").mkdir(parents=True, exist_ok=True)
    for name, df in r.items():
        df.to_csv(out / "tables" / f"{name}.csv", index=False, float_format="%.6g")
    con.execute("select * from quarantine").df().to_csv(out / "quarantine.csv", index=False)

    charts.by_source(r["by_source"], out / "conversion_by_source.png")
    charts.weekly(r["weekly_alerts"], out / "weekly_alert.png")
    charts.top_seller(r["source_without_top_seller"], out / "revenue_per_lead.png")
    if "latest_change" in r:
        charts.change(r["latest_change"], "What changed in the latest month", out / "latest_change.png")
    write_workbook(con, cfg, checks, r, out / "lead_funnel_report.xlsx")
    write_site(con, cfg, r, cfg.path("site"))
    (out / "report.md").write_text(weekly_report(r, checks), encoding="utf-8")

    low = int((r["weekly_alerts"]["status"] == "low").sum())
    (out / "run_manifest.json").write_text(json.dumps(_manifest(cfg, checks, low), indent=2), encoding="utf-8")
    log.info("wrote %s (%s weeks flagged low)", out, low)
    return low


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="leadfunnel", description="Lead-to-revenue funnel monitor")
    parser.add_argument("command", choices=["run", "backtest"])
    parser.add_argument("--config", default="config.yml")
    parser.add_argument("--fail-on-alert", action="store_true",
                        help="exit with code 2 when a week is flagged low, so a scheduler can notify someone")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-7s %(message)s", datefmt="%H:%M:%S")
    try:
        cfg = load_config(args.config)
        if args.command == "backtest":
            con, _ = build(cfg)
            result = backtest(collect(con, cfg)["weekly_alerts"], cfg.alerts)
            cfg.path("output").mkdir(parents=True, exist_ok=True)
            result.to_csv(cfg.path("output") / "backtest.csv", index=False)
            print(result.to_string(index=False))
            return 0
        low = run(cfg)
    except (ConfigError, DataError, FileNotFoundError) as error:
        log.error("%s", error)
        return 1
    return 2 if low and args.fail_on_alert else 0


if __name__ == "__main__":
    sys.exit(main())
