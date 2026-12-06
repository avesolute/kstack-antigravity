# Maintaining this Antigravity Plugin

An Antigravity-native global plugin installed at `~/.gemini/config/plugins/kstack/` combining two MIT-licensed upstreams:

## Upstream Bases (canonical machine state in `upstreams.json`)

1. **`kstack` + `dxe`:** [`kemiljk/skills`](https://github.com/kemiljk/skills) (`main`)
   - Pinned SHA: `c291d9023c784ed7942dc5028060e6086194d8ba` (Dec 6, 2026)
   - Omitted non-web/portfolio skills: `dxe-apple-native-ui`, `dxe-android-native-ui`, `dxe-hiring-manager-bar` (+ `playbooks/portfolio.md`, `kstack/evals/`), `dxe-humane-functionalism`, `dxe-software-needs-hierarchy`.
2. **`prototype` + `break-ui`:** [`emilkowalski/skills`](https://github.com/emilkowalski/skills) (`main`)
   - Pinned SHA: `f2a50de0df80919bea4a498af1c7d2b38bce5ebf` (Dec 2, 2026)
   - Included skills: `prototype` (`SKILL.md`, `PICKER.md`) and `break-ui` (`SKILL.md`, `CATALOG.md`).

## Our Repeatable Patches (applied idempotently by `tools/sync-upstreams.py`)

Upstream leaf skills stay 100% verbatim so updates apply cleanly. Only 5 targeted hooks integrate the two upstreams:

1. **`skills/kstack/SKILL.md`:**
   - Rule #5 authorizes `prototype` and `break-ui` alongside `dxe*` leaf skills.
   - Removes the `portfolio` route row (since `dxe-hiring-manager-bar` is omitted).
   - Adds trigger hints for live variant prototyping (`explore` → `prototype`) and hostile-data stress testing (`harden` / `review` → `break-ui`).
2. **`skills/kstack/playbooks/explore.md`:** Adds optional trigger routing live clickable A/B/C variant pickers to `../../prototype/SKILL.md`.
3. **`skills/kstack/playbooks/harden.md`:** Adds optional trigger routing worst-case data / narrow-viewport stress testing to `../../break-ui/SKILL.md`.
4. **`skills/kstack/playbooks/review.md`:** Adds optional trigger routing hostile-data visual break checks to `../../break-ui/SKILL.md`.
5. **`skills/kstack/scripts/doctor.mjs`:** Extends `skillLink` regex to also verify `prototype` and `break-ui` sibling skills.

## Checking & Applying Upstream Updates

1. **Detect upstream changes (read-only, checks both GitHub repos):**
   ```bash
   python3 ~/.gemini/config/plugins/kstack/tools/sync-upstreams.py --check
   ```
   Prints whether `kemiljk/skills` or `emilkowalski/skills` has newer commits and lists exact changed files inside our tracked skills.
2. **Apply upstream updates + re-apply our patches + audit:**
   ```bash
   python3 ~/.gemini/config/plugins/kstack/tools/sync-upstreams.py --apply
   ```
   Copies updated files from both upstreams, drops omitted skills/paths, re-applies the 5 idempotent patches above, updates `upstreams.json`, runs `doctor.mjs` + broken-link checks, and prints `git diff --stat` so you can review and commit inside `~/.gemini/config/plugins/kstack/`.
3. **Audit local consistency only (offline, no network):**
   ```bash
   python3 ~/.gemini/config/plugins/kstack/tools/sync-upstreams.py --audit
   ```
