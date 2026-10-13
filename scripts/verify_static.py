#!/usr/bin/env python3
"""Validate source ownership and the first-phase behavioral contracts."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "harness" / "manifest.json"
GROK_MANIFEST = ROOT / "harness" / "grok-manifest.json"
OMP_MANIFEST = ROOT / "harness" / "omp-manifest.json"
LIVE_SCENARIOS = ROOT / "harness" / "live-scenarios.json"
CROSS_TOOL_CONTRACT = ROOT / "docs" / "contracts" / "cross-tool-adapter.md"
CROSS_TOOL_SCENARIOS = ROOT / "harness" / "cross-tool-acceptance.json"

# Behavioral rules every platform entrypoint must carry in the same words.
# Platform-specific syntax (skill-reference prefixes, native command names) and
# platform-only paragraphs stay outside this list on purpose.
SHARED_ENTRYPOINT_RULES = (
    "A read-only request stays read-only",
    "Skip only if routed earlier in this session",
    "Use it also for new non-trivial investigations",
    "Direct specialist requests and assigned child roles use their own skill "
    "without restarting routing",
    "Do not create tasks, plans, journals, or framework directories merely to "
    "classify work",
    "Keep recovery state private",
    "Keep development scratch project-local, including command-state files; "
    "read references/development-scratch.md "
    "in work-governance before creating or cleaning artifacts",
    "Verify actual outcomes and synchronize affected specs",
    "READY is not authorization",
    "Use the current tool's native review workflow",
    "Deliver the minimal complete implementation under current contracts; new mechanisms "
    "need a current purpose. Apply work-governance's completion reference",
)
ENTRYPOINTS = {
    "codex": ROOT / "src" / "codex" / "agents-blocks" / "work-governance.md",
    "grok": ROOT / "src" / "grok" / "rules" / "personal-agent-harness.md",
    "omp": ROOT / "src" / "omp" / "agents-blocks" / "personal-agent-harness.md",
}
OMP_REVIEW_SOURCE = "src/omp/agents-blocks/personal-agent-harness.md"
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
    """Collapse wrapping so a rule can be compared across differently wrapped files."""
    return " ".join(text.split())


def entrypoint_rule_drift(texts: dict[str, str]) -> dict[str, list[str]]:
    """Return the shared rules missing from each platform entrypoint."""
    drift = {}
    for platform, text in texts.items():
        body = normalized(text)
        missing = [rule for rule in SHARED_ENTRYPOINT_RULES if rule not in body]
        if missing:
            drift[platform] = missing
    return drift


def platform_review_rule_violations(root: Path, platform: str, manifest: dict) -> list[str]:
    """Keep adapter-only instructions out of shared and other-platform payloads."""
    violations = []
    for collection in ("managed_directories", "managed_files", "managed_blocks"):
        for item in manifest.get(collection, []):
            if (platform == "omp" and collection == "managed_blocks"
                    and item["source"] == OMP_REVIEW_SOURCE and item["target"] == "AGENTS.md"):
                continue
            source = root / item["source"]
            files = source.rglob("*") if source.is_dir() else [source]
            for path in files:
                if path.is_file() and path.suffix in {".md", ".yaml"}:
                    if PLATFORM_REVIEW_TERMS.search(normalized(read(path))):
                        violations.append(f"{platform}: platform-only review instruction in {path.relative_to(root)}")
    return violations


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
    if "host's native dispatch" not in orchestration:
        fail("Bounded orchestration must use host-native dispatch without changing the read-only default")
    if not (ROOT / "docs/decisions/0003-implementation-basis.md").is_file():
        fail("Implementation basis decision record is missing")
    if "Remain read-only" not in independent_review or "Do not delegate" not in independent_review:
        fail("Independent review must remain read-only and non-recursive")
    if "First review versus repair review" not in independent_review:
        fail("Independent review must distinguish first review from repair review")
    if "Observable feedback" not in work:
        fail("Work governance must include observable feedback")
    completion = normalized(read(
        ROOT / "src/codex/skills/work-governance/references/completion.md"
    ))
    for phrase in ("Understand guarantees", "concrete unmet obligations",
                   "Preserve authentication", "Respect error responsibilities",
                   "Evidence creates no automatic implementation obligation",
                   "then stop", "extra confidence is insufficient"):
        if phrase not in completion:
            fail(f"Missing completion judgment: {phrase}")
    for text, phrases in ((normalized(independent_review),
                           ("duplicate guarantees", "current trigger", "actual impact",
                            "optional suggestions", "blocking defects")),
                          (normalized(pre_commit),
                           ("confirms reported problems", "not execution orders",
                            "responsible source or reducing mechanisms"))):
        for phrase in phrases:
            if phrase not in text:
                fail(f"Missing review judgment: {phrase}")
    if "user-home worktrees directory is not equivalent" not in read(
        ROOT / "src/codex/skills/work-governance/references/repository-worktrees.md"
    ):
        fail("Worktree policy must reject non-equivalent platform default roots")

    grok_manifest = json.loads(read(GROK_MANIFEST))
    omp_manifest = json.loads(read(OMP_MANIFEST))
    if grok_manifest.get("platform") != "grok":
        fail("Grok manifest platform must be grok")
    if omp_manifest.get("platform") != "omp":
        fail("OMP manifest platform must be omp")
    if grok_manifest.get("harness_version") != manifest.get("harness_version"):
        fail("Codex and Grok manifests must share harness_version")
    if omp_manifest.get("harness_version") != manifest.get("harness_version"):
        fail("Codex and OMP manifests must share harness_version")
    if grok_manifest.get("managed_directories") != manifest.get("managed_directories"):
        fail("Grok managed_directories must match the canonical Codex list")
    if omp_manifest.get("managed_directories") != manifest.get("managed_directories"):
        fail("OMP managed_directories must match the canonical Codex list")
    if grok_manifest.get("ignored_source_names") != ["agents"]:
        fail("Grok adapter must ignore Codex agents descriptors")
    if omp_manifest.get("ignored_source_names") != ["agents"]:
        fail("OMP adapter must ignore Codex agents descriptors")
    if "ignored_source_names" in manifest:
        fail("Codex adapter must keep skill agents descriptors")
    grok_rule = read(ROOT / "src/grok/rules/personal-agent-harness.md")
    if "$work-governance" in grok_rule or "$CODEX_HOME" in grok_rule:
        fail("Grok rules must not use Codex skill-reference syntax")
    if "config.toml" in grok_rule:
        fail("Grok adapter must not rewrite Grok configuration")
    for required in ("work-governance", "pre-commit-review", "references/platform-adapters.md"):
        if required not in grok_rule:
            fail(f"Missing Grok adapter trigger: {required}")
    omp_rule = read(ROOT / "src/omp/agents-blocks/personal-agent-harness.md")
    for required in ("independent GPT and Grok reviews", "same candidate",
                     "without sharing initial findings", "missing required reviewers"):
        if required not in normalized(omp_rule):
            fail(f"Missing OMP-specific review requirement: {required}")
    for platform, payload in (("codex", manifest), ("grok", grok_manifest), ("omp", omp_manifest)):
        violations = platform_review_rule_violations(ROOT, platform, payload)
        if violations:
            fail("; ".join(violations))
    if "$work-governance" in omp_rule or "$CODEX_HOME" in omp_rule:
        fail("OMP rules must not use Codex skill-reference syntax")
    if "config.yml" in omp_rule.lower() and "Do not write `config.yml`" not in omp_rule:
        fail("OMP adapter must not rewrite OMP configuration")
    for required in (
        "work-governance",
        "pre-commit-review",
        "independent-review",
        "references/platform-adapters.md",
    ):
        if required not in omp_rule:
            fail(f"Missing OMP adapter trigger: {required}")
    drift = entrypoint_rule_drift({name: read(path) for name, path in ENTRYPOINTS.items()})
    if drift:
        details = "; ".join(
            f"{platform} is missing {missing[0]!r}" for platform, missing in drift.items()
        )
        fail(f"Shared entrypoint rules have drifted: {details}")
    platform_notes = read(ROOT / "src/codex/skills/work-governance/references/platform-adapters.md")
    for required in ("grok inspect", "Native capabilities are candidates", "omp commit",
                     "/review", "~/.omp/wt", "Do not write `config.yml`",
                     "repository-worktrees.md"):
        if required not in platform_notes:
            fail(f"Missing on-demand platform boundary: {required}")
    if "seed" not in project_memory.lower():
        fail("Project memory must document the seed helper")
    required_grill_contracts = (
        "Zero questions is a correct result",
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
