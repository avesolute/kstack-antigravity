#!/usr/bin/env python3
"""Check, sync, patch, and audit the dual-upstream Antigravity kstack plugin.

Tracks:
  1. kemiljk/skills      (kstack + dxe web/ops subset)
  2. emilkowalski/skills (prototype + break-ui)

Usage:
  python3 tools/sync-upstreams.py --check   # Read-only check against both GitHub upstreams
  python3 tools/sync-upstreams.py --apply   # Pull both upstreams, re-apply patches, update upstreams.json, audit
  python3 tools/sync-upstreams.py --audit   # Idempotently re-apply patches + verify links, frontmatter, and doctor.mjs
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
UPSTREAMS_FILE = ROOT / "upstreams.json"
LINK_RX = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")


def run(cmd: list[str], cwd: pathlib.Path | None = None, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=cwd, text=True, capture_output=True, check=check)


def ls_remote_sha(repo: str, branch: str) -> str:
    res = run(["git", "ls-remote", repo, f"refs/heads/{branch}"])
    line = res.stdout.strip().splitlines()[0]
    return line.split()[0]


def load_upstreams() -> dict:
    return json.loads(UPSTREAMS_FILE.read_text(encoding="utf-8"))


def save_upstreams(data: dict) -> None:
    UPSTREAMS_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def patch_file(path: pathlib.Path, replacements: list[tuple[str, str]], marker: str | None = None) -> bool:
    text = path.read_text(encoding="utf-8")
    if marker and marker in text:
        return False
    updated = text
    for old, new in replacements:
        if old in updated:
            updated = updated.replace(old, new, 1)
    if updated != text:
        path.write_text(updated, encoding="utf-8")
        print(f"patched {path.relative_to(ROOT)}")
        return True
    return False


def apply_integration_patches() -> None:
    """Idempotently wire prototype & break-ui into kstack and trim omitted portfolio route."""
    kstack_md = ROOT / "skills" / "kstack" / "SKILL.md"
    patch_file(
        kstack_md,
        [
            (
                "5. **Public `dxe*` only for leaf skills.** Never route `kk-*` or third-party UI skills.",
                "5. **Public `dxe*` plus bundled `prototype` & `break-ui` only for leaf skills.** Never route `kk-*` or unbundled third-party UI skills.",
            ),
            (
                "| show options, explore directions, variants | `explore` |",
                "| show options, explore directions, live clickable variants | `explore` (or `prototype` for live A/B/C picker) |",
            ),
            (
                "| harden the UI, productionise a prototype, fix recovery or data loss | `harden` |",
                "| harden the UI, productionise a prototype, stress-test worst-case data, fix recovery | `harden` (with `break-ui` for hostile data) |",
            ),
            (
                "| portfolio, hiring manager bar | `portfolio` |\n",
                "",
            ),
            (
                ", critiquing or reviewing a surface, or reviewing a portfolio.",
                ", or critiquing or reviewing a surface.",
            ),
            (
                "| test a design assumption, plan a usability study, interpret observations for a design decision | `validate` |\n",
                "",
            ),
            (
                "- Use `validate` when the deliverable is evidence or a test plan for a specific assumption about what people need, notice, understand, find, or can complete. When the test is a small part of shaping or critique, keep it with that playbook. A named behaviour or regression check belongs in `review`.\n",
                "",
            ),
            (
                "`critique`, `review`, and `portfolio` are read-only",
                "`critique` and `review` are read-only",
            ),
            (
                "- A hiring assessment goes to `portfolio`. An explicit request to remove generative or generic interface residue goes to `deslop`.",
                "- An explicit request to remove generative or generic interface residue goes to `deslop`.",
            ),
            (
                "Keep the native reports for `review` and `portfolio`.",
                "Keep the native report for `review`.",
            ),
        ],
    )
    # Strip portfolio and validate route table rows regardless of upstream wording
    kstack_text = kstack_md.read_text(encoding="utf-8")
    kstack_clean = re.sub(
        r"^\| `(?:portfolio|validate)` \| \[playbooks/(?:portfolio|validate)\.md\]\(playbooks/(?:portfolio|validate)\.md\) \|.*\n",
        "",
        kstack_text,
        flags=re.MULTILINE,
    )
    if kstack_clean != kstack_text:
        kstack_md.write_text(kstack_clean, encoding="utf-8")
        print(f"patched {kstack_md.relative_to(ROOT)} (stripped omitted routes)")

    explore_md = ROOT / "skills" / "kstack" / "playbooks" / "explore.md"
    patch_file(
        explore_md,
        [
            (
                "| Variants are drowning in chrome | [`dxe-subtractive-design`](../../dxe-subtractive-design/SKILL.md) to quiet the comparison |",
                "| Variants are drowning in chrome | [`dxe-subtractive-design`](../../dxe-subtractive-design/SKILL.md) to quiet the comparison |\n"
                "| User wants clickable live A/B/C UI variants behind an instant switcher | [`prototype`](../../prototype/SKILL.md) to build and compare live variants before integrating |",
            )
        ],
        marker="../../prototype/SKILL.md",
    )

    harden_md = ROOT / "skills" / "kstack" / "playbooks" / "harden.md"
    patch_file(
        harden_md,
        [
            (
                "| Generated code took shortcuts that undermine trust | [`dxe-ai-output-judgement`](../../dxe-ai-output-judgement/SKILL.md) |",
                "| Generated code took shortcuts that undermine trust | [`dxe-ai-output-judgement`](../../dxe-ai-output-judgement/SKILL.md) |\n"
                "| UI needs adversarial worst-case data & narrow-viewport stress testing | [`break-ui`](../../break-ui/SKILL.md) behind a dev-only toggle |",
            )
        ],
        marker="../../break-ui/SKILL.md",
    )

    review_md = ROOT / "skills" / "kstack" / "playbooks" / "review.md"
    review_text = review_md.read_text(encoding="utf-8")
    if "## Optional triggers" in review_text:
        patch_file(
            review_md,
            [
                (
                    "\n## Mutation",
                    "| Review should actively stress-test the screen with hostile/worst-case realistic data | [`break-ui`](../../break-ui/SKILL.md) |\n\n## Mutation",
                )
            ],
            marker="../../break-ui/SKILL.md",
        )
    else:
        patch_file(
            review_md,
            [
                (
                    "## Mutation",
                    "## Optional triggers\n\n"
                    "| Trigger | Read |\n"
                    "| --- | --- |\n"
                    "| Review should actively stress-test the screen with hostile/worst-case realistic data | [`break-ui`](../../break-ui/SKILL.md) |\n\n"
                    "## Mutation",
                )
            ],
            marker="../../break-ui/SKILL.md",
        )

    shape_md = ROOT / "skills" / "kstack" / "playbooks" / "shape.md"
    patch_file(
        shape_md,
        [
            (
                " If the main deliverable is the test or its findings, hand that work to [validate](validate.md).",
                "",
            )
        ],
    )

    system_md = ROOT / "skills" / "kstack" / "playbooks" / "system.md"
    patch_file(
        system_md,
        [
            (
                "1. Read [`dxe-design-system-evolution`](../../dxe-design-system-evolution/SKILL.md) and decide the bounded change, compatibility stance, and migration shape.\n"
                "2. Read [`dxe-design-engineering`](../../dxe-design-engineering/SKILL.md) and map the change onto existing tokens, primitives, and code structure.",
                "1. Decide the bounded change, compatibility stance, and migration shape across existing callers.\n"
                "2. Map the change onto existing tokens, primitives, and code structure.",
            )
        ],
    )

    doctor_mjs = ROOT / "skills" / "kstack" / "scripts" / "doctor.mjs"
    patch_file(
        doctor_mjs,
        [
            (
                "const skillLink = /\\]\\(\\.\\.\\/\\.\\.\\/(dxe(?:-[a-z-]+)?)\\/SKILL\\.md\\)/g;",
                "const skillLink = /\\]\\(\\.\\.\\/\\.\\.\\/((?:dxe(?:-[a-z-]+)?|prototype|break-ui))\\/SKILL\\.md\\)/g;",
            )
        ],
        marker="prototype|break-ui",
    )


def audit(upstreams: dict) -> int:
    errors = 0
    omitted = set(upstreams["upstreams"]["kstack"].get("omitSkills", []))

    # 1. Validate plugin.json
    manifest_path = ROOT / "plugin.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        for key in ("name", "description"):
            if not manifest.get(key):
                print(f"ERROR plugin.json missing required field: {key}")
                errors += 1
    except Exception as exc:
        print(f"ERROR invalid plugin.json: {exc}")
        errors += 1

    # 2. Validate every skill has SKILL.md with YAML frontmatter (name + description)
    skills_dir = ROOT / "skills"
    for skill_dir in sorted(p for p in skills_dir.iterdir() if p.is_dir()):
        sm = skill_dir / "SKILL.md"
        if not sm.is_file():
            print(f"ERROR missing SKILL.md in {skill_dir.name}")
            errors += 1
            continue
        text = sm.read_text(encoding="utf-8")
        if not text.startswith("---\n") or "\nname:" not in text[:400] or "\ndescription:" not in text[:800]:
            print(f"ERROR malformed frontmatter in skills/{skill_dir.name}/SKILL.md")
            errors += 1

    # 3. Validate relative markdown links (allowing links to intentionally omitted optional skills)
    for dirpath, _, filenames in os.walk(ROOT):
        if ".git" in dirpath.split(os.sep):
            continue
        for fn in sorted(filenames):
            if not fn.endswith(".md"):
                continue
            p = pathlib.Path(dirpath) / fn
            rel = p.relative_to(ROOT)
            if rel.name == "MAINTAINING.md":
                continue
            for i, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                for _, target in LINK_RX.findall(line):
                    if target.startswith(("http://", "https://", "#", "mailto:", "file://")):
                        continue
                    clean = target.split("#")[0]
                    if not clean:
                        continue
                    resolved = (p.parent / clean).resolve()
                    if not resolved.exists():
                        # Allow optional references to explicitly omitted skills (e.g. Apple/Android)
                        if any(f"/{om}/" in str(resolved) for om in omitted):
                            continue
                        print(f"ERROR broken link {rel}:{i} -> {target}")
                        errors += 1

    # 4. Run kstack doctor.mjs
    doctor = run(["node", str(ROOT / "skills" / "kstack" / "scripts" / "doctor.mjs")], check=False)
    print(doctor.stdout.strip())
    if doctor.returncode != 0:
        print(f"ERROR doctor.mjs exited {doctor.returncode}: {doctor.stderr.strip()}")
        errors += 1

    return errors


def check_upstreams(upstreams: dict) -> int:
    any_updates = False
    for key, cfg in upstreams["upstreams"].items():
        latest = ls_remote_sha(cfg["repo"], cfg["branch"])
        pinned = cfg["sha"]
        if latest == pinned:
            print(f"[{key}] up to date at {pinned[:10]} ({cfg['repo']})")
            continue
        any_updates = True
        print(f"[{key}] UPDATE AVAILABLE: {pinned[:10]} -> {latest[:10]} ({cfg['repo']})")
        with tempfile.TemporaryDirectory(prefix=f"kstack-check-{key}-") as tmp:
            tmp_path = pathlib.Path(tmp) / "repo"
            run(["git", "clone", "--filter=blob:none", "--branch", cfg["branch"], cfg["repo"], str(tmp_path)])
            diff = run(["git", "diff", "--stat", f"{pinned}..{latest}", "--", cfg["skillsSubdir"]], cwd=tmp_path, check=False)
            if diff.returncode == 0 and diff.stdout.strip():
                print(diff.stdout.strip())
            else:
                log = run(["git", "log", "--oneline", "-n", "10", f"{pinned}..{latest}"], cwd=tmp_path, check=False)
                print(log.stdout.strip() or "(could not diff pinned SHA directly)")
    return 0 if not any_updates else 10


def apply_upstreams(upstreams: dict) -> int:
    skills_dest = ROOT / "skills"
    for key, cfg in upstreams["upstreams"].items():
        latest = ls_remote_sha(cfg["repo"], cfg["branch"])
        print(f"[{key}] syncing {cfg['repo']} @ {latest[:10]}...")
        with tempfile.TemporaryDirectory(prefix=f"kstack-sync-{key}-") as tmp:
            tmp_path = pathlib.Path(tmp) / "repo"
            run(["git", "clone", "--depth", "1", "--branch", cfg["branch"], cfg["repo"], str(tmp_path)])
            date = run(["git", "log", "-1", "--format=%cs"], cwd=tmp_path).stdout.strip()
            src_skills = tmp_path / cfg["skillsSubdir"]
            include = set(cfg.get("includeSkills", []))
            omit = set(cfg.get("omitSkills", []))
            for item in sorted(src_skills.iterdir()):
                if not item.is_dir():
                    continue
                name = item.name
                if include and name not in include:
                    continue
                if name in omit:
                    continue
                target = skills_dest / name
                if target.exists():
                    shutil.rmtree(target)
                shutil.copytree(item, target)
            for rel_omit in cfg.get("omitPaths", []):
                p = ROOT / rel_omit
                if p.is_dir():
                    shutil.rmtree(p)
                elif p.is_file():
                    p.unlink()
            cfg["sha"] = latest
            cfg["committedAt"] = date

    save_upstreams(upstreams)
    apply_integration_patches()
    errors = audit(upstreams)
    if errors:
        print(f"FAILED: {errors} issue(s) found after sync.")
        return 1
    print("OK: synced both upstreams, re-applied integration patches, and passed audit.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Check, apply, or audit dual-upstream kstack plugin.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="Check both GitHub upstreams for new commits")
    mode.add_argument("--apply", action="store_true", help="Sync both upstreams, re-apply patches, and audit")
    mode.add_argument("--audit", action="store_true", help="Re-apply patches and run local consistency checks")
    args = parser.parse_args()

    upstreams = load_upstreams()
    if args.check:
        return check_upstreams(upstreams)
    if args.apply:
        return apply_upstreams(upstreams)
    apply_integration_patches()
    errors = audit(upstreams)
    if errors:
        print(f"FAILED: {errors} issue(s) found.")
        return 1
    print("OK: kstack audit passed (0 broken links, valid frontmatter, doctor OK).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
