"""Every packaged skill and persona must satisfy the Agent Skills specification.

Specification: https://agentskills.io/specification
Later sprint 3 phases add the best-practices checks (size, descriptions, pointers)
to this file.
"""

import re
import unittest
from pathlib import Path

from bobp.tools._skill_layout import PERSONA_ROLE_SKILLS, ROOT_RULES, ROOT_RULES_BUDGET_BYTES

REPO_ROOT = Path(__file__).resolve().parent.parent
TEMPLATES_ROOT = REPO_ROOT / "bobp" / "templates"
TEMPLATES = TEMPLATES_ROOT / "agents"
ROOT_TEMPLATES = TEMPLATES_ROOT / "root"
LIVE_SKILLS = REPO_ROOT / ".agents" / "skills"
AGENTS_DIR = REPO_ROOT / "agents"

ALLOWED_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
TRIGGER_RE = re.compile(r"\buse\s+(?:when|for|to)\b", re.IGNORECASE)
BOBP_CMD_RE = re.compile(
    r"(?:`bobp\s|\bbobp\s+(?:chat|make|merge|tldr|install|update|pull|clean|diff|"
    r"update|persona-eval|trace-annotate|chat-diagram|chat-report))"
)
GOTCHAS_REQUIRED = ("make", "sec", "bob-protocol", "sprint", "build-env")


def packaged_skills() -> "list[tuple[str, Path]]":
    """(directory name, SKILL.md.txt path) for every skill shipped."""
    return [(p.parent.name, p) for p in sorted((TEMPLATES / "skills").glob("*/SKILL.md.txt"))]


def frontmatter(path: Path) -> "tuple[dict[str, str], str]":
    """Top-level frontmatter keys (value = text after the colon) and the body."""
    text = path.read_text(encoding="utf-8")
    match = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    if match is None:
        raise AssertionError(f"{path}: no YAML frontmatter")
    keys = {}
    for line in match.group(1).splitlines():
        top = re.match(r"^([A-Za-z][A-Za-z0-9_-]*):\s*(.*)$", line)
        if top:
            keys[top.group(1)] = top.group(2).strip()
    return keys, match.group(2)


class PackagedSkillSpecTests(unittest.TestCase):
    def test_packaged_skills_are_found(self):
        names = [name for name, _ in packaged_skills()]
        self.assertEqual(len(names), 34)
        self.assertIn("bob-init", names)
        self.assertNotIn("init", names)
        self.assertIn("pack", names)
        self.assertIn("unpack", names)
        self.assertNotIn("prep-clear", names)
        self.assertNotIn("resume", names)
        self.assertFalse(set(names) & set(PERSONA_ROLE_SKILLS), "no skill may share a persona name")
        self.assertEqual(list(TEMPLATES.glob("*/SKILL.md.txt")), [])

    def test_name_matches_directory(self):
        for directory, path in packaged_skills():
            with self.subTest(skill=directory):
                keys, _ = frontmatter(path)
                self.assertEqual(keys.get("name", "").strip("'\""), directory)

    def test_name_follows_the_spec_pattern(self):
        for directory, _ in packaged_skills():
            with self.subTest(skill=directory):
                self.assertRegex(directory, NAME_RE)
                self.assertLessEqual(len(directory), 64)

    def test_description_is_present_and_within_limit(self):
        for directory, path in packaged_skills():
            with self.subTest(skill=directory):
                keys, _ = frontmatter(path)
                description = keys.get("description", "")
                self.assertTrue(description, "description is required")
                self.assertLessEqual(len(description), 1024)

    def test_only_specified_frontmatter_keys(self):
        for directory, path in packaged_skills():
            with self.subTest(skill=directory):
                keys, _ = frontmatter(path)
                self.assertFalse(set(keys) - ALLOWED_KEYS, f"unknown keys: {set(keys) - ALLOWED_KEYS}")

    def test_skills_fit_size_budget_and_reference_existing_files_conditionally(self):
        for directory, path in packaged_skills():
            with self.subTest(skill=directory):
                text = path.read_text(encoding="utf-8")
                self.assertLessEqual(len(text.splitlines()), 500)
                self.assertLessEqual((len(text) + 3) // 4, 4500)
                for line in text.splitlines():
                    for target in re.findall(r"references/([\w.-]+\.md)", line):
                        self.assertRegex(line.lower(), r"\bwhen\b|\bif\b")
                        self.assertTrue((path.parent / "references" / target).is_file())

    def test_reference_files_have_name_and_description_frontmatter(self):
        references = sorted((TEMPLATES / "skills").glob("*/references/*.md"))
        self.assertTrue(references)
        for path in references:
            with self.subTest(reference=f"{path.parent.parent.name}/{path.name}"):
                keys, _ = frontmatter(path)
                self.assertEqual(set(keys), {"name", "description"})
                self.assertEqual(keys["name"], path.stem)
                self.assertRegex(keys["description"], TRIGGER_RE)
                self.assertLessEqual(len(keys["description"]), 1024)

    def test_description_states_when_to_use(self):
        for directory, path in packaged_skills():
            with self.subTest(skill=directory):
                keys, _ = frontmatter(path)
                self.assertRegex(
                    keys.get("description", ""),
                    TRIGGER_RE,
                    f"{directory}: description should state when to use the skill",
                )

    def test_bobp_skills_declare_compatibility(self):
        for directory, path in packaged_skills():
            with self.subTest(skill=directory):
                keys, body = frontmatter(path)
                if BOBP_CMD_RE.search(body):
                    compat = keys.get("compatibility", "")
                    self.assertIn("bobp", compat.lower())
                    self.assertRegex(compat.lower(), r"install\s+bobp")

    def test_no_bare_pointers_removed_agents_tools_or_third_party_org(self):
        for directory, path in packaged_skills():
            with self.subTest(skill=directory):
                text = path.read_text(encoding="utf-8")
                self.assertNotIn("see instructions here", text.lower())
                self.assertNotIn("agents/tools", text)
                self.assertNotIn("investaco", text.lower())

    def test_required_gotchas_sections_present(self):
        by_name = dict(packaged_skills())
        for name in GOTCHAS_REQUIRED:
            with self.subTest(skill=name):
                _, body = frontmatter(by_name[name])
                self.assertRegex(body, r"(?m)^## Gotchas\s*$")

    def test_canonical_and_packaged_skills_match(self):
        for directory, path in packaged_skills():
            with self.subTest(skill=directory):
                live = LIVE_SKILLS / directory / "SKILL.md"
                self.assertTrue(live.is_file(), f"missing live skill {live}")
                self.assertEqual(live.read_text(encoding="utf-8"), path.read_text(encoding="utf-8"))

    def test_no_stray_pycache_under_agents(self):
        self.assertEqual(list(AGENTS_DIR.rglob("__pycache__")), [])

    def test_unpack_skill_and_root_agents_template(self):
        by_name = dict(packaged_skills())
        self.assertIn("bob-init", by_name)
        self.assertNotIn("init", by_name)
        self.assertIn("pack", by_name)
        self.assertIn("unpack", by_name)
        keys, body = frontmatter(by_name["unpack"])
        self.assertEqual(keys.get("name"), "unpack")
        self.assertIn("agents/CHAT.md", body)
        self.assertIn("agents/<persona>/state.md", body)
        self.assertRegex(body, r"(?i)empty or missing checkpoint fallback")
        self.assertIn(".agents/skills/bob-init/SKILL.md", body)

        root_agents_text = (ROOT_TEMPLATES / "AGENTS.md.txt").read_text(encoding="utf-8")
        self.assertIn("/unpack", root_agents_text)
        self.assertIn("*unpack", root_agents_text)
        self.assertIn("*resume", root_agents_text)
        self.assertIn(".agents/skills/unpack/SKILL.md", root_agents_text)
        self.assertIn(".agents/skills/bob-init/SKILL.md", root_agents_text)
        self.assertNotIn(".agents/skills/init/SKILL.md", root_agents_text)
        self.assertIn("Delegate to Persona Subagents", root_agents_text)

    def test_root_agents_template_fits_codex_size_budget(self):
        path = ROOT_TEMPLATES / "AGENTS.md.txt"
        size = path.stat().st_size
        self.assertLessEqual(
            size,
            ROOT_RULES_BUDGET_BYTES,
            f"{path.name} is {size} bytes, exceeding the {ROOT_RULES_BUDGET_BYTES} byte (24 KiB) "
            "budget kept below Codex's 32 KiB project_doc_max_bytes limit",
        )

    def test_no_stale_bob_agents_references_in_templates_or_installed_files(self):
        targets = [
            *(p for p in TEMPLATES_ROOT.rglob("*") if p.is_file()),
            *(p for p in LIVE_SKILLS.rglob("*") if p.is_file()),
            *(p for p in (REPO_ROOT / ".claude" / "agents").glob("*") if p.is_file()),
            *(p for p in (REPO_ROOT / ".codex" / "agents").glob("*") if p.is_file()),
            *(p for p in (REPO_ROOT / ".gemini" / "agents").glob("*") if p.is_file()),
            *(p for p in (AGENTS_DIR / "docs").rglob("*") if p.is_file()),
            *(p for p in (AGENTS_DIR / "templates").rglob("*") if p.is_file()),
            *(REPO_ROOT / name for name, _ in ROOT_RULES),
        ]
        offenders = []
        for path in sorted(set(targets)):
            if not path.is_file():
                continue
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if "BOB_AGENTS" in line:
                    offenders.append(f"{path.relative_to(REPO_ROOT)}:{number}: {line.strip()[:100]}")
        self.assertEqual(offenders, [])

    def test_no_compact_workflow_recommendations(self):
        forbidden = re.compile(
            r"\*prep-compact\b"
            r"|\bor\s+`?/compact`?"
            r"|\bbefore\s+`?/compact`?"
            r"|`?/clear`?\s+or\s+`?/compact`?"
            r"|\bbefore\s+clearing\s+or\s+compacting\b"
            r"|\bpost-compaction\b"
            r"|\brun\s+`?/compact`?"
            r"|(?<!\bnever )(?<!\bdo not )(?<!\bdon't )\buse\s+`?/compact`?",
            re.IGNORECASE,
        )
        targets = [path for _, path in packaged_skills()] + [
            ROOT_TEMPLATES / "AGENTS.md.txt",
            TEMPLATES / "docs" / "WALKTHROUGH.md",
            TEMPLATES / "bob" / "HELP.md",
        ]
        offenders = []
        for path in targets:
            self.assertTrue(path.is_file(), f"missing protocol doc {path}")
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if forbidden.search(line):
                    offenders.append(f"{path.relative_to(TEMPLATES_ROOT)}:{number}: {line.strip()[:100]}")
        self.assertEqual(offenders, [])


class PersonaAndRoleSkillTests(unittest.TestCase):
    def test_every_persona_is_lean_and_names_its_role_skill(self):
        found = sorted(p.parent.name for p in TEMPLATES.glob("*/PERSONA.md"))
        self.assertEqual(found, sorted(PERSONA_ROLE_SKILLS))
        for name, role in PERSONA_ROLE_SKILLS.items():
            with self.subTest(persona=name):
                path = TEMPLATES / name / "PERSONA.md"
                text = path.read_text(encoding="utf-8")
                self.assertLessEqual(len(text.splitlines()), 120)
                self.assertLessEqual((len(text) + 3) // 4, 1200)
                keys, body = frontmatter(path)
                self.assertEqual(keys.get("name"), name)
                self.assertIn("Commands:", keys.get("description", ""))
                self.assertLessEqual(len(keys["description"]), 1024)
                for heading in (
                    "## Personality Traits & Values",
                    "## Sayings",
                    "## Owned Skills & Handoff Boundary",
                    "## Working Memory & State Gate",
                ):
                    self.assertIn(heading, body)
                self.assertIn("highly ethical expert professionals", body)
                self.assertIn(f".agents/skills/{role}/SKILL.md", body)
                self.assertIn(f"agents/{name}/state.md", body)

    def test_every_role_skill_has_command_procedures_with_recovery(self):
        by_name = dict(packaged_skills())
        for persona, role in PERSONA_ROLE_SKILLS.items():
            with self.subTest(skill=role):
                text = by_name[role].read_text(encoding="utf-8")
                for heading in (
                    "## Owning Persona & Specialization",
                    "## Command Interface",
                    "## Command Procedures",
                ):
                    self.assertIn(heading, text)
                self.assertIn(persona.title(), text)
                procedures = text.split("## Command Procedures", 1)[1]
                self.assertIn("When Preconditions Are Missing / Recovery", procedures)
                self.assertIn("Output & Handoff", procedures)


class StalePointerTests(unittest.TestCase):
    """No active instruction may point at a removed persona skill (STORY-ROLE-4)."""

    STALE = re.compile(
        r"(?<![\w-])skills/(?:" + "|".join(PERSONA_ROLE_SKILLS) + r")(?![\w-])"
        r"|(?<![\w.-])agents/(?:" + "|".join(PERSONA_ROLE_SKILLS) + r")/SKILL\.md"
        r"|(?<![\w/-])\.\./(?:" + "|".join(PERSONA_ROLE_SKILLS) + r")/SKILL\.md"
    )

    def test_active_docs_templates_and_skills_have_no_stale_persona_paths(self):
        repo = REPO_ROOT
        targets = [
            repo / "README.md",
            repo / "AGENTS.md",
            repo / "CLAUDE.md",
            repo / "GEMINI.md",
            repo / "bobp" / "templates" / "README.md",
            ROOT_TEMPLATES / "AGENTS.md.txt",
            repo / "agents" / "bob" / "HELP.md",
            repo / "docs" / "SDLC.md",
        ]
        for root in (repo / "agents" / "templates", TEMPLATES, LIVE_SKILLS):
            targets += [p for p in root.rglob("*") if p.suffix in (".md", ".txt", ".template")]
        targets += list((repo / "bobp" / "templates").glob("*.md"))
        stale = []
        for path in sorted(set(targets)):
            if not path.is_file() or path.name in ("CHAT.md", "CHAT.diagram.md"):
                continue
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if self.STALE.search(line):
                    stale.append(f"{path.relative_to(repo)}:{number}: {line.strip()[:100]}")
        self.assertEqual(stale, [])


class PersonaInvocationWordingTests(unittest.TestCase):
    """Personas are subagents: no instruction may invoke one as `$persona` or `/persona`."""

    STALE = re.compile(
        r"`[$/]<?(?:[Pp]ersona|" + "|".join(PERSONA_ROLE_SKILLS) + r")>?`"
    )

    def test_shipped_and_live_instructions_do_not_use_skill_style_persona_prefixes(self):
        repo = REPO_ROOT
        targets = [repo / "README.md"]
        targets += [repo / "AGENTS.md", repo / "agents" / "bob" / "HELP.md"]
        for root in (TEMPLATES_ROOT, LIVE_SKILLS):
            targets += [p for p in root.rglob("*") if p.suffix in (".md", ".txt")]
        stale = [
            f"{path.relative_to(repo)}:{number}"
            for path in sorted(set(targets))
            if path.is_file()
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
            if self.STALE.search(line)
        ]
        self.assertEqual(stale, [])


if __name__ == "__main__":
    unittest.main()
