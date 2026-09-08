#!/usr/bin/env python3
"""Validate source ownership and the first-phase behavioral contracts."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "harness" / "manifest.json"
LIVE_SCENARIOS = ROOT / "harness" / "live-scenarios.json"
CROSS_TOOL_CONTRACT = ROOT / "docs" / "contracts" / "cross-tool-adapter.md"
CROSS_TOOL_SCENARIOS = ROOT / "harness" / "cross-tool-acceptance.json"


def fail(message: str) -> None:
    raise AssertionError(message)


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def validate_skill(path: Path, expected_name: str) -> str:
    text = read(path)
    if not text.startswith("---\n"):
        fail(f"Missing YAML frontmatter: {path}")
    closing = text.find("\n---\n", 4)
    if closing < 0:
        fail(f"Unclosed YAML frontmatter: {path}")
    frontmatter = text[4:closing]
    name_match = re.search(r"(?m)^name:\s*([^\s]+)\s*$", frontmatter)
    description_match = re.search(r"(?m)^description:\s*(.+)$", frontmatter)
    if not name_match or name_match.group(1) != expected_name:
        fail(f"Unexpected skill name in {path}")
    if not description_match or len(description_match.group(1).strip("\"' ")) < 30:
        fail(f"Skill description is missing or too broad: {path}")
    return text


def main() -> int:
    manifest = json.loads(read(MANIFEST))
    if manifest.get("schema_version") != 1:
        fail("Unsupported manifest schema")

    targets: set[str] = set()
    for item in manifest["managed_directories"]:
        source = ROOT / item["source"]
        if not source.is_dir():
            fail(f"Missing managed directory source: {source}")
        target = Path(item["target"])
        if target.is_absolute() or ".." in target.parts:
            fail(f"Unsafe target: {target}")
        if item["target"] in targets:
            fail(f"Duplicate target: {target}")
        targets.add(item["target"])

    block_markers: set[str] = set()
    for item in manifest["managed_blocks"]:
        source = ROOT / item["source"]
        if not source.is_file():
            fail(f"Missing block source: {source}")
        if item["begin"] in block_markers:
            fail(f"Duplicate block marker: {item['begin']}")
        block_markers.add(item["begin"])

    allowed_targets = {
        "skills/work-governance",
        "skills/project-adapter",
        "skills/project-memory",
        "skills/grill-with-docs",
        "skills/bounded-subagent-orchestration",
        "skills/independent-review",
        "skills/pre-commit-review",
        "skills/trellis-requirement-routing",
        "AGENTS.md",
    }
    actual_targets = targets | {item["target"] for item in manifest["managed_blocks"]}
    if actual_targets != allowed_targets:
        fail(f"Unexpected managed targets: {sorted(actual_targets ^ allowed_targets)}")

    work = validate_skill(
        ROOT / "src" / "codex" / "skills" / "work-governance" / "SKILL.md",
        "work-governance",
    )
    grill = validate_skill(
        ROOT / "src" / "codex" / "skills" / "grill-with-docs" / "SKILL.md",
        "grill-with-docs",
    )
    project_memory = validate_skill(
        ROOT / "src" / "codex" / "skills" / "project-memory" / "SKILL.md",
        "project-memory",
    )
    project_adapter = validate_skill(
        ROOT / "src" / "codex" / "skills" / "project-adapter" / "SKILL.md",
        "project-adapter",
    )
    orchestration = validate_skill(
        ROOT / "src" / "codex" / "skills" / "bounded-subagent-orchestration" / "SKILL.md",
        "bounded-subagent-orchestration",
    )
    independent_review = validate_skill(
        ROOT / "src" / "codex" / "skills" / "independent-review" / "SKILL.md",
        "independent-review",
    )
    compatibility = validate_skill(
        ROOT / "src" / "codex" / "skills" / "trellis-requirement-routing" / "SKILL.md",
        "trellis-requirement-routing",
    )
    pre_commit = validate_skill(
        ROOT / "src" / "codex" / "skills" / "pre-commit-review" / "SKILL.md",
        "pre-commit-review",
    )
    if "READY is not authorization" not in pre_commit or "post-repair" not in pre_commit:
        fail("Pre-commit review must preserve authorization and evidence reuse")

    if ".trellis" in work.lower() or "trellis" in work.lower():
        fail("Generic work-governance must not depend on Trellis")
    if ".trellis" in project_memory.lower() or "trellis" in project_memory.lower():
        fail("Generic project-memory must not depend on Trellis")
    if ".trellis" in project_adapter.lower() or "trellis" in project_adapter.lower():
        fail("Generic project-adapter must not depend on Trellis")
    if "Never recursively delegate" not in orchestration or "Only the main thread may write" not in orchestration:
        fail("Bounded orchestration must prohibit recursion and child writes")
    if "Remain read-only" not in independent_review or "Do not delegate" not in independent_review:
        fail("Independent review must remain read-only and non-recursive")
    required_grill_contracts = (
        "Zero questions is the correct result",
        "Do not ask for an additional summary confirmation",
        "The agent owns repository research",
        "A failed\nmemory lookup must be distinguished",
    )
    for contract in required_grill_contracts:
        if contract not in grill:
            fail(f"Missing grill-with-docs contract: {contract!r}")
    if "$work-governance" not in compatibility:
        fail("Compatibility adapter must delegate to work-governance")
    if "initialize Trellis" not in compatibility:
        fail("Compatibility adapter must prohibit Trellis initialization elsewhere")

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
        ".grok/",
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
