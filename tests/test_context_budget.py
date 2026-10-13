"""Source-size guardrails, not claims about native session token usage."""
from __future__ import annotations

import importlib.util
import re
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "src/codex/skills"


def words(path: Path) -> int:
    return len(path.read_text(encoding="utf-8").split())


class ContextBudgetTests(unittest.TestCase):
    def assert_installed_references(self, skills_root: Path) -> None:
        graph = {}
        for source in skills_root.rglob("*.md"):
            targets = []
            for link in re.findall(r"\]\(([^)]+)\)", source.read_text(encoding="utf-8")):
                # Web citations are not files delivered by the installer.
                # Keep all other links subject to the existing local checks.
                if urlsplit(link).scheme.lower() in ("http", "https"):
                    continue
                target = (source.parent / link).resolve()
                self.assertTrue(target.is_relative_to(skills_root.resolve()), link)
                self.assertTrue(target.is_file(), f"{source}: {link}")
                targets.append(target)
            graph[source.resolve()] = targets

        def visit(node, stack):
            self.assertNotIn(node, stack, f"Circular installed reference: {node}")
            for target in graph.get(node, []):
                visit(target, stack | {node})

        for node in graph:
            visit(node, set())

    def test_installed_references_distinguish_web_citations_from_local_files(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            skills = root / "skills"
            skills.mkdir()
            source = skills / "SKILL.md"
            reference = skills / "reference.md"
            reference.write_text("Local reference", encoding="utf-8")
            (root / "outside.md").write_text("Outside skills", encoding="utf-8")
            citations = "[HTTPS](https://example.invalid/release) [HTTP](http://example.invalid)\n"
            source.write_text(citations + "[Local](reference.md)", encoding="utf-8")
            self.assert_installed_references(skills)

            for link in ("missing.md", "../outside.md"):
                with self.subTest(link=link):
                    source.write_text(citations + f"[Local]({link})", encoding="utf-8")
                    with self.assertRaises(AssertionError):
                        self.assert_installed_references(skills)

            source.write_text(citations + "[Local](reference.md)", encoding="utf-8")
            reference.write_text("[Back](SKILL.md)", encoding="utf-8")
            with self.assertRaisesRegex(AssertionError, "Circular installed reference"):
                self.assert_installed_references(skills)

    def test_native_entry_and_evidence_regressions_have_explicit_guards(self) -> None:
        for relative in ('src/codex/agents-blocks/work-governance.md',
                         'src/grok/rules/personal-agent-harness.md',
                         'src/omp/agents-blocks/personal-agent-harness.md'):
            text = ' '.join((ROOT / relative).read_text().split())
            self.assertIn('implementation request', text)
            self.assertIn('before editing', text)
            self.assertIn('earlier in this session', text)
        for name in ('independent-review', 'pre-commit-review'):
            text = ' '.join((SKILLS / name / 'SKILL.md').read_text().split())
            self.assertIn('reference text', text)
        completion = ' '.join((SKILLS / 'work-governance/references/completion.md').read_text().split())
        self.assertIn('Never report an unrun command as executed', completion)
        precommit = (SKILLS / 'pre-commit-review/SKILL.md').read_text()
        self.assertIn('read-only assessment', precommit)
        self.assertIn('git ls-files --stage', precommit)
        self.assertIn('git diff --cached --exit-code <evidence-tree>', precommit)

    def test_frequent_router_budget(self) -> None:
        self.assertLessEqual(words(SKILLS / "work-governance/SKILL.md"), 450)

    def test_always_on_platform_budgets(self) -> None:
        codex = sum(words(p) for p in (ROOT / "src/codex/agents-blocks").glob("*.md"))
        self.assertLessEqual(codex, 250)
        for relative in ("src/grok/rules/personal-agent-harness.md",
                         "src/omp/agents-blocks/personal-agent-harness.md"):
            with self.subTest(platform=relative):
                self.assertLessEqual(words(ROOT / relative), 250)

    def test_skill_catalog_budget(self) -> None:
        # A skill's name and description both load before any routing decision.
        total = 0
        for path in sorted(SKILLS.glob("*/SKILL.md")):
            text = path.read_text(encoding="utf-8")
            for field in ("name", "description"):
                match = re.search(rf"(?m)^{field}:\s*(.+)$", text)
                self.assertIsNotNone(match, f"Missing {field}: {path}")
                total += len(match.group(1).strip("\"'").split())
        self.assertLessEqual(total, 250)

    def test_known_project_implementation_includes_completion_rules(self) -> None:
        # Absolute source budget; no unverifiable historical percentage claim.
        # Include the extracted gate: relocation alone must not pass this check.
        paths = [*(ROOT / "src/codex/agents-blocks").glob("*.md"),
                 SKILLS / "work-governance/SKILL.md",
                 SKILLS / "work-governance/references/completion.md"]
        self.assertLessEqual(sum(words(p) for p in paths), 875)

    def test_references_survive_each_platform_install(self) -> None:
        # Source-relative links must work in an installed home without the repo.
        for platform in ("codex", "grok", "omp"):
            with self.subTest(platform=platform), tempfile.TemporaryDirectory() as temporary:
                spec = importlib.util.spec_from_file_location(
                    f"context_install_{platform}", ROOT / f"scripts/install_{platform}.py")
                module = importlib.util.module_from_spec(spec)
                sys.modules[spec.name] = module
                spec.loader.exec_module(module)
                home = Path(temporary) / "home"
                home.mkdir()
                plan = module.build_plan(home, ROOT)
                module.apply_plan(home, plan["plan_id"], repo_root=ROOT)
                self.assert_installed_references(home / "skills")
                for name in ("completion.md", "platform-adapters.md", "development-scratch.md"):
                    installed = home / "skills/work-governance/references" / name
                    self.assertEqual((SKILLS / "work-governance/references" / name).read_bytes(),
                                     installed.read_bytes())

    def test_report_counts_extracted_rules_and_all_delivery_surfaces(self) -> None:
        spec = importlib.util.spec_from_file_location("context_budget", ROOT / "scripts/context_budget.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        report = module.build_report(ROOT)
        self.assertEqual({"codex", "grok", "omp"}, set(report["platforms"]))
        route = report["platforms"]["codex"]["routes"]["known_implementation"]
        self.assertIn("src/codex/skills/work-governance/references/completion.md", route["files"])
        self.assertEqual(sum(words(ROOT / p) for p in route["files"]), route["words"])
        self.assertEqual(len(route["files"]), route["file_count"])
        self.assertGreater(report["catalog_words"], 0)
        reuse = report["platforms"]["codex"]["routes"]["commit_reuse"]
        self.assertEqual(reuse["words"] + words(SKILLS / "work-governance/references/completion.md"),
                         reuse["selected_plus_available_words"])
        self.assertTrue(reuse["assumptions"])
        for platform in report["platforms"].values():
            self.assertLessEqual(platform["routes"]["known_implementation"]["words"], 875)
            # The engineering procedure remains in the measured mandatory path.
            self.assertEqual(set(platform["entrypoints"]["files"]) | {
                "src/codex/skills/work-governance/SKILL.md",
                "src/codex/skills/work-governance/references/completion.md",
            }, set(platform["routes"]["known_implementation"]["files"]))
            for route_name in ("direct_review_cold", "commit_cold"):
                self.assertIn("src/codex/skills/work-governance/references/completion.md",
                              platform["routes"][route_name]["files"])
            for measured in platform["routes"].values():
                self.assertNotIn("baseline_words", measured)
                self.assertNotIn("baseline_file_count", measured)
                self.assertNotIn("additional_file_count", measured)
                self.assertNotIn("reduction_percent", measured)


if __name__ == "__main__":
    unittest.main()
