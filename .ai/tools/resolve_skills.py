"""Resolve agent-classified work against a live inventory. Never execute a provider."""
from __future__ import annotations

import argparse
import json
import os
import stat
import sys
import tomllib
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import policy_modules
import project_profiles
from feedback import directory, read_file

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ".ai/project-skills.toml"
STAGES = ("plan", "implement", "failure", "verify")
MODES = ("automatic", "recommend", "approval", "explicit")


def strings(table, key, *, required=False):
    value = table.get(key, [])
    if (not isinstance(value, list) or (required and not value)
            or any(not isinstance(item, str) or not item.strip() for item in value)
            or len(set(value)) != len(value)):
        raise ValueError(f"{key}: expected distinct nonempty strings")
    return value


def known(values, allowed, label):
    unknown = set(values) - set(allowed)
    if unknown:
        raise ValueError(f"{label}: unknown {sorted(unknown)}")


def _settings_text(root: Path, limit=64 * 1024) -> str:
    if hasattr(os, "O_NOFOLLOW") and os.open in os.supports_dir_fd:
        with directory(None, root) as repo, directory(repo, ".ai") as ai:
            return read_file(ai, Path(LOCAL).name, limit)
    # Explicit settings still work on platforms without descriptor-relative scanning.
    path = root / LOCAL
    if root.is_symlink() or path.parent.is_symlink():
        raise ValueError(f"{LOCAL}: linked directory")
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError(f"{LOCAL}: expected a regular file without links")
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f"{LOCAL}: oversized input")
    return data.decode("utf-8")


def read_project(root: Path) -> dict:
    """Read only the project's own settings, even before a registry is installed."""
    try:
        project = tomllib.loads(_settings_text(root))
    except FileNotFoundError:
        return {}
    except RecursionError as exc:
        raise ValueError(f"{LOCAL}: excessive nesting") from exc
    known(project, ("profiles", "modules", "enable", "disable", "explicit_only"), LOCAL)
    for key in ("profiles", "modules"):
        known(strings(project, key), policy_modules.INTENTS, f"{LOCAL} {key}")
    if set(strings(project, "disable")) & (set(strings(project, "enable"))
                                          | set(strings(project, "explicit_only"))):
        raise ValueError(f"{LOCAL}: conflicting overrides")
    return project


def selection(root: Path, project: dict) -> dict:
    manual = "profiles" in project
    evidence = {} if manual else project_profiles.detect(root)
    profiles = project.get("profiles", list(evidence))
    return dict(profiles=profiles, modules=project.get("modules", profiles),
                evidence=evidence, source="manual" if manual else "detected",
                module_source="manual" if "modules" in project else "profiles")


def load(root=ROOT):
    registry = tomllib.loads((root / ".ai/skills.toml").read_text(encoding="utf-8"))
    project = read_project(root)
    known(registry, ("profiles", "skills"), "registry")
    profiles = strings(registry, "profiles", required=True)
    skills = registry.get("skills")
    if not isinstance(skills, dict) or not skills:
        raise ValueError("empty skill registry")
    for name, spec in skills.items():
        if not isinstance(spec, dict) or spec.get("mode") not in MODES:
            raise ValueError(f"{name}: invalid mode")
        known(spec, ("mode", "profiles", "intents", "stages", "providers", "fallback"), name)
        strings(spec, "intents", required=True)
        providers = strings(spec, "providers", required=True)
        if ("auto-dev" in providers or name == "auto-dev") and spec["mode"] != "explicit":
            raise ValueError("auto-dev requires explicit invocation")
        known(strings(spec, "profiles"), profiles, name)
        known(strings(spec, "stages", required=True), STAGES, name)
        if "fallback" in spec:
            fallback = spec["fallback"]
            if (not isinstance(fallback, str) or not fallback.startswith(".ai/")
                    or not fallback.endswith(".md") or ".." in Path(fallback).parts
                    or not (root / fallback).is_file()):
                raise ValueError(f"{name}: invalid fallback")
    for key in ("profiles", "modules"):
        known(project.get(key, []), profiles, LOCAL)
    for key in ("enable", "disable", "explicit_only"):
        known(project.get(key, []), skills, LOCAL)
    return skills, project


def eligibility(name, spec, project, stage, intents, explicit):
    if name in project.get("disable", []):
        return False, "disabled by project"
    if explicit:
        return True, "explicitly requested"
    if spec["mode"] == "explicit" or name in project.get("explicit_only", []):
        return False, "explicit request required"
    if stage not in spec["stages"]:
        return False, f"stage must be one of {', '.join(spec['stages'])}"
    matches = [i for i in spec["intents"] if i in intents]
    if not matches:
        return False, f"requires intent in {', '.join(spec['intents'])}"
    reason = f"{stage} matches {', '.join(matches)}"
    if spec.get("profiles"):
        profiles = [p for p in spec["profiles"] if p in project.get("profiles", [])]
        if name in project.get("enable", []):
            reason += ", enabled by project"
        elif profiles:
            reason += f", profile {', '.join(profiles)}"
        else:
            return False, f"requires profile in {', '.join(spec['profiles'])}"
    return True, reason


def resolve(skills, project, stage, intents, available, requested=(), *, explain=False, rea_need=""):
    known(requested, skills, "requested")
    allowed = {i for spec in skills.values() for i in spec["intents"]}
    allowed.update(i for values in policy_modules.INTENTS.values() for i in values)
    known(intents, allowed, "intent")
    routes, skipped = [], []
    for name, spec in skills.items():
        explicit = name in requested
        eligible, reason = eligibility(name, spec, project, stage, intents, explicit)
        if (eligible and name == "rea" and "authorized-product-analysis" in intents
                and not rea_need.strip()):
            eligible, reason = False, "ordinary evidence first: missing --rea-need"
        if not eligible:
            if explain:
                skipped.append(dict(skill=name, reason=reason))
            continue
        mode = spec["mode"]
        provider = next((p for p in spec["providers"] if p in available), None)
        if provider is None:
            action = "fallback" if spec.get("fallback") else "unavailable"
            reason += ", no listed provider available"
        elif mode == "approval" or (name == "rea" and "authorized-product-analysis" not in intents):
            action = "approval"
            reason += ", approval required" if mode == "approval" else ", authorization missing"
        elif name == "rea":
            action = "recommend"
            reason += ", evidence gap supplied, check scope and explain necessity before use"
        elif mode == "recommend" and not explicit:
            action = "recommend"
            reason += ", recommendation only"
        else:
            action = "apply"
        route = dict(skill=name, action=action, provider=provider,
                     fallback=None if provider else spec.get("fallback"))
        if explain:
            route["reason"] = reason
        routes.append(route)
    return dict(routes=routes, skipped=skipped) if explain else routes


def policy_report(root, selected, stage, intents):
    catalog = policy_modules.available(root)
    missing = [m for m in selected["modules"] if m not in catalog]
    report = dict(selection=selected, available_modules=list(catalog), missing_modules=missing,
                  warnings=[f"{m} policy is missing. Upgrade from the set's home." for m in missing])
    if stage == "list":
        report["policy_tags"] = {name: {key: spec[key] for key in ("intents", "stages")}
                                 for name, spec in catalog.items()}
    else:
        report["policies"] = [
            dict(module=name, guidance=spec["guidance"])
            for name, spec in catalog.items()
            if name in selected["modules"] and stage in spec["stages"]
            and set(intents).intersection(spec["intents"])
        ]
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=(*STAGES, "list"))
    parser.add_argument("--explain", action="store_true",
                        help="include profile evidence, routing reasons and matching policies")
    parser.add_argument("--rea-need", default="", help="non-sensitive gap after ordinary evidence checks")
    for option in ("intent", "available", "requested"):
        parser.add_argument("--" + option, action="append", default=[])
    args = parser.parse_args()
    try:
        skills, project = load()
        selected = selection(ROOT, project)
        if args.stage == "list":
            result = dict(skills=skills, project=project)
        else:
            effective = dict(project, profiles=selected["profiles"])
            result = resolve(skills, effective, args.stage, args.intent, args.available,
                             args.requested, explain=args.explain, rea_need=args.rea_need)
        if args.stage == "list" or args.explain:
            result.update(policy_report(ROOT, selected, args.stage, args.intent))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
