#!/usr/bin/env python3
"""Report modeled source loading, not measured native-session tokens.

Counts use UTF-8 bytes and str.split() words, including frontmatter. Route files
are counted once. The always-on skill catalog (each skill's name and description
together) is reported separately: platform catalog serialization, project files,
user rules, tool outputs and repeated reads vary.
"""
from __future__ import annotations

import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILLS = "src/codex/skills/"
ENTRYPOINTS = {
    "codex": ["src/codex/agents-blocks/work-governance.md",
              "src/codex/agents-blocks/grill-with-docs.md"],
    "grok": ["src/grok/rules/personal-agent-harness.md"],
    "omp": ["src/omp/agents-blocks/personal-agent-harness.md"],
}
ROUTES = {
    "known_implementation": ["work-governance/SKILL.md",
                             "work-governance/references/completion.md"],
    "implementation_with_scratch": ["work-governance/SKILL.md",
                                    "work-governance/references/completion.md",
                                    "work-governance/references/development-scratch.md"],
    "known_investigation": ["work-governance/SKILL.md"],
    "direct_review_cold": ["independent-review/SKILL.md",
                           "work-governance/references/completion.md"],
    "repair_review_reuse": ["independent-review/SKILL.md"],
    "commit_reuse": ["pre-commit-review/SKILL.md"],
    "commit_cold": ["pre-commit-review/SKILL.md",
                    "work-governance/references/completion.md"],
    "unfamiliar_implementation": ["work-governance/SKILL.md", "project-adapter/SKILL.md",
                                  "work-governance/references/completion.md"],
}
ASSUMPTIONS = {
    "known_implementation": "Current project authority is supplied; no unresolved decision, recovery, independent-review trigger or scratch artifact operation.",
    "implementation_with_scratch": "Known project implementation creates or cleans development scratch; the operational reference is loaded on demand.",
    "known_investigation": "Current project authority is supplied; read-only investigation without a specialist role.",
    "direct_review_cold": "Direct specialist request; current project authority supplied; completion rules absent from context.",
    "repair_review_reuse": "Direct repair review; completion rules and original findings/baseline already available and current.",
    "commit_reuse": "Direct commit request; completion rules plus candidate-bound review and post-repair evidence already available.",
    "commit_cold": "Direct commit request; completion rules absent; additional checks are determined from candidate evidence.",
    "unfamiliar_implementation": "Discover authority first; after discovery no prior-decision search or other specialist is needed. Discovery output is excluded.",
}


def measure(root: Path, paths: list[str]) -> dict:
    paths = list(dict.fromkeys(paths))
    texts = [(root / path).read_text(encoding="utf-8") for path in paths]
    return {"files": paths, "file_count": len(paths),
            "words": sum(len(text.split()) for text in texts),
            "bytes": sum(len(text.encode("utf-8")) for text in texts)}


def build_report(root: Path = ROOT) -> dict:
    platforms = {}
    for platform, entrypoints in ENTRYPOINTS.items():
        routes = {}
        for name, relatives in ROUTES.items():
            result = measure(root, entrypoints + [SKILLS + path for path in relatives])
            available = ([SKILLS + "work-governance/references/completion.md"]
                         if name in {"repair_review_reuse", "commit_reuse"} else [])
            result.update(assumptions=ASSUMPTIONS[name],
                          already_available_files=available,
                          selected_plus_available_words=measure(root, result["files"] + available)["words"])
            routes[name] = result
        platforms[platform] = {"entrypoints": measure(root, entrypoints), "routes": routes}
    # A skill's name and description both load before any routing decision, so
    # the catalog budget counts both. See "Bounded instruction loading" in the
    # adapter contract.
    catalog: list[str] = []
    for path in sorted((root / SKILLS).glob("*/SKILL.md")):
        text = path.read_text(encoding="utf-8")
        fields: list[str] = []
        for field in ("name", "description"):
            match = re.search(rf"(?m)^{field}:\s*(.+)$", text)
            if match:
                fields.append(match.group(1).strip("\"'"))
        catalog.append(" ".join(fields))
    return {"measurement": "modeled selected source files; not whole-session context or native tokens",
            "catalog_words": sum(len(value.split()) for value in catalog),
            "platforms": platforms}


if __name__ == "__main__":
    print(json.dumps(build_report(), indent=2))
