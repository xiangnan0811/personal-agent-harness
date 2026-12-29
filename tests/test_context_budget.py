"""Source-size guardrails, not claims about native session token usage."""
from __future__ import annotations

import importlib.util
import json
import re
import sys
import unittest
from pathlib import Path
from urllib.parse import urlsplit

from windows_test_support import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "src/codex/skills"


def words(path: Path) -> int:
    return len(path.read_text(encoding="utf-8").split())


def load_budget():
    spec = importlib.util.spec_from_file_location("context_budget", ROOT / "scripts/context_budget.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def source_path(platform: str, relative: str) -> str:
    variant = "src/omp/skills/" + relative
    return variant if platform == "omp" and (ROOT / variant).is_file() else "src/codex/skills/" + relative


class ContextBudgetTests(unittest.TestCase):
    def assert_effective_skill_bytes(self, skills_root: Path, platform: str, names: set[str]) -> None:
        ignored = {"__pycache__", ".DS_Store"} | ({"agents"} if platform != "codex" else set())
        for name in names:
            base = SKILLS / name
            expected = {}
            for path in base.rglob("*"):
                relative = path.relative_to(base)
                if (path.is_file() and not ignored.intersection(relative.parts)
                        and path.suffix.lower() not in {".pyc", ".pyo"}):
                    selected = ROOT / source_path(platform, f"{name}/{relative.as_posix()}")
                    expected[relative] = selected.read_bytes()
            installed = skills_root / name
            actual = {path.relative_to(installed): path.read_bytes()
                      for path in installed.rglob("*") if path.is_file()}
            self.assertEqual(expected, actual, f"{platform}: {name}")

    def assert_installed_references(self, skills_root: Path) -> None:
        # Retained upstream documents may contain backlinks and examples. Check
        # their pinned assets separately; keep
        # the harness instruction graph's acyclic closure requirement unchanged.
        spec = importlib.util.spec_from_file_location("reference_matt_validator", ROOT / "scripts/verify_matt_catalog.py")
        validator = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(validator)
        snapshot = skills_root / validator.SNAPSHOT
        if snapshot.exists():
            validator.validate_snapshot(snapshot)
        graph = {}
        for source in skills_root.rglob("*.md"):
            if source.is_relative_to(snapshot):
                continue
            targets = []
            for link in re.findall(r"\]\(([^)]+)\)", source.read_text(encoding="utf-8")):
                # Web citations are not files delivered by the installer.
                # Keep all other links subject to the existing local checks.
                if urlsplit(link).scheme.lower() in ("http", "https"):
                    continue
                path, _, _ = link.partition("#")
                if not path:
                    continue  # A same-document anchor adds no file dependency.
                target = (source.parent / path).resolve()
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
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            skills = root / "skills"
            skills.mkdir()
            source = skills / "SKILL.md"
            reference = skills / "reference.md"
            reference.write_text("## Lifecycle\n", encoding="utf-8")
            (root / "outside.md").write_text("Outside skills", encoding="utf-8")
            citations = "[HTTPS](https://example.invalid/release) [HTTP](http://example.invalid)\n"
            source.write_text(
                citations + "## Overview\n[Here](#overview) [Local](reference.md#lifecycle)",
                encoding="utf-8",
            )
            self.assert_installed_references(skills)

            for link in ("missing.md#lifecycle", "../outside.md#lifecycle"):
                with self.subTest(link=link):
                    source.write_text(citations + f"[Local]({link})", encoding="utf-8")
                    with self.assertRaises(AssertionError):
                        self.assert_installed_references(skills)

            source.write_text(citations + "## Overview\n[Local](reference.md#lifecycle)", encoding="utf-8")
            reference.write_text("## Lifecycle\n[Back](SKILL.md#overview)", encoding="utf-8")
            with self.assertRaisesRegex(AssertionError, "Circular installed reference"):
                self.assert_installed_references(skills)


    def test_frequent_router_budget(self) -> None:
        self.assertLessEqual(words(SKILLS / "work-governance/SKILL.md"), 450)

    def test_always_on_platform_budgets(self) -> None:
        codex = sum(words(p) for p in (ROOT / "src/codex/agents-blocks").glob("*.md"))
        self.assertLessEqual(codex, 300)
        for relative in ("src/omp/agents-blocks/personal-agent-harness.md",
                         "src/agy/agents-blocks/personal-agent-harness.md",
                         "src/pi/agents-blocks/personal-agent-harness.md",
                         "src/claude/claude-blocks/personal-agent-harness.md"):
            with self.subTest(platform=relative):
                self.assertLessEqual(words(ROOT / relative), 300)

    def test_skill_catalog_budgets(self) -> None:
        report = load_budget().build_report(ROOT)
        self.assertLessEqual(report["catalog_words"], 800)
        self.assertLessEqual(report["implicit_catalog_words"], 400)
        self.assertEqual(report["catalog_words"],
                         report["implicit_catalog_words"] + report["explicit_catalog_words"])

    def test_known_project_implementation_includes_completion_rules(self) -> None:
        # Absolute source budget; no unverifiable historical percentage claim.
        # Include the extracted gate: relocation alone must not pass this check.
        paths = [*(ROOT / "src/codex/agents-blocks").glob("*.md"),
                 SKILLS / "work-governance/SKILL.md",
                 SKILLS / "work-governance/references/completion.md"]
        self.assertLessEqual(sum(words(p) for p in paths), 1210)

    def test_references_survive_each_platform_and_optional_selection(self) -> None:
        # Check installed payloads, not source links that may accidentally resolve
        # against excluded skills. All optional methods may be omitted together.
        manifest = json.loads((ROOT / "harness/manifest.json").read_text(encoding="utf-8"))
        required = {"work-governance", "project-adapter", "project-memory",
                    "pah-review", "pre-commit-review"}
        optional = sorted(Path(item["target"]).name for item in manifest["managed_directories"]
                          if Path(item["target"]).name not in required)
        for platform in ("codex", "omp", "agy", "pi", "claude"):
            base = "codex" if platform == "claude" else platform
            kwargs = {"platform": platform} if platform == "claude" else {}
            spec = importlib.util.spec_from_file_location(
                f"context_install_{platform}", ROOT / f"scripts/install_{base}.py")
            module = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = module
            spec.loader.exec_module(module)
            for skipped in (None, [], optional, ["pah-pr"], ["pah-handoff"], ["pah-lead"],
                            ["pah-docs", "writing-for-agents"], ["pah-no-prose", "domain-modeling"]):
                with self.subTest(platform=platform, skipped=skipped), TemporaryDirectory() as temporary:
                    home = Path(temporary) / "home"
                    home.mkdir()
                    plan = module.build_plan(home, ROOT, skipped_skills=skipped, **kwargs)
                    module.apply_plan(home, plan["plan_id"], repo_root=ROOT,
                                      skipped_skills=skipped, **kwargs)
                    self.assert_installed_references(home / "skills")
                    reference = Path("work-governance/references/completion.md")
                    self.assertEqual((ROOT / source_path(platform, reference.as_posix())).read_bytes(),
                                     (home / "skills" / reference).read_bytes())
                    if platform == "claude":
                        block = (home / "CLAUDE.md").read_text(encoding="utf-8")
                        imports = re.findall(r"^@(\S+)$", block, re.MULTILINE)
                        self.assertCountEqual(imports, ["skills/work-governance/SKILL.md",
                                                        "skills/work-governance/references/completion.md"])
                        for path in imports:
                            self.assertEqual((ROOT / "src/codex" / path).read_bytes(), (home / path).read_bytes())
                    selected = {item["target"].removeprefix("skills/")
                                for item in manifest["managed_directories"]} - set(plan["skipped_skills"])
                    self.assertEqual(selected, {path.name for path in (home / "skills").iterdir()})
                    self.assert_effective_skill_bytes(home / "skills", platform, selected)
                    if skipped == optional:
                        self.assertEqual(required, selected)
                    elif skipped == ["pah-handoff"]:
                        self.assertNotIn("pah-handoff", selected)
                        self.assertIn("pah-lead", selected)
                        self.assertTrue((home / "skills" / "work-governance/references/handoff.md").is_file())
                    elif skipped == ["pah-lead"]:
                        self.assertNotIn("pah-lead", selected)
                        self.assertIn("pah-handoff", selected)

    def test_report_counts_extracted_rules_and_all_delivery_surfaces(self) -> None:
        module = load_budget()
        report = module.build_report(ROOT)
        self.assertEqual({"codex", "omp", "agy", "pi", "claude"}, set(report["platforms"]))
        route = report["platforms"]["codex"]["routes"]["known_implementation"]
        self.assertIn("src/codex/skills/work-governance/references/completion.md", route["files"])
        self.assertEqual(sum(words(ROOT / p) for p in route["files"]), route["words"])
        self.assertEqual(len(route["files"]), route["file_count"])
        reviewed = report["platforms"]["codex"]["routes"]["known_implementation_with_review"]
        self.assertIn("src/codex/skills/pah-review/SKILL.md", reviewed["files"])
        self.assertIn("src/codex/skills/work-governance/references/completion.md", reviewed["files"])
        self.assertEqual(sum(words(ROOT / p) for p in reviewed["files"]), reviewed["words"])
        self.assertTrue(reviewed["assumptions"])
        self.assertGreater(report["catalog_words"], 0)
        reuse = report["platforms"]["codex"]["routes"]["commit_reuse"]
        self.assertEqual(reuse["words"] + words(SKILLS / "work-governance/references/completion.md"),
                         reuse["selected_plus_available_words"])
        self.assertTrue(reuse["assumptions"])
        for name, platform in report["platforms"].items():
            self.assertLessEqual(platform["routes"]["known_implementation"]["words"], 1210)
            # The engineering procedure remains in the measured mandatory path.
            completion = source_path(name, "work-governance/references/completion.md")
            self.assertEqual(set(platform["entrypoints"]["files"]) | {
                source_path(name, "work-governance/SKILL.md"), completion,
            }, set(platform["routes"]["known_implementation"]["files"]))
            for route_name in ("direct_review_cold", "commit_cold"):
                self.assertIn(completion, platform["routes"][route_name]["files"])
            for measured in platform["routes"].values():
                self.assertNotIn("baseline_words", measured)
                self.assertNotIn("baseline_file_count", measured)
                self.assertNotIn("additional_file_count", measured)
                self.assertNotIn("reduction_percent", measured)

    def test_lookup_and_continuation_distinguish_startup_from_prior_context(self) -> None:
        for name, platform in load_budget().build_report(ROOT)["platforms"].items():
            with self.subTest(platform=name):
                routes = platform["routes"]
                startup = platform["startup"]
                lookup = routes["known_lookup"]
                reuse = routes["implementation_reuse"]
                self.assertEqual(startup["files"], lookup["files"])
                self.assertEqual(startup["words"], lookup["selected_plus_available_words"])
                self.assertEqual(startup["files"], reuse["files"])
                self.assertEqual(routes["known_implementation"]["words"],
                                 reuse["selected_plus_available_words"])
                self.assertEqual(set(routes["known_implementation"]["files"]) - set(startup["files"]),
                                 set(reuse["already_available_files"]))

    def test_measure_counts_each_selected_file_once(self) -> None:
        module = load_budget()
        path = "src/codex/skills/work-governance/references/completion.md"
        measured = module.measure(ROOT, [path, path])
        self.assertEqual([path], measured["files"])
        self.assertEqual(1, measured["file_count"])
        self.assertEqual(words(ROOT / path), measured["words"])
        self.assertEqual(len((ROOT / path).read_bytes()), measured["bytes"])

    def test_upgrade_reconciliation_is_measured_only_on_its_operation(self) -> None:
        module = load_budget()
        for name, platform in module.build_report(ROOT)["platforms"].items():
            reference = source_path(name, "work-governance/references/project-upgrade.md")
            route = platform["routes"]["harness_upgrade"]
            self.assertIn(reference, route["files"])
            self.assertIn(source_path(name, "work-governance/references/upgrade-selection.md"), route["files"])
            self.assertEqual(sum(words(ROOT / p) for p in route["files"]), route["words"])
            self.assertNotIn(reference, platform["routes"]["known_implementation"]["files"])
            self.assertTrue(route["assumptions"])

    def test_planner_loading_is_reported_only_for_omp_and_when_selected(self) -> None:
        module = load_budget()
        report = module.build_report(ROOT)
        for name, platform in report["platforms"].items():
            shared = platform["routes"]["shared_progress"]
            self.assertIn(source_path(name, "work-governance/references/execution.md"), shared["files"])
            if name != "omp":
                self.assertNotIn("configured_planning", platform["routes"])
                continue
            planning = platform["routes"]["configured_planning"]
            adapter = source_path(name, "work-governance/references/platform-adapters.md")
            self.assertIn(adapter, planning["files"])
            self.assertNotIn(adapter, platform["routes"]["known_implementation"]["files"])
            self.assertEqual(sum(words(ROOT / path) for path in planning["files"]), planning["words"])

    def test_measure_preserves_utf8_and_line_ending_bytes(self) -> None:
        module = load_budget()
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "lf.md").write_bytes(b"one\ntwo \xc3\xa9\n")
            (root / "crlf.md").write_bytes(b"one\r\ntwo \xc3\xa9\r\n")
            measured = module.measure(root, ["lf.md", "crlf.md", "crlf.md"])
            self.assertEqual(2, measured["file_count"])
            self.assertEqual(6, measured["words"])
            self.assertEqual(24, measured["bytes"])

    def test_claude_imports_count_once_even_for_unrelated_routes(self) -> None:
        platforms = load_budget().build_report(ROOT)["platforms"]
        for name, platform in platforms.items():
            if name != "claude":
                self.assertEqual(platform["entrypoints"], platform["startup"])
                continue
            startup = platform["startup"]
            self.assertEqual(startup["files"], platform["entrypoints"]["files"] + [
                "src/codex/skills/work-governance/SKILL.md",
                "src/codex/skills/work-governance/references/completion.md",
            ])
            self.assertLessEqual(startup["words"], 1210)
            for route in platform["routes"].values():
                for path in startup["files"]:
                    self.assertEqual(1, route["files"].count(path))
                    self.assertNotIn(path, route["already_available_files"])

    def test_catalog_exposure_counts_only_frontmatter(self) -> None:
        module = load_budget()
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            for name, explicit in (("implicit", False), ("explicit", True)):
                skill = root / module.SKILLS / name / "SKILL.md"
                skill.parent.mkdir(parents=True)
                flag = "disable-model-invocation: true\n" if explicit else ""
                skill.write_text(f"---\nname: {name}\ndescription: Two words\n{flag}---\n"
                                 "description: This body field must not count\n", encoding="utf-8")
            # Isolate catalog arithmetic from route loading without fabricating
            # source-route files in this narrow unit fixture.
            from unittest.mock import patch
            with patch.object(module, "ENTRYPOINTS", {}):
                report = module.build_report(root)
            self.assertEqual(6, report["catalog_words"])
            self.assertEqual(3, report["implicit_catalog_words"])
            self.assertEqual(3, report["explicit_catalog_words"])

    def test_new_method_routes_report_wrappers_and_selected_references(self) -> None:
        module = load_budget()
        methods = {
            "explicit_grill": ("grill-with-docs", "grill-with-docs/references/decision-interview.md"),
            "documentation_audit": ("pah-docs", "work-governance/references/documentation.md"),
            "instruction_audit": ("pah-no-prose", "work-governance/references/instruction-audit.md"),
            "delivery_to_pr_with_presentation": ("pah-pr", "pre-commit-review/references/pull-request.md"),
            "reframe": ("pah-reframe", "work-governance/references/request-framing.md"),
            "sharpen": ("pah-sharpen", "work-governance/references/request-framing.md"),
            "specification": ("to-spec", "work-governance/references/specification.md"),
            "ticketing": ("to-tickets", "work-governance/references/ticket-slicing.md"),
            "implementation_from_spec": ("pah-implement", "work-governance/references/execution.md"),
            "implementation_graph": ("pah-implement", "work-governance/references/ticket-slicing.md"),
            "handoff": ("pah-handoff", "work-governance/references/handoff.md"),
            "retro": ("retro", "work-governance/references/retrospective.md"),
            "setup_project": ("setup-project", "project-adapter/references/setup.md"),
            "diagnosis": ("diagnosing-bugs", "work-governance/references/diagnosing-bugs.md"),
            "test_first": ("tdd", "work-governance/references/testing.md"),
            "architecture": ("improve-codebase-architecture", "work-governance/references/codebase-design.md"),
            "prototype": ("prototype", "work-governance/references/prototype.md"),
        }
        for platform_name, platform in module.build_report(ROOT)["platforms"].items():
            for name, (wrapper, reference) in methods.items():
                with self.subTest(platform=platform_name, route=name):
                    route = platform["routes"][name]
                    self.assertIn(source_path(platform_name, wrapper + "/SKILL.md"), route["files"])
                    self.assertIn(source_path(platform_name, reference), route["files"])
                    self.assertTrue(route["assumptions"])
                    self.assertEqual(len(set(route["files"])), route["file_count"])
                    self.assertEqual(sum(words(ROOT / path) for path in route["files"]), route["words"])
                    self.assertEqual(sum(len((ROOT / path).read_bytes()) for path in route["files"]),
                                     route["bytes"])

    def test_lead_loads_transfer_only_on_request(self) -> None:
        for name, platform in load_budget().build_report(ROOT)["platforms"].items():
            with self.subTest(platform=name):
                routes = platform["routes"]
                lead = routes["known_implementation"]["files"] + [
                    source_path(name, "work-governance/references/execution.md"),
                    source_path(name, "pah-lead/SKILL.md"),
                    source_path(name, "pah-lead/references/alma-lead.md"),
                ]
                transfer = lead + [source_path(name, "pah-lead/references/transfer.md"),
                                   source_path(name, "work-governance/references/handoff.md")]
                for route, paths in (("lead", lead), ("lead_transfer", transfer)):
                    self.assertCountEqual(paths, routes[route]["files"])
                    self.assertEqual(sum(words(ROOT / path) for path in paths), routes[route]["words"])
                    self.assertEqual(sum((ROOT / path).stat().st_size for path in paths), routes[route]["bytes"])

    def test_omp_routes_and_reused_context_measure_sparse_files(self) -> None:
        module = load_budget()
        from unittest.mock import patch
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            relative = "work-governance/references/completion.md"
            canonical = root / "src/codex/skills" / relative
            variant = root / "src/omp/skills" / relative
            canonical.parent.mkdir(parents=True)
            variant.parent.mkdir(parents=True)
            canonical.write_bytes(b"canonical baseline\n")
            variant.write_bytes(b"omp selected variant has five words\n")
            skill = root / "src/codex/skills/work-governance/SKILL.md"
            skill.write_text("---\nname: work-governance\ndescription: Fixture skill\n---\n", encoding="utf-8")
            for name in ("platform-adapters.md", "execution.md", "development-scratch.md"):
                (canonical.parent / name).write_bytes(b"fixture\n")
            entry = root / "entry.md"
            entry.write_bytes(b"entry\n")
            routes = {"known_implementation": [relative], "commit_reuse": []}
            with patch.object(module, "ENTRYPOINTS", {"omp": ["entry.md"], "codex": ["entry.md"]}), \
                    patch.object(module, "ROUTES", routes):
                report = module.build_report(root)
                omp = report["platforms"]["omp"]["routes"]
                codex = report["platforms"]["codex"]["routes"]
                variant_path = "src/omp/skills/" + relative
                base_path = "src/codex/skills/" + relative
                self.assertIn(variant_path, omp["known_implementation"]["files"])
                self.assertEqual([variant_path], omp["commit_reuse"]["already_available_files"])
                self.assertEqual(7, omp["known_implementation"]["words"])
                self.assertEqual(7, omp["commit_reuse"]["selected_plus_available_words"])
                self.assertEqual([base_path], codex["commit_reuse"]["already_available_files"])
                self.assertIn(base_path, codex["known_implementation"]["files"])
                variant.unlink()
                fallback = module.build_report(root)["platforms"]["omp"]["routes"]
                self.assertIn(base_path, fallback["known_implementation"]["files"])
                self.assertEqual([base_path], fallback["commit_reuse"]["already_available_files"])

    def test_static_sparse_rules_preserve_skill_and_platform_contracts(self) -> None:
        spec = importlib.util.spec_from_file_location("budget_verify_static", ROOT / "scripts/verify_static.py")
        static = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(static)
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            base = root / "src/codex/skills/demo"
            variant = root / "src/omp/skills/demo"
            base.mkdir(parents=True)
            variant.mkdir(parents=True)
            content = ("---\nname: demo\ndescription: A meaningful bounded skill for static validation.\n"
                       "---\n\nFixture body.\n")
            (base / "SKILL.md").write_text(content, encoding="utf-8")
            target = variant / "SKILL.md"
            target.write_text(content, encoding="utf-8")
            manifest = {"managed_directories": [{"source": "src/codex/skills/demo", "target": "skills/demo"}],
                        "ignored_source_names": ["agents"]}
            catalog = {"demo": content}
            variants = variant.parent
            housekeeping = variants / ".DS_Store"
            housekeeping.write_bytes(b"metadata\n")
            (variants / "generated.PyC").write_bytes(b"bytecode\n")
            (variants / "__pycache__").mkdir()
            (variants / "__pycache__/cache.pyc").write_bytes(b"cache\n")
            static.validate_omp_variants(root, manifest, catalog)
            for invalid in (content.replace("name: demo", "name: other"),
                            content.replace("---\n\n", "disable-model-invocation: true\n---\n\n"),
                            content + "\nRequire independent GPT and Grok reviews.\n",
                            content + "\nUse $demo.\n"):
                target.write_text(invalid, encoding="utf-8")
                with self.subTest(invalid=invalid), self.assertRaises(AssertionError):
                    static.validate_omp_variants(root, manifest, catalog)
            target.write_text(content, encoding="utf-8")
            for relative in ("new.md", "agents/openai.yaml", "__pycache__/junk.pyc"):
                extra = variant / relative
                extra.parent.mkdir(parents=True, exist_ok=True)
                extra.write_bytes(b"unexpected\n")
                with self.subTest(relative=relative), self.assertRaises(AssertionError):
                    static.validate_omp_variants(root, manifest, catalog)
                extra.unlink()
                if extra.parent != variant:
                    extra.parent.rmdir()
            unknown = root / "src/omp/skills/unmanaged"
            unknown.mkdir()
            with self.assertRaises(AssertionError):
                static.validate_omp_variants(root, manifest, catalog)
            unknown.rmdir()
            housekeeping.unlink()
            try:
                housekeeping.symlink_to(root / "external")
            except (OSError, NotImplementedError):
                pass  # Symlink creation is not always available on Windows.
            else:
                with self.assertRaises(AssertionError):
                    static.validate_omp_variants(root, manifest, catalog)
                housekeeping.unlink()
            foreign = {"managed_directories": [{"source": "src/omp/skills/demo", "target": "skills/demo"}]}
            for platform in ("codex", "agy", "pi", "claude"):
                with self.subTest(platform=platform):
                    self.assertTrue(static.platform_review_rule_violations(root, platform, foreign))


if __name__ == "__main__":
    unittest.main()
