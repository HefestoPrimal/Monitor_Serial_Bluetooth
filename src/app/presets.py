from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List

PRESETS_PATH = Path(__file__).with_name("presets.json")


@dataclass
class Preset:
    label: str
    message: str


def load_presets() -> List[Preset]:
    if not PRESETS_PATH.exists():
        return []
    try:
        data = json.loads(PRESETS_PATH.read_text(encoding="utf-8"))
        items = data.get("buttons", [])
        return [Preset(**item) for item in items if "label" in item and "message" in item]
    except Exception:
        return []


def save_presets(presets: List[Preset]) -> None:
    data = {"buttons": [asdict(p) for p in presets]}
    PRESETS_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
