# Stack Recommender Auto-Router (All Projects)

Whenever the user opens **any** Antigravity project/workspace (web, mobile, backend, AI/ML, science, security, game, 3D, video, content, education, docs) and starts a **new project or distinct major task** — or asks *"what skills/repos/keywords should I use?"* — run the local recommender (or invoke `stack-scout`) instead of guessing from the truncated `<skills>` block:

```powershell
python "~/.gemini/config/plugins/stack-recommender/scripts/recommend.py" search "<concise task summary>" --project "<active workspace root if any>" --aas
```

*(Note: on PowerShell 5.1, expand `~` to `$HOME` or `$env:USERPROFILE`.)*

Present a **short, scannable "Recommended Stack" note (max 6–10 lines)** showing only the strongest verified matches:
- **Skills** (exact name + trigger)
- **Subagents** (exact `TypeName` when delegation helps)
- **Repos / Apps / Venvs / MCPs** (only if relevant)
- **Prompt keywords** the user can type to activate them cleanly

Skip the note on tiny 1-line follow-ups, pure factual Q&A, or after already surfacing it for the same task. The script auto-reindexes whenever watched folders change.
