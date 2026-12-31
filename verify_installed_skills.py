#!/usr/bin/env python3
"""
Automated Verification Script for Gemini Installed Skills.

    python verify_installed_skills.py --from SOURCES --to SKILLS

SOURCES holds the three repositories side by side (default: the folder this repository is in); SKILLS is the skills
folder of the program (default: .gemini/config/skills in the home). Exit 0 = all match, 1 = something differs, 2 = wrong call.
Validates:
1. Destination directories exist and are populated from the source paths.
2. Target files match source files (excluding .agents in GameDeveloperSkill).
3. Target SKILL.md files exist and contain compliant YAML frontmatter (safe_load).
"""

import argparse
import sys
import os
import re
import hashlib
from typing import Dict, Any, List, Optional, Tuple

try:
    import yaml
except ImportError:
    print("FATAL: PyYAML is required but not installed.", file=sys.stderr)
    sys.exit(2)

DEST_BASE = os.path.join(os.path.expanduser("~"), ".gemini", "config", "skills")
SRC_BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SKILLS_CONFIG = [
    {
        "id": "GameLaunchAnalyzer",
        "expected_name": "game-launch-strategist",
        "skill_md_rel_paths": ["SKILL.md"],
        "exclude_dirs": [],
    },
    {
        "id": "DesignerSkill",
        "expected_name": "designer",
        "skill_md_rel_paths": ["SKILL.md", os.path.join("designer", "SKILL.md")],
        "exclude_dirs": [],
    },
    {
        "id": "GameDeveloperSkill",
        "expected_name": "game-developer",
        "skill_md_rel_paths": ["SKILL.md", os.path.join("game-developer", "SKILL.md")],
        "exclude_dirs": [".agents"],
    },
]

FRONTMATTER_PATTERN = re.compile(r"^---\s*\r?\n(.*?)\r?\n---\s*(?:\r?\n|$)", re.DOTALL)
NAME_REGEX = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def compute_sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def validate_skill_frontmatter(path: str, expected_name: str) -> Tuple[bool, List[str]]:
    errors = []
    if not os.path.isfile(path):
        return False, [f"File not found: {path}"]
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()
    except Exception as e:
        return False, [f"Failed to read {path}: {e}"]

    match = FRONTMATTER_PATTERN.match(content)
    if not match:
        return False, [f"Missing or invalid '---' frontmatter boundary delimiters in {path}"]

    raw_yaml = match.group(1)
    try:
        parsed = yaml.safe_load(raw_yaml)
    except yaml.YAMLError as exc:
        return False, [f"PyYAML safe_load failed on {path}: {exc}"]

    if not isinstance(parsed, dict):
        return False, [f"Frontmatter is not a mapping/dict in {path}"]

    name = parsed.get("name")
    if not isinstance(name, str) or not name.strip():
        errors.append(f"'name' is missing or empty in {path}")
    elif not NAME_REGEX.match(name.strip()):
        errors.append(f"'name' '{name}' does not match kebab-case in {path}")
    elif name.strip() != expected_name:
        errors.append(f"'name' mismatch in {path}: expected '{expected_name}', got '{name}'")

    desc = parsed.get("description")
    if not isinstance(desc, str) or not desc.strip():
        errors.append(f"'description' is missing or empty in {path}")
    elif len(desc.strip()) < 20:
        errors.append(f"'description' too short ({len(desc.strip())} chars) in {path}")

    return len(errors) == 0, errors


def verify_skill_installation(cfg: Dict[str, Any], src_base: str, dest_base: str) -> Tuple[bool, List[str]]:
    errors = []
    skill_id = cfg["id"]
    src_dir = os.path.join(src_base, skill_id)
    dest_dir = os.path.join(dest_base, skill_id)
    expected_name = cfg["expected_name"]
    exclude_dirs = set(cfg["exclude_dirs"])

    print(f"\nVerifying {skill_id}:")
    print(f"  Source:      {src_dir}")
    print(f"  Destination: {dest_dir}")

    # Check directories exist
    if not os.path.isdir(src_dir):
        errors.append(f"Source directory does not exist: {src_dir}")
        return False, errors
    if not os.path.isdir(dest_dir):
        errors.append(f"Destination directory does not exist: {dest_dir}")
        return False, errors

    # Check for excluded directories in destination
    for excl in exclude_dirs:
        dest_excl = os.path.join(dest_dir, excl)
        if os.path.exists(dest_excl):
            errors.append(f"Forbidden directory '{excl}' found in destination: {dest_excl}")

    # Check file population and integrity
    matched_files = 0
    for root, dirs, files in os.walk(src_dir):
        # Exclude directories if configured
        dirs[:] = [d for d in dirs if d not in exclude_dirs and d != "__pycache__"]
        rel_dir = os.path.relpath(root, src_dir)

        for filename in files:
            if filename.endswith(".pyc") or filename.endswith(".pyo"):
                continue
            src_file = os.path.join(root, filename)
            rel_file = os.path.normpath(os.path.join(rel_dir, filename)) if rel_dir != "." else filename
            dest_file = os.path.join(dest_dir, rel_file)

            if not os.path.isfile(dest_file):
                errors.append(f"Missing in destination: {rel_file}")
                if len(errors) > 20:
                    errors.append("Too many missing files, aborting file check...")
                    return False, errors
                continue

            # Compare size
            src_sz = os.path.getsize(src_file)
            dest_sz = os.path.getsize(dest_file)
            if src_sz != dest_sz:
                errors.append(f"Size mismatch for {rel_file}: src {src_sz} != dest {dest_sz}")
                continue
            if compute_sha256(src_file) != compute_sha256(dest_file):
                errors.append(f"Content differs for {rel_file}, same size")
                continue

            matched_files += 1

    print(f"  Verified {matched_files} files populated and matching source.")

    # Check SKILL.md frontmatter
    for rel_skill_md in cfg["skill_md_rel_paths"]:
        full_dest_path = os.path.join(dest_dir, rel_skill_md)
        ok, fm_errors = validate_skill_frontmatter(full_dest_path, expected_name)
        if not ok:
            errors.extend(fm_errors)
        else:
            print(f"  Frontmatter PASS: {rel_skill_md}")

    return len(errors) == 0, errors


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--from", dest="sources", default=SRC_BASE, help="folder that holds the repositories")
    parser.add_argument("--to", dest="skills", default=DEST_BASE, help="skills folder to check")
    parser.add_argument("--only", action="append", choices=[c["id"] for c in SKILLS_CONFIG], help="check only this one (repeatable)")
    a = parser.parse_args(argv)
    print("=" * 70)
    print("AUTOMATED VERIFICATION: SKILL INSTALLATION & FRONTMATTER")
    print("=" * 70)

    all_passed = True
    for cfg in SKILLS_CONFIG:
        if a.only and cfg["id"] not in a.only:
            continue
        passed, errors = verify_skill_installation(cfg, a.sources, a.skills)
        if not passed:
            all_passed = False
            print(f"  FAILED with {len(errors)} error(s):")
            for err in errors:
                print(f"    - {err}")
        else:
            print(f"  PASS: {cfg['id']}")

    print("\n" + "=" * 70)
    if all_passed:
        print("ALL CRITERIA VERIFIED SUCCESSFULLY (EXIT CODE 0)")
        print("=" * 70)
        return 0
    else:
        print("VERIFICATION FAILED (EXIT CODE 1)")
        print("=" * 70)
        return 1


if __name__ == "__main__":
    sys.exit(main())
