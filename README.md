# kstack (Antigravity Plugin)

Design-engineering playbooks for Antigravity, combining:
- **kstack + dxe (web/ops subset)** by [Karl Koch](https://github.com/kemiljk/skills) (`shape`, `explore`, `build`, `polish`, `harden`, `system`, `deslop`, `review`)
- **`prototype` & `break-ui`** by [Emil Kowalski](https://github.com/emilkowalski/skills) (live clickable A/B/C variant picker + hostile-data stress tester), wired directly into `kstack`'s `explore`, `harden`, and `review` playbooks.

## Usage
- Describe the job naturally: *"Use kstack to deslop `/inventory`"*, *"Use kstack to explore 3 toolbar layouts for `/live`"*, *"Use kstack to harden `/matching`"*
- Or call `/prototype` or `/break-ui` directly.
- Verify installation: `node ~/.gemini/config/plugins/kstack/skills/kstack/scripts/doctor.mjs`

## Checking & Applying Upstream Updates
See [MAINTAINING.md](MAINTAINING.md):
```bash
python3 ~/.gemini/config/plugins/kstack/tools/sync-upstreams.py --check
python3 ~/.gemini/config/plugins/kstack/tools/sync-upstreams.py --apply
```
