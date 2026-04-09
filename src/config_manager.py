import json
from pathlib import Path
from typing import Any, Dict


DEFAULT_SETTINGS: Dict[str, Any] = {
    "app_version": "0.5.8",
    "simulation_count": 100000,
    "alpha": 0.01,
    "random_seed": "",
    "show_two_tailed_pvalue": True,
    "triplet_mode": "non_overlapping_toroidal",
}


class ConfigManager:
    def __init__(self, path: Path) -> None:
        self.path = path

    def load(self) -> Dict[str, Any]:
        if not self.path.exists():
            self.save(DEFAULT_SETTINGS)
            return dict(DEFAULT_SETTINGS)

        with self.path.open("r", encoding="utf-8") as f:
            data = json.load(f)

        merged = dict(DEFAULT_SETTINGS)
        merged.update(data)
        return merged

    def save(self, settings: Dict[str, Any]) -> None:
        with self.path.open("w", encoding="utf-8") as f:
            json.dump(settings, f, indent=2)
            f.write("\n")
