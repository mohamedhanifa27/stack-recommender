# stack-recommender

**Stop guessing which AI skills, subagents, repos, or prompt keywords you already have installed.**

`stack-recommender` is a **portable, offline, zero-dependency** Antigravity plugin + dedicated subagent (`stack-scout`) that indexes your **real local setup** (every global skill, plugin skill, subagent, MCP server, local GitHub repo, app, Python venv, and optional 3,000+ AAS skill index) and recommends the exact right tools and prompt keywords for **any** project you open — web, mobile, backend, AI/ML, science, security, games, 3D, video, animation, content creation, or education.

---

## Why Use This Instead of Other Skill Lists or Routers?

Once you install more than ~50–100 skills across plugins, Antigravity truncates the `<skills>` block to protect context limits. That means you silently lose visibility into most of the tools sitting on your own machine.

Here is how `stack-recommender` compares to typical alternatives:

| Approach | Reads Your *Real* Installed Setup? | Detects Project Stack Automatically? | Offline & Zero Dependencies? | Respects Disabled Plugins? | Covers Repos, Apps, Venvs & MCPs? | Speed & Context Cost |
|---|---|---|---|---|---|---|
| **Built-in `<skills>` list alone** | Partial *(truncated when over budget)* | No | Yes | Yes | Skills only | Fast, misses most skills |
| **Static Markdown catalogs / awesome-lists** | No *(goes stale the day you install/remove tools)* | No | Yes | No | Rarely | Manual reading, high token cost |
| **Vector / RAG / embedding routers** | Sometimes | Rarely | Usually needs local LLM / API key | No | Rarely | Slow cold start (seconds) + heavy deps |
| **Cloud skill marketplaces / SaaS search** | No *(shows public catalogs, not your PC)* | No | No *(requires network)* | No | No | Suggests things you haven't installed |
| **`stack-recommender`** | **Yes — live local filesystem scan + auto-reindex** | **Yes (`--project <dir>`)** | **Yes — pure Python 3.10+ stdlib** | **Yes (`config.json` + `plugin.json`)** | **Yes — all of them** | **~84 ms warm · tiny prompt footprint** |

### What Makes It Practically Different
1. **Honest inventory, zero hallucinations:** It never recommends imaginary skill names or tools you removed. It also reads both `config.json` overrides and `plugin.json` `disabled` flags, marking disabled/on-demand plugins as `[OFF/ON-DEMAND]`.
2. **Real BM25 / IDF ranking + domain guardrails:** Rare technical terms (`recastnavigation`, `qremeshify`, `pixelfx`, `manim`) naturally outrank generic words (`ai`, `code`, `app`). Built-in mismatch suppression stops e.g. React Native/CSS animation skills from hijacking Blender 3D rigging queries.
3. **Never goes stale:** Compares watched directory `mtime` fingerprints against `index.json` automatically on every search — install or delete a plugin/repo and the next search picks it up with zero manual commands.
4. **Full stack, not just skills:** Surfaces **Skills + Subagents (`TypeName`) + Local Repos + Apps + Python Venvs + MCP Servers + Ready-to-Type Prompt Keywords** in one output.
5. **Privacy-first by design:** Runs 100% offline with zero telemetry, zero network calls, and `index.json` + `config.local.json` excluded via `.gitignore` so your private machine paths never leak into Git.
6. **Cross-platform & hackable:** One readable Python file (`scripts/recommend.py`), works on Windows, macOS, and Linux, and takes 10 seconds to customize without compiling anything.

---

## Architecture

```mermaid
flowchart LR
    U["Your Task / New Project"] --> R["rules/AGENTS.md or stack-scout"]
    R --> S["scripts/recommend.py"]
    S --> D["Project Detector (--project)"]
    S --> I["Auto-Reindexed index.json (mtime check)"]
    I --> L1["~/.gemini/config/skills & plugins"]
    I --> L2["Agents & MCP configs"]
    I --> L3["Optional: Local Repos, Apps, Venvs & AAS"]
    D --> B["BM25 / IDF Ranker + Domain Expansion"]
    I --> B
    B --> O["Skills · Subagents · Repos/Tools · Prompt Keywords · Caveats"]
```

---

## What's Inside

```text
stack-recommender/
├── plugin.json                        # Antigravity plugin manifest
├── rules/AGENTS.md                    # Lightweight global auto-router rule
├── agents/stack-scout.md              # Read-only recommender subagent (model: flash)
├── skills/stack-recommender/SKILL.md  # On-demand recommender skill
├── scripts/recommend.py               # Zero-dep offline BM25 indexer & CLI
├── config.example.json                # Optional template for local repos/apps/venvs
├── .gitignore                         # Excludes index.json, config.local.json, caches
├── LICENSE                            # MIT
└── README.md
```

---

## Installation

### Windows (PowerShell)
```powershell
git clone https://github.com/mohamedhanifa27/stack-recommender.git "$HOME\.gemini\config\plugins\stack-recommender"
```

### macOS / Linux
```bash
git clone https://github.com/mohamedhanifa27/stack-recommender.git ~/.gemini/config/plugins/stack-recommender
```

**Requirements:** Python 3.10+ (standard library only — no `pip install` needed).

Restart Antigravity after cloning so the plugin, rule, skill, and `stack-scout` subagent load globally.

---

## Optional: Index Your Local Repos, Apps, Venvs & AAS Catalog

Out of the box, `stack-recommender` automatically discovers everything inside `~/.gemini/config/` (global skills, plugin skills, subagents, MCP servers, and disabled plugin states).

To **also** index your cloned GitHub repos, local apps, Python venvs, CLI tools, caveats, or an optional `agentic-awesome-skills` (`skills_index.json`), choose either option:

### Option A — `config.local.json` (recommended, gitignored)
Copy `config.example.json` to `config.local.json` in the plugin folder and edit your paths:

```json
{
  "reposDir": "/path/to/your/cloned/repos",
  "appsDir": "/path/to/your/local/apps",
  "venvsDir": "/path/to/your/python/venvs",
  "aasIndexPath": "/path/to/agentic-awesome-skills/skills_index.json",
  "extraTools": [
    {
      "name": "ffmpeg",
      "description": "FFmpeg CLI for video/audio encoding, scaling, trimming & muxing.",
      "path": "ffmpeg",
      "caveat": ""
    }
  ],
  "repoHints": {
    "my-repo": ["Short description of what this repo does", "extra search keywords"]
  },
  "knownApps": {},
  "knownVenvs": {},
  "caveats": {
    "some-skill": "Requires WSL2 on Windows."
  }
}
```

### Option B — Environment Variables
- `ANTIGRAVITY_CONFIG_DIR` *(defaults to `~/.gemini/config`)*
- `ANTIGRAVITY_REPOS_DIR`
- `ANTIGRAVITY_APPS_DIR`
- `ANTIGRAVITY_VENVS_DIR`
- `ANTIGRAVITY_AAS_INDEX`

---

## Detailed Usage Guide

### 1. Automatic (Just Start Working in Any Project)
Open any workspace in Antigravity and describe your task normally:
- *"Build a 2D pixel-art platformer in Godot"*
- *"Make an animated explainer reel about neural networks with voiceover"*
- *"Create a Next.js SaaS dashboard with Postgres auth and Playwright tests"*

Because `rules/AGENTS.md` is active globally, Antigravity runs `recommend.py` instead of guessing from the truncated `<skills>` block and gives you a concise **Recommended Stack** note (skills, subagents, repos/tools, and prompt keywords) — while staying quiet on tiny follow-ups like `"ok"` or `"fix that typo"`.

### 2. Ask `stack-scout` Directly (Best for Big / Multi-Pillar Projects)
For projects that combine multiple domains, invoke the dedicated read-only `stack-scout` subagent right in chat:

```text
Ask stack-scout what skills, agents, repos, and keywords I should use to build a 3D Blender character showcase video with a custom soundtrack and a landing page.
```

`stack-scout` runs focused searches per pillar and returns:
- **Detected Project Type & Stack**
- **Top Skills** (exact `SKILL.md` path + why it fits)
- **Top Subagents** (`TypeName` to delegate to)
- **Local Repos / Apps / Venvs / MCPs**
- **Ready-to-Use Prompt Keywords**
- **On-Demand AAS Matches** (when `--aas` finds gaps)
- **Caveats / Gaps** (OS/WSL2 limits, disabled plugins, missing engines)

### 3. Direct CLI Usage (Terminal / Scripts)

**Windows PowerShell:**
```powershell
# Search for any task (auto-builds or refreshes index.json)
python "$HOME\.gemini\config\plugins\stack-recommender\scripts\recommend.py" search "3D action RPG in Godot with pixel explosions" --project "C:\path\to\game" --aas

# Show more/fewer skills (default: 8)
python "$HOME\.gemini\config\plugins\stack-recommender\scripts\recommend.py" search "FastAPI backend with Redis" --top 5

# Structured JSON output (for scripts, bots, or editors)
python "$HOME\.gemini\config\plugins\stack-recommender\scripts\recommend.py" search "Next.js SaaS dashboard" --json

# Skip mtime auto-reindex check (slightly faster in tight loops)
python "$HOME\.gemini\config\plugins\stack-recommender\scripts\recommend.py" search "blender rigging" --no-auto-index

# Show inventory counts & disabled plugins
python "$HOME\.gemini\config\plugins\stack-recommender\scripts\recommend.py" stats

# Force a full rebuild of index.json
python "$HOME\.gemini\config\plugins\stack-recommender\scripts\recommend.py" index
```

**macOS / Linux:** replace `python "$HOME\...` with `python3 "$HOME/...` using forward slashes.

### Real Example Output
Tested against a real **737-item** local setup (`519` skills, `157` subagents, `44` repos, `9` MCPs, `3` apps, `2` venvs, `3` CLIs) — **84 ms** warm runtime:

```text
[GAME/GODOT] Keywords: pixelfx, three-d-body-animation, sculta, godot-gdextension-specialist, godot-shader-specialist, godot-specialist, Sky3D, recastnavigation
  Skills: pixelfx, three-d-body-animation, sculta, three-d-modeling
  Agents: godot-gdextension-specialist, godot-shader-specialist, godot-specialist, godot-csharp-specialist
  Repos:  Sky3D, recastnavigation, pixelfx, sculta, QRemeshify
  Tools:  MaterialMaker, QRemeshify, blender-5.1

[VIDEO/EDU] Keywords: stick-figure, acestep-songwriting, hyperframes, audio-director, sound-designer, claude-animation-skills, lemo-opuscar
  Skills: stick-figure, acestep-songwriting, hyperframes, acestep
  Agents: audio-director, sound-designer
  Repos:  claude-animation-skills, lemo-opuscar, hyperframes, anidoodle, ACE-Step-1.5
  Tools:  manim-audio, Handy, ffmpeg-9.1

[WEB/SAAS] Keywords: e2e-testing, postgres-patterns, fastapi-patterns, a11y-architect, architect, code-reviewer, ui-ux-pro-max-skill
  Skills: e2e-testing, postgres-patterns, fastapi-patterns, frontend-patterns
  Agents: a11y-architect, architect, code-reviewer
  Repos:  ui-ux-pro-max-skill

[SECURITY/RE] Keywords: reverse-engineer-anything, android-clean-architecture, compose-preview, security-engineer, kotlin-reviewer, rea, AgentShield
  Skills: reverse-engineer-anything, android-clean-architecture, compose-preview, security-audit
  Agents: security-engineer, kotlin-reviewer, analytics-engineer, devops-engineer
  Repos:  rea, AgentShield, SkillSpector, agentic-awesome-skills, ECC
```

---

## Project Stack Auto-Detection (`--project <dir>`)

Currently detects signals from root project files automatically (read-only):

- **Game / 3D:** Godot 4 (`project.godot`), Unreal Engine (`*.uproject`), Unity (`Assets/` + `ProjectSettings/`), Blender (`*.blend`), Three.js, Phaser
- **Web / Video:** Next.js, React, Vue, Nuxt, Angular, Vite, NestJS, Remotion, Playwright, Electron, Prisma, Firebase
- **Mobile:** Flutter / Dart (`pubspec.yaml`), Android / Kotlin (`build.gradle*`), React Native
- **Backend / Systems:** Rust (`Cargo.toml`), Go (`go.mod`), Java / Spring (`pom.xml`), C++ (`CMakeLists.txt` / `*.cpp`), Python (`pyproject.toml` / `requirements.txt` incl. FastAPI, Django, Manim, PyTorch, RDKit, librosa, rembg, pytest)
- **Planning & Knowledge:** GSD (`.planning/`), Obsidian Vault (`.obsidian/`), Docs / Notes (`*.md`)

---

## Customizing It for Your Workflow

Everything lives in `scripts/recommend.py` (no build step):
- **Add domain synonyms:** extend `SYNONYM_GROUPS` with `(trigger_words, boosted_tool_names)` tuples.
- **Add project detectors:** add a file/dependency check inside `detect_project_signals()`.
- **Add repo descriptions or caveats:** put them in your gitignored `config.local.json` so pulling updates never overwrites your personal notes.

---

## Updating & Uninstalling

```bash
# Update
git -C ~/.gemini/config/plugins/stack-recommender pull

# Uninstall
rm -rf ~/.gemini/config/plugins/stack-recommender
```

*(On Windows PowerShell: `Remove-Item -Recurse -Force "$HOME\.gemini\config\plugins\stack-recommender"`.)*

---

## Security & Privacy

- **Zero network calls** — works completely air-gapped.
- **Read-only** — never edits your project, installs packages, or modifies configs (writes only its own local `index.json`).
- **Safe for public forks** — `.gitignore` excludes `index.json`, `config.local.json`, and `__pycache__/`.

## Roadmap (Optional v2 Ideas)
- Native Antigravity `hooks.json` (`SessionStart` + debounced `PreInvocation` on `invocationNum == 0`) for automatic inline recommendation cards without relying on rule adherence.
- Optional single-binary Rust port for sub-5 ms hook invocations and parallel indexing across 10,000+ skills.

## License

[MIT](LICENSE)
