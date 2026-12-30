"""Validate the domain catalog and render a project's selected subset."""
from __future__ import annotations

import json
import stat
import tomllib
from pathlib import Path

CATALOG = ".ai/policies.toml"
INTENTS = {
    "web": ["ui-design", "ui-audit", "flow-change", "implement-mockup", "public-page"],
    "mobile": ["mobile-flow", "ui-design", "ui-audit", "flow-change", "implement-mockup"],
    "game": ["balance", "mechanics", "level-design"],
    "backend": ["api-change", "data-change"],
    "content": ["editorial-plan", "public-page"],
}


def check_path(path: Path) -> None:
    if path.parent.is_symlink() or path.is_symlink():
        raise ValueError("linked policy catalog")
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > 65536:
        raise ValueError("expected an unlinked regular policy catalog up to 64 KiB")


def available(root: Path) -> dict:
    path = root / CATALOG
    check_path(path)
    if not path.exists():
        return {}
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except RecursionError as exc:
        raise ValueError("excessive nesting in policy catalog") from exc
    modules = data.get("modules")
    if set(data) != {"modules"} or not isinstance(modules, dict):
        raise ValueError("expected a modules table")
    for name, spec in modules.items():
        if (name not in INTENTS or not isinstance(spec, dict)
                or set(spec) != {"intents", "stages", "guidance"}
                or not isinstance(spec["guidance"], str) or not spec["guidance"].strip()):
            raise ValueError(f"invalid policy module: {name}")
        for field, allowed in (("intents", INTENTS[name]), ("stages", ("plan", "implement", "verify"))):
            values = spec[field]
            if (not isinstance(values, list) or not values or any(v not in allowed for v in values)
                    or len(values) != len(set(values))):
                raise ValueError(f"invalid {field} for module {name}")
    return modules


def render(source: Path, names: list[str]) -> str:
    if not set(names) <= INTENTS.keys():
        raise ValueError("unknown policy module")
    catalog = available(source)
    if set(names) - catalog.keys():
        raise ValueError("requested policy missing from source, upgrade from the set's home")
    lines = ["# Managed by AI Chancellor. Select modules in project-skills.toml.", "[modules]"]
    for name in sorted(set(names)):
        lines.extend(["", f"[modules.{name}]"])
        for key in ("intents", "stages", "guidance"):
            lines.append(f"{key} = {json.dumps(catalog[name][key], ensure_ascii=False)}")
    return "\n".join(lines) + "\n"
