#!/usr/bin/env python3
"""Report modeled source loading, not measured native-session tokens.

Counts use UTF-8 bytes and str.split() words, including frontmatter. Route files
are counted once. The full source skill catalog (names and descriptions) is a
conservative total; explicit-only metadata may be hidden by a host. Platform
serialization, project files, tool outputs and repeated reads vary.
"""
from __future__ import annotations

import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILLS = "src/codex/skills/"
OMP_SKILLS = "src/omp/skills/"
ENTRYPOINTS = {
    "codex": ["src/codex/agents-blocks/work-governance.md",
              "src/codex/agents-blocks/grill-with-docs.md"],
    "omp": ["src/omp/agents-blocks/personal-agent-harness.md"],
    "agy": ["src/agy/agents-blocks/personal-agent-harness.md"],
    "pi": ["src/pi/agents-blocks/personal-agent-harness.md"],
    "claude": ["src/claude/claude-blocks/personal-agent-harness.md"],
}
LEAD = ["work-governance/SKILL.md", "work-governance/references/completion.md",
        "work-governance/references/execution.md", "pah-lead/SKILL.md",
        "pah-lead/references/alma-lead.md"]
ROUTES = {
    "known_lookup": [],
    "implementation_reuse": [],
    "known_implementation": ["work-governance/SKILL.md",
                             "work-governance/references/completion.md"],
    "known_implementation_with_review": ["work-governance/SKILL.md",
                                         "work-governance/references/completion.md",
                                         "pah-review/SKILL.md"],
    "lead": LEAD,
    "lead_transfer": [*LEAD, "pah-lead/references/transfer.md", "work-governance/references/handoff.md"],
    "delivery_to_pr": ["pah-deliver/SKILL.md", "pre-commit-review/SKILL.md",
                       "work-governance/references/completion.md"],
    "delivery_to_pr_with_presentation": ["pah-deliver/SKILL.md", "pah-pr/SKILL.md",
                                         "pre-commit-review/references/pull-request.md",
                                         "pre-commit-review/SKILL.md",
                                         "work-governance/references/completion.md"],
    "delivery_to_merge": ["pah-deliver/SKILL.md", "pah-deliver/references/merge.md",
                          "pre-commit-review/SKILL.md",
                          "work-governance/references/completion.md"],
    "delivery_to_release": ["pah-deliver/SKILL.md", "pah-deliver/references/merge.md",
                            "pah-deliver/references/release.md",
                            "pre-commit-review/SKILL.md",
                            "work-governance/references/completion.md"],
    "cleanup_inventory": ["pah-cleanup/SKILL.md"],
    "cleanup": ["pah-cleanup/SKILL.md", "work-governance/references/completion.md"],
    "implementation_with_scratch": ["work-governance/SKILL.md",
                                    "work-governance/references/completion.md",
                                    "work-governance/references/development-scratch.md"],
    "known_investigation": ["work-governance/SKILL.md"],
    "shared_progress": ["work-governance/SKILL.md",
                        "work-governance/references/execution.md",
                        "work-governance/references/development-scratch.md",
                        "work-governance/references/completion.md"],
    "harness_upgrade": ["work-governance/references/upgrade-selection.md",
                        "work-governance/references/project-upgrade.md",
                        "project-adapter/references/tool-coverage.md",
                        "work-governance/references/development-scratch.md",
                        "work-governance/references/completion.md"],
    "direct_review_cold": ["pah-review/SKILL.md",
                           "work-governance/references/completion.md"],
    "repair_review_reuse": ["pah-review/SKILL.md"],
    "commit_reuse": ["pre-commit-review/SKILL.md"],
    "commit_cold": ["pre-commit-review/SKILL.md",
                    "work-governance/references/completion.md"],
    "unfamiliar_implementation": ["work-governance/SKILL.md", "project-adapter/SKILL.md",
                                  "work-governance/references/completion.md"],
    "explicit_grill": ["grill-with-docs/SKILL.md",
                       "grill-with-docs/references/decision-interview.md"],
    "reframe": ["pah-reframe/SKILL.md",
                "work-governance/references/request-framing.md"],
    "sharpen": ["pah-sharpen/SKILL.md",
                "work-governance/references/request-framing.md"],
    "specification": ["to-spec/SKILL.md", "work-governance/references/specification.md",
                      "work-governance/references/execution.md",
                      "work-governance/references/completion.md"],
    "ticketing": ["to-tickets/SKILL.md", "work-governance/references/ticket-slicing.md",
                 "work-governance/references/execution.md",
                 "work-governance/references/completion.md",
                 "work-governance/references/development-scratch.md"],
    "implementation_from_spec": ["pah-implement/SKILL.md",
                                 "work-governance/references/execution.md",
                                 "work-governance/references/completion.md",
                                 "work-governance/references/testing.md"],
    "implementation_graph": ["pah-implement/SKILL.md",
                             "work-governance/references/ticket-slicing.md",
                             "work-governance/references/execution.md",
                             "work-governance/references/completion.md"],
    "bounded_run": ["work-governance/references/execution.md",
                    "work-governance/references/bounded-runs.md",
                    "work-governance/references/development-scratch.md",
                    "work-governance/references/completion.md"],
    "handoff": ["pah-handoff/SKILL.md", "work-governance/references/handoff.md"],
    "retro": ["retro/SKILL.md", "work-governance/references/retrospective.md"],
    "setup_project": ["setup-project/SKILL.md", "project-adapter/SKILL.md",
                      "project-adapter/references/setup.md",
                      "project-adapter/references/tool-coverage.md",
                      "work-governance/references/development-scratch.md",
                      "work-governance/references/private-state.md",
                      "work-governance/references/completion.md"],
    "diagnosis": ["diagnosing-bugs/SKILL.md", "work-governance/references/diagnosing-bugs.md",
                  "work-governance/references/testing.md",
                  "work-governance/references/development-scratch.md",
                  "work-governance/references/completion.md"],
    "test_first": ["tdd/SKILL.md", "work-governance/references/testing.md",
                   "work-governance/references/development-scratch.md",
                   "work-governance/references/completion.md"],
    "runtime_acceptance": ["work-governance/SKILL.md",
                           "work-governance/references/completion.md",
                           "work-governance/references/testing.md"],
    "architecture": ["improve-codebase-architecture/SKILL.md",
                     "work-governance/references/codebase-design.md",
                     "work-governance/references/completion.md"],
    "prototype": ["prototype/SKILL.md", "work-governance/references/prototype.md",
                  "work-governance/references/development-scratch.md"],
    "documentation_audit": ["pah-docs/SKILL.md", "work-governance/references/documentation.md"],
    "instruction_audit": ["pah-no-prose/SKILL.md", "work-governance/references/instruction-audit.md"],
    "controlled_evaluation": ["work-governance/references/bounded-runs.md",
                              "work-governance/references/controlled-evaluation.md"],
    "teach": ["teach/SKILL.md"],
    "teaching_course": ["teach/SKILL.md",
                        "work-governance/references/matt-skills/skills/productivity/teach/METHOD.md"],
    "wizard": ["wizard/SKILL.md"],
}
ASSUMPTIONS = {
    "known_lookup": "A fact in a known project record needs no new investigation or decision. Only startup files are counted.",
    "implementation_reuse": "Continuation of the same authorized task with current governance and completion already available. No new risk or operation.",
    "known_implementation": "Current project authority is supplied; no unresolved decision, recovery, pah-review trigger or scratch artifact operation.",
    "known_implementation_with_review": "Non-trivial implementation with an independent pah-review in a fresh context; project authority is supplied and review evidence is available.",
    "lead": "Cold implementation in Alma. The user requests coordination across independent sessions for one task in one project.",
    "lead_transfer": "The same Alma task includes a user-requested manual transfer. No session takes over automatically.",
    "delivery_to_pr": "Explicit to-pr delivery with a named candidate and remote/target; pre-commit-review evidence is available, PR presentation is additional, and no merge/release/deploy is authorized.",
    "delivery_to_pr_with_presentation": "Same delivery plus the optional pah-pr presentation method; project template and observed evidence are used, and no merge/release/deploy is authorized.",
    "delivery_to_merge": "Explicit to-merge delivery (the default to-release on a project without releases ends here); the merge reference is read, pre-commit-review evidence is available, and no release/deploy is authorized.",
    "delivery_to_release": "Explicit or default to-release delivery on a project with releases; the merge and release references are read, pre-commit-review evidence is available, project artifact checks are run by the project's own procedure, and deployment is never authorized.",
    "cleanup_inventory": "Explicit cleanup request limited to looking; no mutation and no completion report beyond the inventory.",
    "cleanup": "Explicit cleanup of a finished work's site; branches, worktrees, remote branches and intermediates are judged by evidence, and a project cleanup procedure, when present, replaces the generic path.",
    "implementation_with_scratch": "Known project implementation creates or cleans development scratch; the operational reference is loaded on demand.",
    "known_investigation": "Current project authority is supplied; read-only investigation without a specialist role.",
    "shared_progress": "Authorized persistent plan/progress or cross-tool pickup uses one shared project-local record; no native model/dispatch policy is imposed.",
    "configured_planning": "OMP Planner with authorized shared progress. Counts the entire adapter file as an upper bound for its selected section. Personal rules, agent definition, runtime metadata and project evidence are excluded.",
    "harness_upgrade": "Authorized installation/upgrade in an identified consumer; source selection, project reconciliation, native coverage and scoped edit backup. Project reference closure and runtime diagnostics are additional observed context, not included here.",
    "direct_review_cold": "Direct specialist request with current project authority; includes the completion rules.",
    "repair_review_reuse": "Direct repair review; completion rules and original findings/baseline already available and current.",
    "commit_reuse": "Direct commit request; completion rules plus candidate-bound review and post-repair evidence already available.",
    "commit_cold": "Direct commit request including completion rules; additional checks are determined from candidate evidence.",
    "unfamiliar_implementation": "Discover authority first; after discovery no prior-decision search or other specialist is needed. Discovery output is excluded.",
    "explicit_grill": "Explicit read-only batch interview; documentation writing is not requested, so documentation routing is not loaded.",
    "reframe": "Explicit read-only request reframing; no implementation, artifact or external-data transfer is authorized.",
    "sharpen": "Explicit read-only request deepening; project files are read directly and no implementation, artifact or external-data transfer is authorized.",
    "specification": "Explicit synthesis of agreed durable behavior; execution and completion loaded, no draft/scratch output or new interview.",
    "ticketing": "Explicit ticket generation from an available approved spec; local scratch output, graph validation and execution constraints.",
    "implementation_from_spec": "Explicit authorized implementation from supplied authority; testing method selected, no new interview, discovery or scratch operation.",
    "implementation_graph": "Explicit whole-graph implementation with authority and tickets available; sequential execution is valid, no dispatch/worktree method assumed.",
    "bounded_run": "Existing authorized execution uses a comparative experiment or task-confirmed unattended run; native dispatch and provider output are outside the count.",
    "handoff": "Explicit local handoff export from the self-contained handoff method; private-state lifecycle is an extra read only when an existing recovery record is verified, and no JSON record is created merely to export.",
    "retro": "Explicit read-only retrospective of supplied evidence; no report materialization, scratch operation or automatic edit.",
    "setup_project": "Explicit setup with tool coverage, scratch/recovery safety and completion; no framework retirement/adoption or cache-storage change.",
    "diagnosis": "Failure investigation selects regression feedback and local probe artifacts; completion loaded, no unrelated authority discovery.",
    "test_first": "Requested public-behavior red/green work with local fixtures; testing and completion loaded.",
    "runtime_acceptance": "Known project requires repeatable runtime or invariant checks; project runners and outputs are additional.",
    "architecture": "Explicit read-only architecture survey using the design method; no refactor/testing or report materialization.",
    "prototype": "Explicit disposable local experiment. Production cutover and its completion checks are outside the requested work.",
    "documentation_audit": "Explicit read-only audit of user documentation with supplied project authority.",
    "instruction_audit": "Explicit read-only inventory and recommendations without running a trial.",
    "controlled_evaluation": "On-demand comparison method within an existing execution. Trial inputs and host events are additional.",
    "teach": "Explicit teaching in conversation, with no course files.",
    "teaching_course": "Explicit multi-session course; selected formats and existing lessons are additional on-demand reads.",
    "wizard": "Explicit human-only procedure; the optional Bash template is an additional read when useful.",
}


def measure(root: Path, paths: list[str]) -> dict:
    paths = list(dict.fromkeys(paths))
    contents = [(root / path).read_bytes() for path in paths]
    return {"files": paths, "file_count": len(paths),
            "words": sum(len(content.decode("utf-8").split()) for content in contents),
            "bytes": sum(len(content) for content in contents)}


def build_report(root: Path = ROOT) -> dict:
    platforms = {}
    for platform, entrypoints in ENTRYPOINTS.items():
        startup = list(entrypoints)
        if platform == "claude":
            block = (root / entrypoints[0]).read_text(encoding="utf-8")
            startup.extend(SKILLS + path for path in re.findall(r"^@skills/(\S+)$", block, re.MULTILINE))
        routes = {}
        platform_routes = dict(ROUTES)
        if platform == "omp":
            platform_routes["configured_planning"] = [
                "work-governance/SKILL.md", "work-governance/references/platform-adapters.md",
                "work-governance/references/execution.md",
                "work-governance/references/development-scratch.md",
                "work-governance/references/completion.md",
            ]
        def source_path(relative: str) -> str:
            variant = OMP_SKILLS + relative
            if platform == "omp" and (root / variant).is_file():
                return variant
            return SKILLS + relative

        for name, relatives in platform_routes.items():
            result = measure(root, startup + [source_path(path) for path in relatives])
            available = []
            if name == "implementation_reuse":
                available = [source_path(path) for path in ROUTES["known_implementation"]]
            elif name in {"repair_review_reuse", "commit_reuse"}:
                available = [source_path("work-governance/references/completion.md")]
            assumption = ASSUMPTIONS[name]
            available = [path for path in available if path not in startup]
            result.update(assumptions=assumption,
                          already_available_files=available,
                          selected_plus_available_words=measure(root, result["files"] + available)["words"])
            routes[name] = result
        platforms[platform] = {"entrypoints": measure(root, entrypoints), "startup": measure(root, startup),
                               "routes": routes}
    # Source metadata classifies catalog exposure, not observed native loading.
    catalog_words = {"implicit": 0, "explicit": 0}
    for path in sorted((root / SKILLS).glob("*/SKILL.md")):
        text = path.read_text(encoding="utf-8")
        frontmatter = text.split("---", 2)[1]
        fields: list[str] = []
        for field in ("name", "description"):
            match = re.search(rf"(?m)^{field}:\s*(.+)$", frontmatter)
            if match:
                fields.append(match.group(1).strip("\"'"))
        explicit = bool(re.search(r"(?m)^disable-model-invocation:\s*true\s*$", frontmatter))
        catalog_words["explicit" if explicit else "implicit"] += len(" ".join(fields).split())
    return {"measurement": "modeled selected source files; not whole-session context or native tokens",
            "catalog_words": sum(catalog_words.values()),
            "implicit_catalog_words": catalog_words["implicit"],
            "explicit_catalog_words": catalog_words["explicit"],
            "platforms": platforms}


if __name__ == "__main__":
    print(json.dumps(build_report(), indent=2))
