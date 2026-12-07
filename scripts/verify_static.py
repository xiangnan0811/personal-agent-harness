#!/usr/bin/env python3
"""Validate catalog structure, payload ownership and acceptance delivery."""

from __future__ import annotations

import json
import os
import re
import stat
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "harness" / "manifest.json"
OMP_MANIFEST = ROOT / "harness" / "omp-manifest.json"
AGY_MANIFEST = ROOT / "harness" / "agy-manifest.json"
PI_MANIFEST = ROOT / "harness" / "pi-manifest.json"
CLAUDE_MANIFEST = ROOT / "harness" / "claude-manifest.json"
LIVE_SCENARIOS = ROOT / "harness" / "live-scenarios.json"
CROSS_TOOL_CONTRACT = ROOT / "docs" / "contracts" / "cross-tool-adapter.md"
CROSS_TOOL_SCENARIOS = ROOT / "harness" / "cross-tool-acceptance.json"

OMP_REVIEW_SOURCE = "src/omp/agents-blocks/personal-agent-harness.md"
AGY_REVIEW_SOURCE = "src/agy/agents-blocks/personal-agent-harness.md"
PI_REVIEW_SOURCE = "src/pi/agents-blocks/personal-agent-harness.md"
CLAUDE_BLOCK_SOURCE = "src/claude/claude-blocks/personal-agent-harness.md"
PLATFORM_REVIEW_TERMS = re.compile(
    r"双审|dual[\s-]+(?:model[\s-]+)?review|独立\s*GPT"
    r"|GPT\s*(?:\+|and|与|和|及)\s*Grok"
    r"|Grok\s*(?:\+|and|与|和|及)\s*GPT",
    re.IGNORECASE,
)


def fail(message: str) -> None:
    raise AssertionError(message)


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def normalized(text: str) -> str:
    """Collapse wrapping for payload-scope token detection."""
    return " ".join(text.split())


def platform_review_rule_violations(root: Path, platform: str, manifest: dict) -> list[str]:
    """Keep adapter-only instructions out of shared and other-platform payloads."""
    entrypoints = {
        "omp": ("OMP", OMP_REVIEW_SOURCE, "AGENTS.md"),
        "agy": ("AGY", AGY_REVIEW_SOURCE, "AGENTS.md"),
        "pi": ("Pi", PI_REVIEW_SOURCE, "AGENTS.md"),
        "claude": ("Claude Code", CLAUDE_BLOCK_SOURCE, "CLAUDE.md"),
    }
    violations = []
    for collection in ("managed_directories", "managed_files", "managed_blocks"):
        for item in manifest.get(collection, []):
            if platform != "omp" and (item["source"] == "src/omp/skills"
                                      or item["source"].startswith("src/omp/skills/")):
                violations.append(f"{platform}: OMP variant source outside OMP payload")
                continue
            for owner, (label, entrypoint, target) in entrypoints.items():
                if (platform == owner and collection == "managed_blocks"
                        and item["source"] == entrypoint and item["target"] == target):
                    break
                if item["source"] == entrypoint:
                    violations.append(f"{platform}: {label} entrypoint outside its platform block")
                    break
            else:
                source = root / item["source"]
                files = source.rglob("*") if source.is_dir() else [source]
                for path in files:
                    if path.is_file() and path.suffix in {".md", ".yaml"}:
                        if PLATFORM_REVIEW_TERMS.search(normalized(read(path))):
                            violations.append(f"{platform}: platform-only review instruction in {path.relative_to(root)}")
    return violations


def codex_syntax_violations(text: str, skill_names) -> list[str]:
    """Return Codex-only `$skill`/`$CODEX_HOME` references in non-Codex text."""
    names = set(skill_names)
    found = sorted({match for match in re.findall(r"\$([a-z0-9]+(?:-[a-z0-9]+)*)", text)
                    if match in names})
    violations = [f"${name}" for name in found]
    if "$CODEX_HOME" in text:
        violations.append("$CODEX_HOME")
    return violations


def unqualified_reference_paths(text: str) -> list[str]:
    """Return `references/*.md` paths in an entrypoint that do not name their skill."""
    bare = []
    for match in re.finditer(r"references/[A-Za-z0-9._-]+\.md", text):
        before = text[:match.start()]
        after = text[match.end():match.end() + 30]
        qualified = (before.endswith("work-governance/")
                     or re.match(r"`?\s+in\s+`?work-governance\b", after))
        if not qualified:
            bare.append(match.group(0))
    return bare


def validate_skill(path: Path, expected_name: str) -> str:
    if path.is_symlink() or not path.is_file():
        fail(f"Missing or linked skill entrypoint: {path}")
    text = read(path)
    if not text.startswith("---\n"):
        fail(f"Missing YAML frontmatter: {path}")
    closing = text.find("\n---\n", 4)
    if closing < 0:
        fail(f"Unclosed YAML frontmatter: {path}")
    frontmatter = text[4:closing]
    names = re.findall(r"(?m)^name:\s*([^\s]+)\s*$", frontmatter)
    description_match = re.search(r"(?m)^description:\s*(.+)$", frontmatter)
    if names != [expected_name]:
        fail(f"Unexpected skill name in {path}")
    if not description_match or len(description_match.group(1).strip("\"' ")) < 30:
        fail(f"Skill description is missing or too broad: {path}")
    return text


def validate_skill_catalog(root: Path, manifest: dict) -> dict[str, str]:
    """Derive the available catalog from safe one-to-one manifest mappings."""
    skills_root = root / "src/codex/skills"
    catalog: dict[str, str] = {}
    for item in manifest["managed_directories"]:
        target = item["target"]
        match = re.fullmatch(r"skills/([a-z0-9]+(?:-[a-z0-9]+)*)", target)
        if not match:
            fail(f"Invalid skill target: {target}")
        name = match.group(1)
        if item["source"] != f"src/codex/skills/{name}":
            fail(f"Skill source/target mismatch: {item['source']} -> {target}")
        if name in catalog:
            fail(f"Duplicate skill mapping: {name}")
        source = skills_root / name
        if source.is_symlink() or not source.is_dir():
            fail(f"Missing or linked skill source: {source}")
        catalog[name] = validate_skill(source / "SKILL.md", name)
        metadata = source / "agents/openai.yaml"
        frontmatter = catalog[name].split("---", 2)[1]
        explicit = bool(re.search(r"(?m)^disable-model-invocation:\s*true\s*$", frontmatter))
        if metadata.is_symlink() or not metadata.is_file():
            fail(f"Missing invocation metadata: {metadata}")
        metadata_text = read(metadata)
        policy = re.findall(r"(?m)^\s+allow_implicit_invocation:\s*(true|false)\s*$", metadata_text)
        if policy != ["false" if explicit else "true"]:
            fail(f"Inconsistent invocation metadata: {metadata}")
        required_interface = ["display_name", "short_description"] + (["default_prompt"] if explicit else [])
        if not re.search(r"(?m)^interface:\s*$", metadata_text) or any(
                not re.search(rf'(?m)^\s+{field}:\s*"[^"]+"\s*$', metadata_text)
                for field in required_interface):
            fail(f"Incomplete interface metadata: {metadata}")
    actual = {path.name for path in skills_root.iterdir() if path.is_dir() or path.is_symlink()}
    if actual != set(catalog):
        fail(f"Source/catalog skill mismatch: {sorted(actual ^ set(catalog))}")
    return catalog


def validate_omp_variants(root: Path, manifest: dict, catalog: dict[str, str]) -> None:
    """Check sparse OMP files without replacing or weakening canonical validation."""
    variants = root / "src/omp/skills"

    def unsafe(path: Path) -> bool:
        info = path.lstat()
        return path.is_symlink() or bool(
            getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
        )

    if variants.is_symlink() or (variants.exists() and (unsafe(variants) or not variants.is_dir())):
        fail(f"Invalid OMP variant root: {variants}")
    if not variants.exists():
        return
    mappings = {Path(item["target"]).name: root / item["source"]
                for item in manifest["managed_directories"]}
    housekeeping = {"__pycache__", ".DS_Store"}
    ignored = housekeeping | set(manifest.get("ignored_source_names", []))
    for skill in variants.iterdir():
        if unsafe(skill):
            fail(f"Invalid OMP variant skill: {skill}")
        if skill.is_dir():
            if skill.name in housekeeping:
                continue
            if skill.name not in mappings:
                fail(f"Invalid OMP variant skill: {skill}")
        elif skill.is_file() and (skill.name in housekeeping or skill.suffix.lower() in {".pyc", ".pyo"}):
            continue
        else:
            fail(f"Invalid OMP variant skill: {skill}")
        base = mappings[skill.name]
        for current_name, directories, filenames in os.walk(skill, followlinks=False):
            current = Path(current_name)
            for name in directories + filenames:
                path = current / name
                relative = path.relative_to(skill)
                original = base / relative
                if (unsafe(path) or name in ignored or path.suffix.lower() in {".pyc", ".pyo"}
                        or not original.exists() or unsafe(original)):
                    fail(f"Ineligible OMP replacement: {path}")
                if path.is_dir():
                    if not original.is_dir():
                        fail(f"Ineligible OMP replacement: {path}")
                    continue
                if not path.is_file() or not original.is_file():
                    fail(f"Ineligible OMP replacement: {path}")
                if relative == Path("SKILL.md"):
                    text = validate_skill(path, skill.name)
                    flag = r"(?m)^disable-model-invocation:\s*true\s*$"
                    if bool(re.search(flag, text.split("---", 2)[1])) != bool(
                            re.search(flag, catalog[skill.name].split("---", 2)[1])):
                        fail(f"OMP variant changes invocation policy: {path}")
                if path.suffix in {".md", ".yaml"}:
                    text = read(path)
                    if PLATFORM_REVIEW_TERMS.search(normalized(text)):
                        fail(f"OMP variant contains platform-only review instruction: {path}")
                    violations = codex_syntax_violations(text, catalog.keys())
                    if violations:
                        fail(f"OMP variant uses Codex skill-reference syntax: {path}")


def main() -> int:
    from verify_matt_catalog import validate_repository
    validate_repository(ROOT)
    manifest = json.loads(read(MANIFEST))
    if manifest.get("schema_version") != 1:
        fail("Unsupported manifest schema")

    catalog = validate_skill_catalog(ROOT, manifest)
    from install_codex import REQUIRED_SKILLS
    expected_skills = {
        (name, "Required" if name in REQUIRED_SKILLS else "Optional",
         "Explicit only" if re.search(r"(?m)^disable-model-invocation:\s*true\s*$",
                                      text.split("---", 2)[1]) else "Model eligible")
        for name, text in catalog.items()
    }
    documented_skills = re.findall(
        r"(?m)^\| `([a-z0-9-]+)` \| (Required|Optional) \| (Explicit only|Model eligible) \| [^|]+ \|$",
        read(ROOT / "docs/skills.md"),
    )
    if (not REQUIRED_SKILLS <= catalog.keys() or len(documented_skills) != len(catalog)
            or set(documented_skills) != expected_skills):
        fail("Documented skill catalog disagrees with the manifest or invocation policy")
    readme_skills = set(re.findall(r"(?m)^\| `([a-z0-9-]+)` (?:\(required\) )?\|", read(ROOT / "README.md")))
    if not readme_skills <= catalog.keys():
        fail("README lists an unavailable skill")

    block_markers: set[str] = set()
    for item in manifest["managed_blocks"]:
        source = ROOT / item["source"]
        if not source.is_file():
            fail(f"Missing block source: {source}")
        if item["begin"] in block_markers:
            fail(f"Duplicate block marker: {item['begin']}")
        block_markers.add(item["begin"])

    if {item["target"] for item in manifest["managed_blocks"]} != {"AGENTS.md"}:
        fail("Canonical managed blocks may target only AGENTS.md")
    for name in ("work-governance", "project-memory", "project-adapter"):
        if "trellis" in catalog[name].lower():
            fail(f"Generic {name} must not depend on Trellis")
    if not (ROOT / "docs/decisions/0003-implementation-basis.md").is_file():
        fail("Implementation basis decision record is missing")

    omp_manifest = json.loads(read(OMP_MANIFEST))
    agy_manifest = json.loads(read(AGY_MANIFEST))
    pi_manifest = json.loads(read(PI_MANIFEST))
    claude_manifest = json.loads(read(CLAUDE_MANIFEST))
    from install_codex import CLAUDE_MANUAL_BLOCK, _validate_manifest
    for platform, payload in (("codex", manifest), ("omp", omp_manifest), ("agy", agy_manifest),
                              ("pi", pi_manifest), ("claude", claude_manifest)):
        try:
            _validate_manifest(payload, platform=platform)
        except Exception as exc:
            fail(f"Invalid {platform} manifest: {exc}")
    if (claude_manifest.get("harness_version") != manifest["harness_version"]
            or claude_manifest.get("managed_directories") != manifest["managed_directories"]):
        fail("Claude Code manifest must share the canonical version and skill mappings")
    if claude_manifest["managed_blocks"] != [{
        "source": CLAUDE_BLOCK_SOURCE, "target": CLAUDE_MANUAL_BLOCK["file"],
        "begin": CLAUDE_MANUAL_BLOCK["begin"], "end": CLAUDE_MANUAL_BLOCK["end"],
    }]:
        fail("Claude Code must own only its managed CLAUDE.md block")
    if omp_manifest.get("platform") != "omp":
        fail("OMP manifest platform must be omp")
    if agy_manifest.get("platform") != "agy":
        fail("AGY manifest platform must be agy")
    if pi_manifest.get("platform") != "pi":
        fail("Pi manifest platform must be pi")
    if omp_manifest.get("harness_version") != manifest.get("harness_version"):
        fail("Codex and OMP manifests must share harness_version")
    if agy_manifest.get("harness_version") != manifest.get("harness_version"):
        fail("Codex and AGY manifests must share harness_version")
    if pi_manifest.get("harness_version") != manifest.get("harness_version"):
        fail("Codex and Pi manifests must share harness_version")
    if omp_manifest.get("managed_directories") != manifest.get("managed_directories"):
        fail("OMP managed_directories must match the canonical Codex list")
    if agy_manifest.get("managed_directories") != manifest.get("managed_directories"):
        fail("AGY managed_directories must match the canonical Codex list")
    if pi_manifest.get("managed_directories") != manifest.get("managed_directories"):
        fail("Pi managed_directories must match the canonical Codex list")
    if omp_manifest.get("ignored_source_names") != ["agents"]:
        fail("OMP adapter must ignore Codex agents descriptors")
    if agy_manifest.get("ignored_source_names") != ["agents"]:
        fail("AGY adapter must ignore Codex agents descriptors")
    if pi_manifest.get("ignored_source_names") != ["agents"]:
        fail("Pi adapter must ignore Codex agents descriptors")
    if "ignored_source_names" in manifest:
        fail("Codex adapter must keep skill agents descriptors")
    validate_omp_variants(ROOT, omp_manifest, catalog)
    omp_rule = read(ROOT / "src/omp/agents-blocks/personal-agent-harness.md")
    agy_rule = read(ROOT / "src/agy/agents-blocks/personal-agent-harness.md")
    pi_rule = read(ROOT / "src/pi/agents-blocks/personal-agent-harness.md")
    for platform, payload in (
        ("codex", manifest),
        ("omp", omp_manifest),
        ("agy", agy_manifest),
        ("pi", pi_manifest),
        ("claude", claude_manifest),
    ):
        violations = platform_review_rule_violations(ROOT, platform, payload)
        if violations:
            fail("; ".join(violations))
    claude_rule = read(ROOT / CLAUDE_BLOCK_SOURCE)
    shared_texts = {
        path.relative_to(ROOT).as_posix(): read(path)
        for path in sorted((ROOT / "src/codex/skills").rglob("*.md"))
        if "matt-skills" not in path.relative_to(ROOT).parts
    }
    for label, text in (("OMP", omp_rule), ("AGY", agy_rule), ("Pi", pi_rule),
                        ("Claude Code", claude_rule), *shared_texts.items()):
        violations = codex_syntax_violations(text, catalog.keys())
        if violations:
            fail(f"{label} must not use Codex skill-reference syntax: {', '.join(violations)}")
    entry_rules = {
        "Codex": read(ROOT / "src/codex/agents-blocks/work-governance.md"),
        "OMP": omp_rule, "AGY": agy_rule, "Pi": pi_rule, "Claude Code": claude_rule,
    }
    for label, text in entry_rules.items():
        bare = unqualified_reference_paths(text)
        if bare:
            fail(f"{label} entrypoint references must name their skill: {', '.join(bare)}")

    excluded = set(manifest["excluded_targets"])
    if not {
        "config.toml",
        "skills/.system",
        "agents",
        "private-work-state",
        "project-memory",
        "project-adapters",
    }.issubset(excluded):
        fail("Critical Codex exclusions are missing")

    if not {"RULES.md", "WATCHDOG.md", "references/ORCHESTRATION.md",
            "config.yml", "agents"}.issubset(omp_manifest["excluded_targets"]):
        fail("User-maintained OMP orchestration exclusions are missing")

    if not {"config.json", "settings.json", "mcp_config.json", "hooks.json",
            "plugins.json", "skills.json", "plugins", "hooks", "rules",
            "agents", "brain"}.issubset(agy_manifest["excluded_targets"]):
        fail("User-maintained AGY App/CLI exclusions are missing")

    if not {"settings.json", "auth.json", "trust.json", "sessions",
            "extensions", "npm", "agents"}.issubset(pi_manifest["excluded_targets"]):
        fail("User-maintained Pi agent-directory exclusions are missing")

    if not {"settings.json", "settings.local.json", "agents", "commands", "projects",
            "plugins", "hooks", "tasks", "backups"}.issubset(claude_manifest["excluded_targets"]):
        fail("User-maintained Claude Code exclusions are missing")

    scenarios = json.loads(read(LIVE_SCENARIOS))
    scenario_ids = [item["id"] for item in scenarios.get("scenarios", [])]
    if len(scenario_ids) < 3 or len(scenario_ids) != len(set(scenario_ids)):
        fail("Live scenarios must contain at least three unique cases")
    scenario_text = json.dumps(scenarios, ensure_ascii=False).lower()
    if "d:/code" in scenario_text or "customer_example" in scenario_text:
        fail("Live scenarios must not contain project-specific paths or identities")

    if not CROSS_TOOL_CONTRACT.is_file():
        fail("Missing cross-tool adapter contract")
    cross_tool_contract = read(CROSS_TOOL_CONTRACT)
    required_contract_sections = (
        "## Normative principles",
        "### 1. One project authority",
        "### 2. Shared behavior, local runtime",
        "### Project-local development scratch",
        "### Complete implementation and proportionate safeguards",
        "### 3. Native capabilities first",
        "### 4. Native child-agent dispatch",
        "### 5. Read-only specialist proof",
        "### 6. Cross-tool acceptance sequence",
        "### 7. Upgrade policy",
        "## Adapter declaration",
        "## Explicit non-goals",
    )
    for section in required_contract_sections:
        if section not in cross_tool_contract:
            fail(f"Missing cross-tool contract section: {section}")
    forbidden_runtime_tokens = (
        ".codex/",
        ".claude/",
        "FastCtx",
        "spawn_subagent",
        "sandbox_mode",
        "multi_agent",
        "Bash(",
        "PowerShell(",
    )
    for token in forbidden_runtime_tokens:
        if token in cross_tool_contract:
            fail(f"Cross-tool contract must not prescribe runtime token: {token}")

    cross_tool_scenarios = json.loads(read(CROSS_TOOL_SCENARIOS))
    if cross_tool_scenarios.get("schema_version") != 1:
        fail("Unsupported cross-tool scenario schema")
    cross_tool_items = cross_tool_scenarios.get("scenarios", [])
    cross_tool_ids = [item.get("id") for item in cross_tool_items]
    if len(cross_tool_items) < 4 or len(cross_tool_ids) != len(set(cross_tool_ids)):
        fail("Cross-tool scenarios must contain at least four unique cases")
    for group in ("guarantees", "defaults", "compatibility", "retries",
                  "artifacts", "review", "scope", "stopping"):
        for side in ("reduce", "preserve"):
            if f"engineering-{group}-{side}" not in cross_tool_ids:
                fail(f"Missing engineering acceptance pair: {group}/{side}")
    for item in cross_tool_items:
        if not item.get("purpose") or not item.get("prompt") or not item.get("expected"):
            fail("Cross-tool scenarios require purpose, prompt, and expected fields")
    cross_tool_text = json.dumps(cross_tool_scenarios, ensure_ascii=False).lower()
    if "d:/code" in cross_tool_text or "customer_example" in cross_tool_text:
        fail("Cross-tool scenarios must not contain project-specific paths or identities")

    print("Static harness contracts: PASS")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        print(f"Static harness contracts: FAIL: {exc}", file=sys.stderr)
        raise SystemExit(1)
