"""Load and validate config.yml."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path

import yaml


class ConfigError(ValueError):
    """The settings file is missing something or makes no sense."""


@dataclass(frozen=True)
class Config:
    root: Path
    paths: dict[str, str]
    windows: dict
    alerts: dict
    quality: dict

    def path(self, name: str) -> Path:
        return (self.root / self.paths[name]).resolve()


def load_config(file: str | Path) -> Config:
    file = Path(file).resolve()
    raw = yaml.safe_load(file.read_text(encoding="utf-8")) or {}
    missing = [k for k in ("paths", "windows", "alerts", "quality") if k not in raw]
    if missing:
        raise ConfigError(f"{file.name} is missing: {', '.join(missing)}")

    w = raw["windows"]
    for key in ("first_lead_date", "last_lead_date", "last_order_date"):
        if not isinstance(w.get(key), date):
            raise ConfigError(f"windows.{key} must be a date such as 2018-01-31")
    if w["first_lead_date"] > w["last_lead_date"]:
        raise ConfigError("windows.first_lead_date is after windows.last_lead_date")
    for key in ("alert_days", "report_days", "revenue_days"):
        if int(w.get(key, 0)) <= 0:
            raise ConfigError(f"windows.{key} must be above 0")
    return Config(file.parent, raw["paths"], w, raw["alerts"], raw["quality"])
