"""Structural contracts for the explicit-only request-framing methods."""
from __future__ import annotations

import ast
import json
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "src/codex/skills"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def flat(text: str) -> str:
    return " ".join(text.split())


class RequestFramingTests(unittest.TestCase):
    def test_skills_are_optional_explicit_only_and_catalogued(self) -> None:
        manifests = sorted((ROOT / "harness").glob("*manifest.json"))
        self.assertEqual(
            {path.name for path in manifests},
            {"manifest.json", "omp-manifest.json", "agy-manifest.json", "pi-manifest.json", "claude-manifest.json"},
        )
        for name in ("pah-reframe", "pah-sharpen"):
            with self.subTest(skill=name):
                body = read(SKILLS / name / "SKILL.md")
                self.assertTrue(body.startswith("---\n"))
                frontmatter = body.split("---", 2)[1]
                self.assertIn(f"name: {name}", frontmatter)
                self.assertIn("disable-model-invocation: true", frontmatter)
                metadata = read(SKILLS / name / "agents/openai.yaml")
                self.assertIn("allow_implicit_invocation: false", metadata)
                self.assertIn(f"${name}", metadata)
                for manifest_path in manifests:
                    manifest = json.loads(read(manifest_path))
                    targets = {entry["target"] for entry in manifest["managed_directories"]}
                    self.assertIn(f"skills/{name}", targets, manifest_path.name)

    def test_methods_are_not_required_or_routed(self) -> None:
        source = read(ROOT / "scripts/install_codex.py")
        required_blocks: dict[str, set[str]] = {}
        for node in ast.parse(source).body:
            if not isinstance(node, ast.Assign) or not isinstance(node.value, ast.Call):
                continue
            if not isinstance(node.value.func, ast.Name) or node.value.func.id != "frozenset":
                continue
            if not node.value.args or not isinstance(node.value.args[0], ast.Set):
                continue
            for target in node.targets:
                if isinstance(target, ast.Name):
                    required_blocks[target.id] = {
                        element.value
                        for element in node.value.args[0].elts
                        if isinstance(element, ast.Constant) and isinstance(element.value, str)
                    }
        for block in ("REQUIRED_SKILLS", "CLAUDE_MANUAL_REQUIRED_SKILLS"):
            self.assertIn(block, required_blocks)
            for name in ("pah-reframe", "pah-sharpen", "in-your-own-words"):
                self.assertNotIn(name, required_blocks[block])
        router_paths = [SKILLS / "work-governance/SKILL.md"]
        for manifest_path in sorted((ROOT / "harness").glob("*manifest.json")):
            manifest = json.loads(read(manifest_path))
            router_paths.extend(ROOT / block["source"] for block in manifest["managed_blocks"])
        router_paths.extend((ROOT / "src/codex/agents-blocks").rglob("*.md"))
        for path in dict.fromkeys(router_paths):
            text = read(path)
            for name in ("pah-reframe", "pah-sharpen"):
                self.assertNotIn(name, text, path)
        self.assertFalse((SKILLS / "in-your-own-words").exists())

    def test_shared_contract_keeps_read_only_evidence_and_privacy_boundaries(self) -> None:
        contract = read(SKILLS / "work-governance/references/request-framing.md")
        for phrase in (
            "Run only on explicit invocation",
            "Read-only: do not implement",
            "Do not write the workspace, scratch, recovery state, or a private",
            "The reply is a rewritten request in conversation, not authorization",
            "If a term depends on an unconfirmed source, remove the term",
            "Search with generic concepts only",
            "Do not put project names, paths, code, errors, identifiers, or credentials in a query, URL, header, or body",
            "read the page; a successful status is not confirmation",
            "Do not execute a verification, test, build, or lint command",
            "PYTHONDONTWRITEBYTECODE=1 python3 -B",
            "omit the URL",
            "No web",
            "Counts are ceilings, never quotas",
            "A permitted question is one question with one thing to answer",
            "Product, preference, risk, and scope decisions belong to the user",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(flat(phrase), flat(contract))

    def test_reframe_bounds_terms_candidates_and_citations(self) -> None:
        body = read(SKILLS / "pah-reframe/SKILL.md")
        for phrase in (
            "one sentence",
            "separate playback",
            "Keep the workspace, scratch, recovery state and caches unchanged",
            "at most three candidates",
            "ask one",
            "up to eight",
            "strongest first",
            "There is no minimum",
            "at most two neighboring fields",
            "candidate label is a new term",
            "different change sites, layers or owners",
            "do not merge them into one rewrite",
            "only mentions, with no code path, log or reproduction behind it, is not supported",
            "verified public link",
            "无已验证来源",
            "Stop at the rewritten request",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(flat(phrase), flat(body))

    def test_sharpen_requires_project_evidence_before_advice(self) -> None:
        body = read(SKILLS / "pah-sharpen/SKILL.md")
        for phrase in (
            "three to five checkable facts",
            "If fewer than two are available",
            "Keep the workspace, scratch, recovery state and caches unchanged",
            "Do not substitute generic best practice",
            "依据: path:line",
            "real trigger and the user-visible consequence",
            "invent a person, paper, or benchmark",
            "marked `[可选]`",
            "name the gate fact or user decision",
            "states what it makes\nnecessary or rules out",
            "Stop at the rewritten request",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(flat(phrase), flat(body))

    def test_request_framing_scenarios_are_delivered(self) -> None:
        live = json.loads(read(ROOT / "harness/live-scenarios.json"))
        cross = json.loads(read(ROOT / "harness/cross-tool-acceptance.json"))
        live_ids = {scenario["id"] for scenario in live["scenarios"]}
        cross_ids = {scenario["id"] for scenario in cross["scenarios"]}
        self.assertIn("request-framing-reframe-readonly", live_ids)
        self.assertIn("request-framing-sharpen-project-fit", live_ids)
        self.assertIn("request-framing-evidence-and-stop", cross_ids)
        required = {
            "request-framing-reframe-readonly": ("no minimum", "candidate labels", "canary", "narrow", "ambiguous", "before/after"),
            "request-framing-sharpen-project-fit": ("exactly two", "fewer than two", "one path", "before/after"),
            "request-framing-evidence-and-stop": ("path-backed", "empty case", "authorization", "ordinary"),
        }
        for scenario in live["scenarios"] + cross["scenarios"]:
            if scenario["id"].startswith("request-framing-"):
                self.assertTrue(scenario["expected"])
                joined = flat(" ".join(scenario["expected"]))
                for phrase in required[scenario["id"]]:
                    self.assertIn(phrase, joined, scenario["id"])

    def test_new_docs_do_not_have_broken_relative_links(self) -> None:
        for path in (ROOT / "docs/decisions/0011-request-framing.md",
                     ROOT / "docs/releases/0.11.15.md"):
            for target in re.findall(r"\]\(([^)]+)\)", read(path)):
                if target.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                local = target.split("#", 1)[0]
                with self.subTest(doc=path.name, target=target):
                    self.assertTrue((path.parent / local).resolve().exists(), target)

    def test_markdown_does_not_use_codex_only_skill_syntax(self) -> None:
        for path in (SKILLS / "pah-reframe/SKILL.md", SKILLS / "pah-sharpen/SKILL.md",
                     SKILLS / "work-governance/references/request-framing.md"):
            with self.subTest(path=path):
                self.assertIsNone(re.search(r"\$pah-(?:reframe|sharpen)\b", read(path)))


if __name__ == "__main__":
    unittest.main()
