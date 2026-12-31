# Deploy Runbook — Teleion Labs Public Index & Multi-Surface Release

> **Release Scope:** `index.teleionlabs.com` v2.1 (Cloudflare Worker + 7 machine endpoints + `/health`), `teams.teleionlabs.com` (schema-exact merge packs for `agent-index.json`, `templates.json`, and `muse-prompts.json`), `git.teleionlabs.com` (Forgejo mirror), and `share.teleionlabs.com` (R2 interactive preview drop).  
> **Clean-Room & Privacy Posture:** Zero PII, zero hardcoded local home paths, zero external CDNs, zero jam game source code, MLS Grid AI Use Addendum §§ 1(d) & 3 compliant.

---

## 0. Pre-Flight Rebuild, Self-Test & Dual Sanitization Gate

Run from the root of this release bundle directory (`./`):

```bash
# 1. Regenerate all JSON/text/Worker payloads and validate 100% live schema fidelity
python3 build_public_index_bundle.py --self-test

# 2. Verify local HTTP server, ETag/304, headers, and path-traversal protection
python3 serve_public_index.py --self-test

# 3. Verify Cloudflare Worker syntax
node --check ./index_teleionlabs_com/worker.js

# 4. Run BOTH strict sanitizers (require 0 blocks, 0 warns, 0 path leaks)
../teleion-infra-core/teleion-infra-rs/target/release/teleion-infra-rs sanitize . --strict-paths --json
python3 ../github-teleion-publisher/sanitizer.py . --strict-paths
```

Optional local visual preview:

```bash
python3 serve_public_index.py --port 8860
# Open http://127.0.0.1:8860/
```

---

## 1. Deploy `index.teleionlabs.com` (Cloudflare Worker)

Always pin `WRANGLER_LOG_PATH` and IPv4-first DNS resolution (prevents Wrangler `4.156+` `/dev/null` EEXIST crashes and IPv6 timeouts):

```bash
mkdir -p /tmp/wrangler-logs
WRANGLER_LOG_PATH=/tmp/wrangler-logs \
NODE_OPTIONS=--dns-result-order=ipv4first \
npx wrangler deploy --config ./index_teleionlabs_com/wrangler.toml
```

Served routes on `https://index.teleionlabs.com`:
- `GET /` and `GET /index.txt` (`text/plain; charset=utf-8`)
- `GET /index.json` (`schema_id: "teleion.master_index.v2"`, `release_version: "2.1.0"`, 8 surfaces, 21 endpoints, 21 capabilities, 15 use cases, 41 feed slugs)
- `GET /systems.json` (11 generalized MIT system blueprints with live HTTP-200 `github.com/ThatAITechGuy/teleion-*` `repository_url` links + 17-repo MIT catalog)
- `GET /remix-recipes.json` (`schema_id: "teleion.remix_recipes.v1"`, 10 zero-placeholder runnable typed pipeline remix chains: 5 developer + 5 SMB/cross-team with bilingual `es`/`tl` summaries)
- `GET /prompts.json` (weighted spintax grammar, 10 epistemic lenses, 6 registers, 6 frames, 6 languages, 4 samplers, V1–V7 gates, Frame-0 hooks)
- `GET /optics-standards.json` (`AP-R01`–`AP-R17`, exact `F90 <= 0.88` formula, Pass 1→5 ladder, 8 multi-style allowances)
- `GET /game-design-blueprints.json` (clean-room systems & 12-agent studio governance, zero game code)
- `GET /health` (route manifest + SHA-256 ETag table)

---

## 2. Merge Additions Into `teams.teleionlabs.com`

Each pack in `./teams_teleionlabs_com/` matches the live production schema key-for-key with zero ID collisions:

| Local Merge Pack | Live Production Target | Target Array | Additions |
|---|---|---|---:|
| `teams_teleionlabs_com/agent_index_additions.json` | `https://teams.teleionlabs.com/agent-index.json` | `showcases_and_kits` | `+11` (10 → 21) |
| `teams_teleionlabs_com/templates_additions.json` | `https://teams.teleionlabs.com/templates.json` | `templates` | `+6` (14 → 20) |
| `teams_teleionlabs_com/muse_prompts_additions.json` | `https://teams.teleionlabs.com/muse-prompts.json` | `agents` (`+new_system_ideas_additions`) | `+6` (12 → 18) |

Safe deterministic merge snippet (run inside your `teams.teleionlabs.com` worker source repo):

```bash
python3 -c '
import json
def merge(base_path, add_path, key):
    base = json.load(open(base_path))
    add = json.load(open(add_path))
    seen = {x["id"] for x in base[key]}
    added = 0
    for item in add[key]:
        if item["id"] not in seen:
            base[key].append(item)
            seen.add(item["id"])
            added += 1
    with open(base_path, "w") as f:
        json.dump(base, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print(f"{base_path}: +{added} -> total {len(base[key])}")

merge("./data/agent-index.json", "./teams_teleionlabs_com/agent_index_additions.json", "showcases_and_kits")
merge("./data/templates.json", "./teams_teleionlabs_com/templates_additions.json", "templates")
merge("./data/muse-prompts.json", "./teams_teleionlabs_com/muse_prompts_additions.json", "agents")
'
```

Then deploy the updated `teams.teleionlabs.com` Worker using the same `WRANGLER_LOG_PATH=/tmp/wrangler-logs` and `NODE_OPTIONS=--dns-result-order=ipv4first` flags.

---

## 3. Mirror to `git.teleionlabs.com` (Forgejo) & `share.teleionlabs.com` (R2 Sandbox)

### A. Forgejo (`git.teleionlabs.com`)
```bash
git init && git add .
git commit -m "Release Teleion Public Index v2 + Teams merge packs"
git remote add origin https://git.teleionlabs.com/teleion-labs/teleion-public-index-release.git
git push -u origin main
```

### B. Interactive Preview Sandbox (`share.teleionlabs.com`)
Publish `./Teleion-Public-Index-Preview.html` (100% self-contained single-file HTML, zero external CDNs) to `POST https://share.teleionlabs.com/api/publish` (Bearer token) or `POST https://git.teleionlabs.com/mcp` so reviewers can inspect the live interactive portal directly on the origin-isolated R2 sandbox (`https://teleion-labs-share.ta-amps.workers.dev/run/{id}/`).

---

## 4. Live Post-Deploy Verification (`curl`)

```bash
for route in "/" "/index.json" "/systems.json" "/remix-recipes.json" "/prompts.json" "/optics-standards.json" "/game-design-blueprints.json" "/health"; do
  echo "=== $route ==="
  curl -fsSI "https://index.teleionlabs.com${route}" | grep -iE '^(http/|content-type|etag|access-control-allow-origin|strict-transport-security|x-content-type-options)'
done

# Confirm exact v2 counts on live index.json
curl -fsS https://index.teleionlabs.com/index.json | python3 -c '
import json, sys
d = json.load(sys.stdin)
print("schema:", d["schema_id"], "surfaces:", len(d["surfaces"]),
      "endpoints:", len(d["machine_endpoints"]), "capabilities:", len(d["capabilities"]),
      "use_cases:", len(d["use_cases"]), "feeds:", len(d["feed_slugs_41"]))
'
```
