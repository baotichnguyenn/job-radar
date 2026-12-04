#!/usr/bin/env python3
"""Check an Obsidian vault against the job-radar vault contract.

Usage:
    python tools/lint_vault.py PATH/TO/VAULT
    python tools/lint_vault.py PATH/TO/VAULT --export profile.json

It does three things:
  1. Validates every note that has a `type` against schema/vault-note.schema.json.
  2. Checks every skill name points at a skill note (by file name or alias).
  3. Prints the skill profile the scorer will see: each skill at its highest level.

Exit code 1 if there are errors, 0 otherwise. Warnings never fail the run.
"""
from __future__ import annotations

import argparse
import datetime as dt
import difflib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = ROOT / "schema" / "vault-note.schema.json"

# The list a skill sits in sets its level. Index + 1 = level number.
LEVEL_KEYS = ["skills_studied", "skills_built", "skills_shipped", "skills_deep"]
LEVEL_NAMES = {1: "studied", 2: "built", 3: "shipped", 4: "deep"}

# Folders never scanned. Templates hold placeholders, not facts.
SKIP_DIRS = {".obsidian", ".git", ".trash", "templates", "_templates"}

FRONTMATTER = re.compile(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(\r?\n|\Z)", re.S)


def normalise(value):
    """YAML turns 2026-12-04 into a date object. Turn it back into text."""
    if isinstance(value, dt.datetime):
        return value.date().isoformat()
    if isinstance(value, dt.date):
        return value.isoformat()
    if isinstance(value, dict):
        return {k: normalise(v) for k, v in value.items()}
    if isinstance(value, list):
        return [normalise(v) for v in value]
    return value


def read_frontmatter(path: Path) -> dict | None:
    match = FRONTMATTER.match(path.read_text(encoding="utf-8"))
    if not match:
        return None
    data = yaml.safe_load(match.group(1))
    if data is None:
        return None
    if not isinstance(data, dict):
        raise ValueError("frontmatter must be `key: value` pairs")
    return normalise(data)


def clean_skill(raw: str) -> str:
    """'[[C++|cpp]]' -> 'C++'. Plain 'C++' stays 'C++'."""
    name = raw.strip()
    if name.startswith("[[") and name.endswith("]]"):
        name = name[2:-2]
    return name.split("|", 1)[0].split("#", 1)[0].strip()


def scan(vault: Path):
    for path in sorted(vault.rglob("*.md")):
        if any(part in SKIP_DIRS for part in path.relative_to(vault).parts):
            continue
        yield path


def lint(vault: Path):
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)

    errors: list[str] = []
    warnings: list[str] = []
    notes: list[tuple[Path, dict]] = []
    ignored = 0

    # Pass 1: read and validate each note on its own.
    for path in scan(vault):
        rel = path.relative_to(vault)
        try:
            fm = read_frontmatter(path)
        except (yaml.YAMLError, ValueError) as exc:
            errors.append(f"{rel}: cannot read frontmatter ({exc.__class__.__name__}: {exc})")
            continue
        if not fm or "type" not in fm:
            ignored += 1  # freeform note: allowed, the scorer skips it
            continue
        for err in sorted(validator.iter_errors(fm), key=lambda e: list(e.path)):
            where = ".".join(str(p) for p in err.path) or "(note)"
            errors.append(f"{rel}: {where}: {err.message}")
        notes.append((rel, fm))

    # Pass 2: build the skill dictionary from skill notes.
    lookup: dict[str, str] = {}  # lower-case name or alias -> canonical name
    for rel, fm in notes:
        if fm.get("type") != "skill":
            continue
        canonical = rel.stem
        aliases = fm.get("aliases") or []
        if isinstance(aliases, str):  # Obsidian allows a single alias as plain text
            aliases = [aliases]
        for key in [canonical, *aliases]:
            k = str(key).strip().lower()
            if k in lookup and lookup[k] != canonical:
                errors.append(f"{rel}: name/alias '{key}' is also used by skill '{lookup[k]}'")
            lookup[k] = canonical

    # Obsidian links resolve by file name, so a note named like a skill makes [[Linux]] ambiguous.
    skill_names = {rel.stem.lower() for rel, fm in notes if fm.get("type") == "skill"}
    for rel, fm in notes:
        if fm.get("type") != "skill" and rel.stem.lower() in skill_names:
            warnings.append(f"{rel}: has the same name as a skill note, so [[{rel.stem}]] links are ambiguous; rename it")

    # Pass 3: cross-note checks and the skill profile.
    profiles =[rel for rel, fm in notes if fm.get("type") == "profile"]
    if len(profiles) != 1:
        errors.append(f"expected exactly 1 profile note, found {len(profiles)}: {[str(p) for p in profiles]}")

    best: dict[str, int] = defaultdict(int)
    sources: dict[str, list[str]] = defaultdict(list)
    targets: dict[str, str] = {}

    def resolve(rel: Path, raw: str) -> str | None:
        name = clean_skill(str(raw))
        hit = lookup.get(name.lower())
        if hit is None:
            close = difflib.get_close_matches(name.lower(), lookup.keys(), n=1, cutoff=0.75)
            hint = f" — did you mean '{lookup[close[0]]}'?" if close else " — create skills/" + name + ".md"
            errors.append(f"{rel}: unknown skill '{name}'{hint}")
        return hit

    for rel, fm in notes:
        kind = fm.get("type")
        if kind in ("skill", "profile"):
            continue

        seen_here: dict[str, str] = {}
        for level, key in enumerate(LEVEL_KEYS, start=1):
            for raw in fm.get(key, []) or []:
                skill = resolve(rel, raw)
                if skill is None:
                    continue
                if skill in seen_here:
                    warnings.append(f"{rel}: '{skill}' is in both {seen_here[skill]} and {key}; keep only the highest")
                seen_here[skill] = key
                if level > best[skill]:
                    best[skill] = level
                sources[skill].append(f"{rel.stem} ({LEVEL_NAMES[level]})")

        if kind == "learning":
            for raw in fm.get("skills_target", []) or []:
                skill = resolve(rel, raw)
                if skill:
                    targets[skill] = str(fm.get("target_date", "?"))

        if kind in ("experience", "project") and not seen_here:
            warnings.append(f"{rel}: no skills listed, so this note adds nothing to scoring")
        if kind in ("experience", "project") and not fm.get("metrics"):
            warnings.append(f"{rel}: no metrics — add at least one result with a number")

        start, end = str(fm.get("start", "")), str(fm.get("end", ""))
        if start and end and end != "present" and end[:7] < start[:7]:
            errors.append(f"{rel}: end {end} is before start {start}")

    return {
        "errors": errors,
        "warnings": warnings,
        "typed_notes": len(notes),
        "ignored_notes": ignored,
        "skills": {
            s: {"level": LEVEL_NAMES[best[s]], "level_num": best[s], "evidence": sources[s]}
            for s in sorted(best, key=lambda s: (-best[s], s.lower()))
        },
        "learning_targets": targets,
        "unused_skill_notes": sorted(set(lookup.values()) - set(best) - set(targets)),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("vault", type=Path, help="path to the Obsidian vault folder")
    parser.add_argument("--export", type=Path, help="write the derived skill profile to this JSON file")
    parser.add_argument("--quiet", action="store_true", help="only print errors and warnings")
    args = parser.parse_args()

    if not args.vault.is_dir():
        print(f"not a folder: {args.vault}", file=sys.stderr)
        return 2

    report = lint(args.vault)

    for e in report["errors"]:
        print(f"ERROR   {e}")
    for w in report["warnings"]:
        print(f"WARNING {w}")

    if not args.quiet:
        print(f"\n{report['typed_notes']} typed notes checked, {report['ignored_notes']} freeform notes ignored.")
        print("\nSkill profile the scorer will see (highest level wins):")
        for skill, info in report["skills"].items():
            print(f"  {info['level']:<8} {skill:<28} from: {', '.join(info['evidence'])}")
        if report["learning_targets"]:
            print("\nLearning targets:")
            for skill, when in report["learning_targets"].items():
                print(f"  {skill:<28} by {when}")
        if report["unused_skill_notes"]:
            print("\nSkill notes no other note uses: " + ", ".join(report["unused_skill_notes"]))

    print(f"\n{len(report['errors'])} errors, {len(report['warnings'])} warnings.")

    if args.export:
        out = {k: report[k] for k in ("skills", "learning_targets")}
        out["generated_at"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        args.export.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote {args.export}")

    return 1 if report["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
