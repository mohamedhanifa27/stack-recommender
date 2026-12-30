#!/usr/bin/env python3
"""Portable offline recommender for Antigravity skills, subagents, repos, apps, venvs & MCPs.

Zero external dependencies (Python 3.10+ stdlib). Zero network access.
Cross-platform (Windows, macOS, Linux). Auto-reindexes when watched folders change.

Optional overrides:
  - Environment variables:
      ANTIGRAVITY_CONFIG_DIR   (default: ~/.gemini/config)
      ANTIGRAVITY_REPOS_DIR    (optional folder of local GitHub repos)
      ANTIGRAVITY_APPS_DIR     (optional folder of local apps)
      ANTIGRAVITY_VENVS_DIR    (optional folder of Python venvs)
      ANTIGRAVITY_AAS_INDEX    (optional path to skills_index.json)
  - Optional gitignored `config.local.json` beside plugin root for machine-specific
    paths, repoHints, knownApps, knownVenvs, extraTools, and caveats.

Commands:
  index                              Force-rebuild local index.json
  stats                              Print counts of indexed items
  search "<query>" [--project DIR] [--top N] [--aas] [--json] [--no-auto-index]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
from collections import Counter
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent
PLUGIN_ROOT = HERE.parent
INDEX_PATH = PLUGIN_ROOT / "index.json"
LOCAL_CFG_PATH = PLUGIN_ROOT / "config.local.json"

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "can", "do", "for",
    "from", "get", "have", "how", "i", "in", "into", "is", "it", "make", "me",
    "my", "need", "new", "of", "on", "or", "our", "out", "please", "project",
    "should", "so", "some", "that", "the", "this", "to", "use", "using", "want",
    "what", "which", "with", "work", "you", "your", "build", "create", "app",
    "tool", "tools", "best", "good", "help", "like", "based", "also", "all",
    "ai", "code", "dev", "software", "file", "files",
}

# Domain synonym & keyword expansion across all project natures.
SYNONYM_GROUPS: list[tuple[set[str], list[str]]] = [
    ({"video", "reel", "reels", "shorts", "tiktok", "promo", "trailer", "launch", "film", "movie", "clip", "mp4", "render", "captions", "subtitle", "edit"},
     ["hyperframes", "brag", "video-shotcraft", "lemo-opuscar", "anidoodle", "papercraft", "remotion", "ffmpeg", "motion", "storyboard", "zach-d-films", "kurzgesagt", "vox", "kling"]),
    ({"animation", "animate", "animated", "motion", "cartoon", "explainer", "doodle", "sketch", "hand-drawn", "stop-motion", "origami", "paper"},
     ["anidoodle", "papercraft", "lemo-opuscar", "video-shotcraft", "hyperframes", "claude-animation", "zach-d-films", "kurzgesagt", "vox", "stick-figure", "dan-koe", "motion-patterns"]),
    ({"game", "gamedev", "gaming", "fps", "rpg", "platformer", "indie", "playable", "gameplay", "npc", "pathfinding", "navmesh", "combat", "level", "quest", "loot", "prototype"},
     ["game-prototype", "game-design-system", "game-code-review", "gdd", "gameplay-programmer", "game-designer", "level-designer", "joltphysics", "recastnavigation", "effekseer", "ozz-animation", "meshoptimizer", "fastnoise2"]),
    ({"pixel", "pixelart", "sprite", "spritesheet", "vfx", "particle", "particles", "explosion", "spell", "retro", "ps1", "ps2", "2d"},
     ["pixelfx", "effekseer", "sprite", "particles"]),
    ({"godot", "gdscript", "gdextension", "tscn"},
     ["godot-specialist", "godot-gdscript-specialist", "godot-csharp-specialist", "godot-shader-specialist", "godot-gdextension-specialist", "sky3d", "terrain3d", "godot_voxel"]),
    ({"unity", "urp", "hdrp", "dots", "ecs", "addressables", "monobehaviour"},
     ["unity-specialist", "unity-dots-specialist", "unity-ui-specialist", "unity-shader-specialist", "unity-addressables-specialist", "csharp"]),
    ({"unreal", "ue5", "ue", "blueprint", "gas", "umg", "niagara", "metahuman"},
     ["unreal-specialist", "ue-blueprint-specialist", "ue-gas-specialist", "ue-replication-specialist", "ue-umg-specialist", "effekseerforue", "rgbmocapmetahuman"]),
    ({"3d", "blender", "mesh", "rig", "rigging", "sculpt", "retopo", "remesh", "quad", "texture", "pbr", "material", "shader", "cycles", "lookdev", "lighting", "character", "face"},
     ["blender-mcp", "blender-5.1", "procedural-blender-animation", "three-d-modeling", "three-d-rigging", "three-d-character-modeling", "three-d-face-modeling", "three-d-body-animation", "three-d-lookdev", "materialmaker", "qremeshify", "blender-pushdownall", "meshoptimizer", "nobody", "sculta"]),
    ({"audio", "music", "song", "soundtrack", "bgm", "sfx", "sound", "beat", "lyrics", "voice", "tts", "voiceover", "narration", "dubbing", "dictation", "speech", "stt", "whisper", "podcast"},
     ["ace-step", "acestep", "acestep-songwriting", "acestep-simplemv", "acestep-lyrics-transcription", "voicestudio", "handy", "librosa", "audio-director", "sound-designer", "songwriting"]),
    ({"education", "educational", "learn", "learning", "teach", "tutorial", "course", "lesson", "study", "math", "physics", "diagram", "infographic", "slides", "deck", "presentation", "quiz", "notes", "knowledge"},
     ["manim", "manim-video", "manim-audio", "generative_ui", "baoyu-infographic", "frontend-slides", "slideshow", "architecture-diagram", "qmd", "kurzgesagt", "vox", "dan-koe", "stick-figure", "breakdown", "map-route", "papercraft", "anidoodle"]),
    ({"web", "website", "webapp", "frontend", "landing", "saas", "dashboard", "portfolio", "html", "css", "tailwind", "nextjs", "next", "react", "vue", "angular", "vite", "nuxt", "ui", "ux", "design", "typography", "palette"},
     ["ui-ux-pro-max", "taste-skill", "emil-design-eng", "minimalist-skill", "brandkit", "redesign-skill", "stitch-skill", "pick-ui-library", "react-patterns", "nextjs-turbopack", "frontend-patterns", "frontend-a11y", "a11y-architect", "vue-patterns", "angular-developer", "modern-web-guidance"]),
    ({"mobile", "ios", "android", "flutter", "dart", "swift", "swiftui", "kotlin", "compose", "expo", "react-native"},
     ["mobile-native", "apple-design", "write-swift", "animate-expo", "react-native-patterns", "flutter-dart-code-review", "dart-flutter-patterns", "kotlin-patterns", "kotlin-reviewer", "android-clean-architecture", "compose-preview"]),
    ({"backend", "api", "server", "microservice", "rest", "graphql", "database", "db", "sql", "postgres", "mysql", "redis", "prisma", "orm", "auth", "firebase", "fastapi", "django", "spring", "springboot", "nestjs", "rails", "laravel", "go", "golang", "rust", "cpp", "java", "python", "node"},
     ["api-design", "backend-patterns", "postgres-patterns", "database-migrations", "redis-patterns", "prisma-patterns", "fastapi-patterns", "django-patterns", "springboot-patterns", "nestjs-patterns", "golang-patterns", "rust-patterns", "cpp-coding-standards", "python-patterns", "firebase", "architect"]),
    ({"test", "testing", "tdd", "e2e", "playwright", "qa", "bug", "debug", "debugging", "review", "refactor", "cleanup", "perf", "performance", "profile", "flaky"},
     ["tdd-workflow", "tdd-guide", "e2e-testing", "qa-plan", "qa-lead", "systematic-debugging", "gsd-debug", "code-reviewer", "verification-loop", "perf-profile", "refactor-cleaner", "silent-failure-hunter", "pr-test-analyzer", "chrome-devtools"]),
    ({"security", "audit", "vulnerability", "pentest", "exploit", "scan", "skillspector", "agentshield", "secrets", "anti-cheat", "reverse", "decompile", "apk", "binary", "firmware", "electron"},
     ["skill-inspector", "agentshield", "security-audit", "security-engineer", "reverse-engineer-anything", "rea", "gsd-secure-phase", "coderabbit-secure"]),
    ({"content", "social", "instagram", "youtube", "thumbnail", "poster", "flyer", "banner", "carousel", "marketing", "brand", "canva", "image", "background", "rembg", "cutout", "scrape", "transcript", "reddit", "bilibili"},
     ["canva-instagram-post", "canva-thumbnail-maker", "canva-social-media-campaign", "canva-product-ad", "canva-create-flyer", "brandkit", "rembg", "agent-reach", "baoyu-infographic", "kling-ai", "brag", "acestep-thumbnail"]),
    ({"plan", "planning", "roadmap", "milestone", "phase", "architecture", "spec", "prd", "sprint", "ship", "release", "doc", "docs", "documentation", "codemap", "wiki", "notes", "search", "library"},
     ["gsd-new-project", "gsd-plan-phase", "gsd-execute-phase", "gsd-verify-work", "gsd-quick", "planner", "prd", "architect", "code-architect", "context7-mcp", "docs-lookup", "qmd", "doc-updater", "writing-plans", "brainstorming"]),
    ({"science", "bio", "biology", "protein", "structure", "alphafold", "pdb", "chemistry", "molecule", "rdkit", "genomics", "variant", "gene", "paper", "pubmed", "arxiv", "literature", "clinical", "drug", "dataset"},
     ["literature_search_arxiv", "pubmed_database", "paper_finder", "paper_processing", "alphafold3", "pdb_database", "rdkit_general", "chembl_database", "biomolecular_structure_viewer", "citation_checker", "curated_dataset_viewer", "science_overview"]),
    ({"llm", "gemini", "agent", "mcp", "rag", "embedding", "prompt", "eval", "workflow", "automation", "mocap"},
     ["gemini-api-dev", "gemini-embeddings-rag", "gemini-live-api-dev", "mcp-server-patterns", "mcp-app-development", "eval-harness", "google-antigravity-sdk", "hermes-agent"]),
]


def read_text_safe(path: Path, max_bytes: int = 8192) -> str:
    try:
        with path.open("r", encoding="utf-8", errors="replace") as f:
            return f.read(max_bytes)
    except OSError:
        return ""


def load_local_config() -> dict:
    cfg: dict = {}
    if LOCAL_CFG_PATH.exists():
        try:
            cfg = json.loads(read_text_safe(LOCAL_CFG_PATH, 262_144))
        except (ValueError, OSError):
            cfg = {}
    return cfg


def resolve_paths(local_cfg: dict) -> dict[str, Path | None]:
    def opt_path(env_key: str, cfg_key: str, default: Path | None = None) -> Path | None:
        raw = os.environ.get(env_key) or local_cfg.get(cfg_key)
        if raw:
            return Path(os.path.expanduser(str(raw)))
        return default

    config_dir = opt_path("ANTIGRAVITY_CONFIG_DIR", "configDir", Path.home() / ".gemini" / "config")
    assert config_dir is not None
    repos_dir = opt_path("ANTIGRAVITY_REPOS_DIR", "reposDir")
    apps_dir = opt_path("ANTIGRAVITY_APPS_DIR", "appsDir")
    venvs_dir = opt_path("ANTIGRAVITY_VENVS_DIR", "venvsDir")
    aas_default = (repos_dir / "agentic-awesome-skills" / "skills_index.json") if repos_dir else None
    aas_index = opt_path("ANTIGRAVITY_AAS_INDEX", "aasIndexPath", aas_default)
    return {
        "config_dir": config_dir,
        "skills_dir": config_dir / "skills",
        "plugins_dir": config_dir / "plugins",
        "config_json": config_dir / "config.json",
        "mcp_config": config_dir / "mcp_config.json",
        "repos_dir": repos_dir,
        "apps_dir": apps_dir,
        "venvs_dir": venvs_dir,
        "aas_index": aas_index,
    }


def watched_signature(paths: dict[str, Path | None]) -> str:
    """Fast mtime fingerprint across top-level watched directories/files."""
    parts: list[str] = []
    for key in ("skills_dir", "plugins_dir", "config_json", "mcp_config", "repos_dir", "apps_dir", "venvs_dir"):
        p = paths.get(key)
        if p and p.exists():
            try:
                parts.append(f"{key}:{p.stat().st_mtime_ns}")
            except OSError:
                pass
    if LOCAL_CFG_PATH.exists():
        try:
            parts.append(f"local:{LOCAL_CFG_PATH.stat().st_mtime_ns}")
        except OSError:
            pass
    return "|".join(parts)


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    """Minimal stdlib YAML frontmatter parser for SKILL.md and agent .md files."""
    if not text.startswith("---"):
        return {}, text
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?(.*)$", text, re.DOTALL)
    if not m:
        return {}, text
    raw_fm, body = m.group(1), m.group(2)
    meta: dict[str, str] = {}
    lines = raw_fm.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        kv = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if not kv:
            i += 1
            continue
        key, val = kv.group(1).lower(), kv.group(2).strip()
        if val in (">-", ">", "|-", "|", ""):
            buf: list[str] = []
            i += 1
            while i < len(lines) and (lines[i].startswith((" ", "\t")) or not lines[i].strip()):
                if lines[i].strip():
                    buf.append(lines[i].strip())
                i += 1
            meta[key] = " ".join(buf)
            continue
        if len(val) >= 2 and val[0] == val[-1] and val[0] in ('"', "'"):
            val = val[1:-1]
        meta[key] = val
        i += 1
    return meta, body


def load_disabled_plugins(paths: dict[str, Path | None]) -> set[str]:
    disabled: set[str] = set()
    overrides: dict[str, bool] = {}
    config_json = paths["config_json"]
    plugins_dir = paths["plugins_dir"]
    if config_json and config_json.exists():
        try:
            cfg = json.loads(read_text_safe(config_json, 200_000))
            for pname, pval in (cfg.get("plugins") or {}).items():
                if isinstance(pval, dict) and "enabled" in pval:
                    overrides[pname] = bool(pval["enabled"])
        except (ValueError, OSError):
            pass
    if plugins_dir and plugins_dir.exists():
        for pdir in plugins_dir.iterdir():
            if not pdir.is_dir():
                continue
            pname = pdir.name
            if pname in overrides:
                if not overrides[pname]:
                    disabled.add(pname)
                continue
            pj = pdir / "plugin.json"
            if pj.exists():
                try:
                    data = json.loads(read_text_safe(pj, 65536))
                    if data.get("disabled") is True:
                        disabled.add(pname)
                except (ValueError, OSError):
                    pass
    return disabled


def tokenize(text: str) -> list[str]:
    raw = re.findall(r"[a-z0-9][a-z0-9+.#_-]*", text.lower())
    out: list[str] = []
    for tok in raw:
        tok = tok.strip("._-")
        if not tok or len(tok) < 2 or tok in STOPWORDS:
            continue
        out.append(tok)
        if "-" in tok or "_" in tok:
            for part in re.split(r"[-_]+", tok):
                if len(part) >= 2 and part not in STOPWORDS:
                    out.append(part)
    return out


def first_readme_summary(repo_dir: Path) -> str:
    for name in ("README.md", "readme.md", "README.rst"):
        rp = repo_dir / name
        if rp.exists():
            lines = read_text_safe(rp, 4096).splitlines()
            chunks: list[str] = []
            for ln in lines:
                s = ln.strip()
                if not s or s.startswith(("![", "<p", "<img", "<a ", "[![", "---", "```")):
                    continue
                s = re.sub(r"^#+\s*", "", s)
                s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
                chunks.append(s)
                if len(" ".join(chunks)) > 240:
                    break
            return " ".join(chunks)[:260]
    return ""


def build_index(local_cfg: dict | None = None) -> dict:
    local_cfg = local_cfg if local_cfg is not None else load_local_config()
    paths = resolve_paths(local_cfg)
    caveats: dict[str, str] = local_cfg.get("caveats") or {}
    repo_hints: dict[str, list[str]] = local_cfg.get("repoHints") or {}
    known_apps: dict[str, list[str]] = local_cfg.get("knownApps") or {}
    known_venvs: dict[str, list[str]] = local_cfg.get("knownVenvs") or {}
    extra_tools: list[dict] = local_cfg.get("extraTools") or []

    items: list[dict] = []
    disabled_plugins = load_disabled_plugins(paths)

    # 1. Global standalone skills
    skills_dir = paths["skills_dir"]
    if skills_dir and skills_dir.exists():
        for sd in sorted(skills_dir.iterdir()):
            sm = sd / "SKILL.md"
            if not sd.is_dir() or not sm.exists():
                continue
            meta, _ = parse_frontmatter(read_text_safe(sm))
            name = meta.get("name") or sd.name
            items.append({
                "kind": "skill",
                "name": name,
                "source": "global",
                "path": str(sm),
                "description": meta.get("description", "")[:320],
                "trigger": f"/{name}",
                "enabled": True,
                "caveat": caveats.get(name, caveats.get(sd.name, "")),
            })

    # 2. Plugin skills, subagents & MCP servers
    plugins_dir = paths["plugins_dir"]
    if plugins_dir and plugins_dir.exists():
        for pdir in sorted(plugins_dir.iterdir()):
            if not pdir.is_dir():
                continue
            pname = pdir.name
            enabled = pname not in disabled_plugins
            sroot = pdir / "skills"
            if sroot.exists():
                for sd in sorted(sroot.iterdir()):
                    sm = sd / "SKILL.md"
                    if not sd.is_dir() or not sm.exists():
                        continue
                    meta, _ = parse_frontmatter(read_text_safe(sm))
                    name = meta.get("name") or sd.name
                    items.append({
                        "kind": "skill",
                        "name": name,
                        "source": f"plugin:{pname}",
                        "path": str(sm),
                        "description": meta.get("description", "")[:320],
                        "trigger": name,
                        "enabled": enabled,
                        "caveat": caveats.get(name, caveats.get(pname, "")),
                    })
            aroot = pdir / "agents"
            if aroot.exists():
                for af in sorted(aroot.glob("*.md")):
                    meta, _ = parse_frontmatter(read_text_safe(af))
                    name = meta.get("name") or af.stem
                    items.append({
                        "kind": "agent",
                        "name": name,
                        "source": f"plugin:{pname}",
                        "path": str(af),
                        "description": meta.get("description", "")[:320],
                        "trigger": f"invoke_subagent TypeName='{name}'",
                        "enabled": enabled,
                        "caveat": caveats.get(name, caveats.get(pname, "")),
                    })
            pmcp = pdir / "mcp_config.json"
            if pmcp.exists():
                try:
                    mdata = json.loads(read_text_safe(pmcp, 32768))
                    for mname in (mdata.get("mcpServers") or {}).keys():
                        items.append({
                            "kind": "mcp",
                            "name": mname,
                            "source": f"plugin:{pname}",
                            "path": str(pmcp),
                            "description": f"MCP server '{mname}' bundled with plugin '{pname}'.",
                            "trigger": f"MCP:{mname}",
                            "enabled": enabled,
                            "caveat": caveats.get(pname, ""),
                        })
                except (ValueError, OSError):
                    pass

    # 3. Global MCP servers
    mcp_config = paths["mcp_config"]
    if mcp_config and mcp_config.exists():
        try:
            mdata = json.loads(read_text_safe(mcp_config, 32768))
            for mname, mcfg in (mdata.get("mcpServers") or {}).items():
                url = str((mcfg or {}).get("url") or "")
                desc = f"Global MCP server '{mname}'" + (f" ({url})." if url else ".")
                if "blender" in mname.lower():
                    desc = "Live Blender control via MCP (modeling, materials, viewport screenshots, renders)."
                elif "unreal" in mname.lower():
                    desc = f"Live Unreal Engine MCP endpoint ({url or 'localhost'})."
                items.append({
                    "kind": "mcp",
                    "name": mname,
                    "source": "global-mcp",
                    "path": str(mcp_config),
                    "description": desc,
                    "trigger": f"MCP:{mname}",
                    "enabled": True,
                    "caveat": caveats.get(mname, ""),
                })
        except (ValueError, OSError):
            pass

    # 4. Local repos (optional directory)
    repos_dir = paths["repos_dir"]
    if repos_dir and repos_dir.exists():
        for rd in sorted(repos_dir.iterdir()):
            if not rd.is_dir():
                continue
            hint = repo_hints.get(rd.name)
            if hint and len(hint) >= 1:
                desc = hint[0]
                extra = hint[1] if len(hint) >= 2 else ""
            else:
                desc = first_readme_summary(rd)
                extra = ""
            items.append({
                "kind": "repo",
                "name": rd.name,
                "source": "repos",
                "path": str(rd),
                "description": (desc + (" " + extra if extra else "")).strip()[:360],
                "trigger": f"repo:{rd.name}",
                "enabled": True,
                "caveat": caveats.get(rd.name, ""),
            })

    # 5. Optional local apps & Python venvs
    apps_dir = paths["apps_dir"]
    if apps_dir and apps_dir.exists():
        for ad in sorted(apps_dir.iterdir()):
            if not ad.is_dir():
                continue
            info = known_apps.get(ad.name)
            if info and len(info) >= 3:
                desc, apath, kw = info[0], info[1], info[2]
            else:
                desc, apath, kw = f"Local app: {ad.name}", str(ad), ad.name.lower()
            items.append({
                "kind": "app",
                "name": ad.name,
                "source": "apps",
                "path": apath,
                "description": f"{desc} {kw}".strip(),
                "trigger": f"app:{ad.name}",
                "enabled": True,
                "caveat": caveats.get(ad.name, ""),
            })

    venvs_dir = paths["venvs_dir"]
    if venvs_dir and venvs_dir.exists():
        for vd in sorted(venvs_dir.iterdir()):
            if not vd.is_dir():
                continue
            info = known_venvs.get(vd.name)
            if info and len(info) >= 3:
                desc, vpath, kw = info[0], info[1], info[2]
            else:
                desc, vpath, kw = f"Python venv: {vd.name}", str(vd), vd.name.lower()
            items.append({
                "kind": "venv",
                "name": vd.name,
                "source": "venvs",
                "path": vpath,
                "description": f"{desc} {kw}".strip(),
                "trigger": f"venv:{vd.name}",
                "enabled": True,
                "caveat": caveats.get(vd.name, ""),
            })

    # 6. Optional extra CLI tools from config.local.json
    for t in extra_tools:
        if not isinstance(t, dict) or not t.get("name"):
            continue
        items.append({
            "kind": "tool",
            "name": str(t["name"]),
            "source": "global-cli",
            "path": str(t.get("path", "")),
            "description": str(t.get("description", ""))[:320],
            "trigger": str(t.get("trigger", t["name"])),
            "enabled": True,
            "caveat": str(t.get("caveat", "")),
        })

    # Compute document frequencies (IDF) for BM25 ranking
    df: Counter[str] = Counter()
    total_len = 0
    for it in items:
        toks = tokenize(f"{it['name']} {it['name']} {it.get('description', '')} {it.get('source', '')}")
        it["_len"] = len(toks)
        total_len += len(toks)
        for tok in set(toks):
            df[tok] += 1
    avg_len = (total_len / len(items)) if items else 1.0

    counts = Counter(i["kind"] for i in items)
    data = {
        "schemaVersion": 2,
        "signature": watched_signature(paths),
        "counts": dict(counts),
        "total": len(items),
        "avgLen": round(avg_len, 2),
        "df": dict(df),
        "disabled_plugins": sorted(disabled_plugins),
        "items": items,
    }
    INDEX_PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return data


def load_or_build(local_cfg: dict, auto_index: bool = True) -> dict:
    paths = resolve_paths(local_cfg)
    if not INDEX_PATH.exists():
        return build_index(local_cfg)
    try:
        data = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return build_index(local_cfg)
    if auto_index and (data.get("schemaVersion") != 2 or data.get("signature") != watched_signature(paths)):
        return build_index(local_cfg)
    return data


def detect_project_signals(project_dir: Path) -> tuple[list[str], list[str]]:
    if not project_dir.exists() or not project_dir.is_dir():
        return [], []
    labels: list[str] = []
    extra_tokens: list[str] = []

    def has(pattern: str) -> bool:
        return any(project_dir.glob(pattern))

    if (project_dir / "project.godot").exists():
        labels.append("Godot 4")
        extra_tokens += ["godot", "game", "gdscript"]
    if has("*.uproject"):
        labels.append("Unreal Engine")
        extra_tokens += ["unreal", "ue5", "game"]
    if (project_dir / "Assets").is_dir() and (project_dir / "ProjectSettings").is_dir():
        labels.append("Unity")
        extra_tokens += ["unity", "csharp", "game"]
    if has("*.blend"):
        labels.append("Blender 3D")
        extra_tokens += ["blender", "3d"]
    if (project_dir / "pubspec.yaml").exists():
        labels.append("Flutter / Dart")
        extra_tokens += ["flutter", "dart", "mobile"]
    if (project_dir / "build.gradle").exists() or (project_dir / "build.gradle.kts").exists():
        labels.append("Android / Kotlin")
        extra_tokens += ["android", "kotlin", "mobile"]
    if (project_dir / "Cargo.toml").exists():
        labels.append("Rust")
        extra_tokens += ["rust", "backend"]
    if (project_dir / "go.mod").exists():
        labels.append("Go")
        extra_tokens += ["go", "golang", "backend"]
    if (project_dir / "pom.xml").exists() or (project_dir / "build.gradle").exists():
        if "Android / Kotlin" not in labels:
            labels.append("Java / Spring")
            extra_tokens += ["java", "spring", "backend"]
    if (project_dir / "CMakeLists.txt").exists() or has("*.cpp") or has("*.hpp"):
        labels.append("C++")
        extra_tokens += ["cpp", "game", "performance"]
    if (project_dir / "pyproject.toml").exists() or (project_dir / "requirements.txt").exists():
        labels.append("Python")
        extra_tokens += ["python"]
        py_txt = (read_text_safe(project_dir / "pyproject.toml") + " " + read_text_safe(project_dir / "requirements.txt")).lower()
        for pkg, tag in [("fastapi", "fastapi"), ("django", "django"), ("manim", "manim"), ("torch", "ml"), ("rdkit", "rdkit"), ("librosa", "librosa"), ("rembg", "rembg"), ("pytest", "testing")]:
            if pkg in py_txt:
                labels.append(tag)
                extra_tokens.append(tag)
    if (project_dir / "package.json").exists():
        pj = read_text_safe(project_dir / "package.json", 16384).lower()
        labels.append("Node / JS")
        for pkg, tag, extra in [
            ("next", "Next.js", ["nextjs", "react", "web", "ui"]),
            ("react-native", "React Native", ["react-native", "mobile", "expo"]),
            ("react", "React", ["react", "web", "ui"]),
            ("vue", "Vue", ["vue", "web", "ui"]),
            ("nuxt", "Nuxt", ["nuxt", "vue", "web"]),
            ("@angular", "Angular", ["angular", "web"]),
            ("@nestjs", "NestJS", ["nestjs", "backend"]),
            ("three", "Three.js", ["threejs", "3d", "webgl"]),
            ("phaser", "Phaser", ["game", "2d", "pixelfx"]),
            ("remotion", "Remotion", ["video", "remotion", "video-shotcraft"]),
            ("playwright", "Playwright", ["e2e", "testing"]),
            ("prisma", "Prisma", ["prisma", "database"]),
            ("firebase", "Firebase", ["firebase"]),
            ("electron", "Electron", ["desktop", "electron"]),
            ("vite", "Vite", ["vite", "frontend"]),
        ]:
            if f'"{pkg}' in pj or f"/{pkg}" in pj:
                if tag not in labels:
                    labels.append(tag)
                extra_tokens += extra
    if (project_dir / ".planning").is_dir():
        labels.append("GSD-tracked")
        extra_tokens += ["gsd", "planning"]
    if (project_dir / ".obsidian").is_dir():
        labels.append("Obsidian Vault")
        extra_tokens += ["qmd", "notes", "education"]
    if has("*.md") and not labels:
        labels.append("Docs / Notes")
        extra_tokens += ["qmd", "notes", "docs"]
    return labels, extra_tokens


def expand_query(tokens: list[str]) -> set[str]:
    tset = set(tokens)
    boosted: set[str] = set()
    for triggers, targets in SYNONYM_GROUPS:
        if tset & triggers:
            boosted.update(t.lower() for t in targets)
    return boosted


def bm25_score(item: dict, qtokens: list[str], boosted_names: set[str], raw_q: str, df_map: dict[str, int], total_docs: int, avg_len: float) -> float:
    name_l = item["name"].lower()
    desc_l = item.get("description", "").lower()
    src_l = item.get("source", "").lower()
    doc_toks = tokenize(f"{name_l} {name_l} {desc_l} {src_l}")
    tf = Counter(doc_toks)
    dl = max(len(doc_toks), 1)
    k1, b = 1.2, 0.75
    n_docs = max(total_docs, 1)

    score = 0.0
    qset = set(qtokens)

    # BM25 sum over query tokens (rarer tokens carry higher IDF!)
    for qt in qset:
        freq = tf.get(qt, 0)
        if freq == 0:
            continue
        df = df_map.get(qt, 1)
        idf = math.log(1.0 + (n_docs - df + 0.5) / (df + 0.5))
        denom = freq + k1 * (1.0 - b + b * (dl / max(avg_len, 1.0)))
        score += idf * ((freq * (k1 + 1.0)) / denom)

    # Exact & synonym boosts
    if name_l in raw_q and len(name_l) >= 5 and (name_l in qset or "-" in name_l or " " in name_l):
        score += 9.0
    if name_l in boosted_names:
        score += 7.0
    elif any(bt in name_l for bt in boosted_names if len(bt) >= 6):
        score += 4.0

    # Domain-mismatch suppression
    is_3d_blender = bool(qset & {"blender", "rig", "rigging", "sculpt", "remesh", "mesh", "cycles", "lookdev"})
    is_mobile_ui = ("react native" in desc_l or "expo" in desc_l)
    is_reel_skill = ("claude-animation-studio" in src_l)
    wants_video = bool(qset & {"video", "reel", "reels", "short", "shorts", "tiktok", "explainer", "film", "trailer", "promo", "youtube"})
    if is_3d_blender and is_mobile_ui and not (qset & {"expo", "mobile", "react-native"}):
        score -= 12.0
    if is_3d_blender and name_l == "animate" and not (qset & {"css", "ui", "web", "button", "modal"}):
        score -= 10.0
    if is_reel_skill and not wants_video and bool(qset & {"godot", "unity", "unreal", "rpg", "pathfinding", "npc"}):
        score -= 9.0
    if not item.get("enabled", True):
        score *= 0.65
    return round(score, 2)


def search_aas(aas_index: Path | None, qtokens: list[str], boosted_names: set[str], raw_q: str, limit: int = 4) -> list[dict]:
    if not aas_index or not aas_index.exists():
        return []
    try:
        entries = json.loads(aas_index.read_text(encoding="utf-8", errors="replace"))
    except (ValueError, OSError):
        return []
    aas_root = aas_index.parent
    df_stub: dict[str, int] = {}
    qset = set(qtokens)
    scored: list[dict] = []
    for e in entries:
        name = e.get("name") or e.get("id", "")
        desc = (e.get("description") or "")[:240]
        item = {
            "kind": "aas-skill",
            "name": name,
            "source": f"aas:{e.get('category', 'general')}",
            "path": str(aas_root / e.get("path", "")),
            "description": desc,
            "trigger": f"aas:{e.get('id', '')}",
            "enabled": False,
            "caveat": f"On-demand AAS skill (risk: {e.get('risk', 'unknown')}); scan before enabling.",
        }
        sc = bm25_score(item, list(qset), boosted_names, raw_q, df_stub, 500, 30.0)
        if sc >= 8.0:
            item["score"] = sc
            scored.append(item)
    scored.sort(key=lambda x: (-x["score"], x["name"]))
    return scored[:limit]


def suggest_keywords(result: dict) -> list[str]:
    kws: list[str] = []
    seen: set[str] = set()
    for group in ("skills", "agents", "repos"):
        for r in result[group][:3]:
            t = r["name"]
            if t.lower() not in seen:
                seen.add(t.lower())
                kws.append(t)
    return kws[:8]


def cmd_search(args: argparse.Namespace) -> None:
    local_cfg = load_local_config()
    paths = resolve_paths(local_cfg)
    data = load_or_build(local_cfg, auto_index=not args.no_auto_index)

    labels, proj_tokens = ([], [])
    if args.project:
        labels, proj_tokens = detect_project_signals(Path(args.project))

    qtokens = tokenize(args.query) + proj_tokens
    raw_q = (args.query + " " + " ".join(labels)).lower()
    boosted = expand_query(qtokens)
    df_map = data.get("df") or {}
    total_docs = data.get("total") or len(data["items"])
    avg_len = data.get("avgLen") or 25.0

    buckets: dict[str, list[dict]] = {"skill": [], "agent": [], "repo": [], "tool_stack": []}
    for item in data["items"]:
        sc = bm25_score(item, qtokens, boosted, raw_q, df_map, total_docs, avg_len)
        if sc < 2.8:
            continue
        rec = {k: v for k, v in item.items() if k != "_len"}
        rec["score"] = sc
        k = item["kind"]
        if k == "skill":
            buckets["skill"].append(rec)
        elif k == "agent":
            buckets["agent"].append(rec)
        elif k == "repo":
            buckets["repo"].append(rec)
        else:
            buckets["tool_stack"].append(rec)

    top_n = args.top
    result = {
        "query": args.query,
        "project_signals": labels,
        "skills": sorted(buckets["skill"], key=lambda x: (-x["score"], x["name"]))[:top_n],
        "agents": sorted(buckets["agent"], key=lambda x: (-x["score"], x["name"]))[:max(4, top_n // 2 + 1)],
        "repos": sorted(buckets["repo"], key=lambda x: (-x["score"], x["name"]))[:max(5, top_n - 1)],
        "apps_venvs_mcps": sorted(buckets["tool_stack"], key=lambda x: (-x["score"], x["name"]))[:5],
        "aas": search_aas(paths["aas_index"], qtokens, boosted, raw_q, 4) if args.aas else [],
    }
    result["keywords"] = suggest_keywords(result)

    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return

    print(f"=== STACK RECOMMENDER: \"{args.query}\" ===")
    print(f"Detected project stack: {', '.join(labels) if labels else '(none / generic)'}")
    if result["keywords"]:
        print(f"Prompt keywords: {', '.join(result['keywords'])}")

    def show_group(title: str, rows: list[dict]) -> None:
        if not rows:
            return
        print(f"\n[{title}]")
        for r in rows:
            tag = "" if r.get("enabled", True) else " [OFF/ON-DEMAND]"
            cav = f"  ! {r['caveat']}" if r.get("caveat") else ""
            print(f"  - {r['name']}{tag} ({r['source']}, score {r['score']}) -> {r['trigger']}")
            print(f"    {r['description'][:150]}")
            print(f"    path: {r['path']}{cav}")

    show_group("SKILLS", result["skills"])
    show_group("SUBAGENTS", result["agents"])
    show_group("LOCAL REPOS", result["repos"])
    show_group("APPS / VENVS / MCPS / CLIS", result["apps_venvs_mcps"])
    show_group("ON-DEMAND AAS SKILLS", result["aas"])


def main() -> int:
    parser = argparse.ArgumentParser(description="Portable Antigravity stack recommender")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("index", help="Force-rebuild local index.json")
    sub.add_parser("stats", help="Show index counts")
    sp = sub.add_parser("search", help="Recommend skills, agents, repos & keywords")
    sp.add_argument("query", help="Task or project description")
    sp.add_argument("--project", default="", help="Optional project folder to auto-detect")
    sp.add_argument("--top", type=int, default=8, help="Max skills per query")
    sp.add_argument("--aas", action="store_true", help="Also search optional skills_index.json")
    sp.add_argument("--json", action="store_true", help="Output JSON")
    sp.add_argument("--no-auto-index", action="store_true", help="Skip mtime freshness check")

    args = parser.parse_args()
    local_cfg = load_local_config()
    if args.cmd == "index":
        data = build_index(local_cfg)
        print(f"Indexed {data['total']} items -> {INDEX_PATH}")
        print(f"Counts: {data['counts']}")
        if data["disabled_plugins"]:
            print(f"Disabled/on-demand plugins: {', '.join(data['disabled_plugins'])}")
    elif args.cmd == "stats":
        data = load_or_build(local_cfg)
        print(f"Total indexed: {data['total']} | Counts: {data['counts']} | Disabled: {data['disabled_plugins']}")
    elif args.cmd == "search":
        cmd_search(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
