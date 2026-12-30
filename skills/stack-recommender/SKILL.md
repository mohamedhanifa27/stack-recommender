---
name: stack-recommender
description: Recommend the best installed skills, subagents, GitHub repos, local apps, Python venvs, MCP servers, optional AAS skills, and exact trigger keywords for any project or task across any domain (games, 3D, video, content, education, web, mobile, backend, AI/ML, science, security). Use whenever starting a new project, switching domains, or asking "which skills/repos/tools/keywords should I use?".
---

# stack-recommender

Use the portable offline inventory engine (`scripts/recommend.py`) to recommend exact, verified tools for **any** task in **any** Antigravity project — never rely on the truncated `<skills>` prompt block alone.

## Quick Run

Windows PowerShell:
```powershell
python "$HOME\.gemini\config\plugins\stack-recommender\scripts\recommend.py" search "<task>" --project "<workspace_dir>" --aas --top 8
python "$HOME\.gemini\config\plugins\stack-recommender\scripts\recommend.py" stats
python "$HOME\.gemini\config\plugins\stack-recommender\scripts\recommend.py" index
```

macOS / Linux / bash:
```bash
python3 "$HOME/.gemini/config/plugins/stack-recommender/scripts/recommend.py" search "<task>" --project "<workspace_dir>" --aas --top 8
```

For multi-pillar projects (e.g., game + soundtrack + launch trailer + marketing site), invoke the **`stack-scout`** subagent or run one focused `search` per pillar.

## Output Format (Keep It Crisp)

1. **Detected Project Type & Stack** (when `--project` is passed)
2. **Skills to Activate** (name, exact path, 1-line reason)
3. **Subagents to Use** (`TypeName`, when to invoke)
4. **Local Repos / Apps / Venvs / MCPs** (exact paths)
5. **Ready-to-Use Prompt Keywords**
6. **Optional AAS / Gaps / Caveats** (only when genuinely useful)

Read-only: never install, download, or modify anything during recommendation unless asked.
