import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location("public_check", Path(__file__).resolve().parents[1] / "scripts/check_public.py")
checker = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(checker)


class PublicCheckTests(unittest.TestCase):
    def test_interpolated_api_routes_do_not_hide_real_personal_paths(self):
        route = "fetch(`/users/${id}`)"
        personal = "/" + "Users/fixture/private.txt"
        self.assertEqual([], checker.inspect_text(route))
        self.assertEqual([(1, "personal_path")], checker.inspect_text(route + " " + personal))

    def test_detection_redacts_values(self):
        email = "person" + "@" + "example.invalid"
        path = "C:" + "/Users/" + "example/private"
        result = checker.inspect_text(email + "\n" + path + "\n" + "private-demo", ["private-demo"])
        self.assertEqual([(1, "email"), (2, "personal_path"), (3, "private_term")], result)
        self.assertNotIn(email, str(result))

    def test_working_tree_ignores_reserved_fixture_emails(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)

            def git(*args):
                return subprocess.run(["git", "-C", name, *args], check=True, capture_output=True)

            git("init", "-q")
            git("config", "user.name", "Fixture Author")
            git("config", "user.email", "fixture" + "@" + "example.invalid")
            (root / "note.txt").write_text("contact fixture" + "@" + "example.invalid\n")
            git("add", ".")
            git("commit", "-qm", "fixture")
            findings = checker.check(root)
            self.assertFalse(any(item.get("category") == "email" for item in findings))

    def test_history_finds_removed_private_material(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            def git(*args):
                return subprocess.run(["git", "-C", name, *args], check=True, capture_output=True)
            git("init", "-q")
            git("config", "user.name", "Fixture Author")
            git("config", "user.email", "fixture" + "@" + "example.invalid")
            (root / "note.txt").write_text("removed-private-fixture")
            git("add", ".")
            git("commit", "-qm", "fixture")
            (root / "note.txt").write_text("generic")
            git("add", ".")
            git("commit", "-qm", "sanitize")
            self.assertEqual([], checker.check(root, deny_terms=["removed-private-fixture"]))
            findings = checker.check(root, "HEAD", ["removed-private-fixture"])
            self.assertTrue(any(f["category"] == "private_term" for f in findings))
            self.assertTrue(any(f["category"] == "unapproved_commit_identity" for f in findings))

    def test_cli_exit_codes_distinguish_pass_review_and_error(self):
        import contextlib
        import io
        import json

        def run(*argv):
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = checker.main(list(argv))
            return code, json.loads(output.getvalue())

        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            subprocess.run(["git", "-C", name, "init", "-q"], check=True, capture_output=True)
            (root / "note.txt").write_text("generic\n")
            code, payload = run("--repo", name)
            self.assertEqual(0, code)
            self.assertEqual("pass", payload["status"])
            code, payload = run("--repo", name, "--deny-term", "generic")
            self.assertEqual(1, code)
            self.assertEqual("needs_review", payload["status"])
            self.assertTrue(payload["findings"])
            code, payload = run("--repo", str(root / "missing"))
            self.assertEqual(2, code)
            self.assertEqual("error", payload["status"])


if __name__ == "__main__":
    unittest.main()
