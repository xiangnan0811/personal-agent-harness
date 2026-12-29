"""Exercise the retained Bash library with local, synthetic stages only."""
from __future__ import annotations

import os
from pathlib import Path
import select
import shutil
import stat
import subprocess
import time
import unittest

from windows_test_support import TemporaryDirectory

TEMPLATE = (Path(__file__).resolve().parents[1] / "src/codex/skills/work-governance"
            / "references/matt-skills/skills/engineering/wizard/template.sh")
BASH = shutil.which("bash")
PROMPTS = ("ask", "ask_secret")
SAVE = '''
"$1" TOKEN 'Value?'
write_env TOKEN "$TOKEN"
'''


@unittest.skipUnless(os.name == "posix" and BASH, "requires POSIX Bash")
class WizardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        library, marker, _ = TEMPLATE.read_text(encoding="utf-8").partition("\n# STAGES:")
        if not marker:
            raise ValueError("Cannot isolate the wizard library from the example")
        cls.library = library

    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.env_file = self.root / ".env"
        self.options = dict(cwd=self.root, env={"PATH": os.defpath, "HOME": str(self.root),
                                                "TMPDIR": str(self.root), "TERM": "xterm"})

    def invoke(self, prompt, answers, stage=SAVE):
        return subprocess.run([BASH, "-c", self.library + stage, "wizard", prompt],
                              input=answers, capture_output=True, text=True, timeout=5,
                              **self.options)

    def test_existing_distinguishes_absent_empty_and_undecodable(self):
        for data, status in ((b"OTHER=ok\n", 1), (b"TOKEN=\n", 0), (b'TOKEN="$OTHER"\n', 2)):
            with self.subTest(data=data):
                self.env_file.write_bytes(data)
                result = self.invoke("TOKEN", "", '\n_existing "$1"\n')
                self.assertEqual(result.returncode, status, result.stderr)
                self.assertEqual(result.stdout, "")

    def test_undecodable_value_requires_replacement(self):
        for prompt in PROMPTS:
            for old in ('"$OTHER"', r'"a\nb"', r'"a\"b"', '"$OTHER" # keep',
                        "'saved' # keep", '  "saved"'):
                with self.subTest(prompt=prompt, old=old):
                    self.env_file.write_text(f"TOKEN={old}\nKEEP=ok\n", encoding="utf-8")
                    self.env_file.chmod(0o640)
                    result = self.invoke(prompt, "\n\nreplacement\n")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(self.env_file.read_bytes(), b"KEEP=ok\nTOKEN='replacement'\n")
                    self.assertEqual(stat.S_IMODE(self.env_file.stat().st_mode), 0o640)
                    self.assertNotIn(old, result.stdout + result.stderr)
                    if prompt == "ask_secret":
                        self.assertNotIn("replacement", result.stdout + result.stderr)

    def test_eof_does_not_overwrite(self):
        for prompt in PROMPTS:
            for old, answers in ((b'TOKEN="$OTHER"\n', "\n"), (b"TOKEN=known\n", ""),
                                 (b'TOKEN="$OTHER"\n', "\npartial"), (b"TOKEN=known\n", "partial")):
                with self.subTest(prompt=prompt, old=old):
                    self.env_file.write_bytes(old)
                    result = self.invoke(prompt, answers)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(self.env_file.read_bytes(), old)

    def test_multiline_or_unterminated_entry_stops_before_side_effects(self):
        for data in (b'TOKEN="first\nEXAMPLE_FLAG=embedded\nlast"\nKEEP=ok\n',
                     b"OTHER='first\nTOKEN=embedded\nlast'\nKEEP=ok\n",
                     b"TOKEN='it'\\''s\nEXAMPLE_FLAG=embedded\nlast'\nKEEP=ok\n",
                     b'TOKEN="a"b"\nKEEP=ok\n',
                     b'TOKEN="unfinished\nKEEP=ok\n', b'TOKEN="escaped\\"\nlast"\nKEEP=ok\n'):
            for prompt in PROMPTS + ("write_env",):
                with self.subTest(data=data, prompt=prompt):
                    self.env_file.write_bytes(data)
                    stage = '\n"$1" TOKEN replacement\nprintf sent > sent\n'
                    result = self.invoke(prompt, "replacement\n", stage)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertFalse((self.root / "sent").exists())
                    self.assertEqual(self.env_file.read_bytes(), data)
                    self.assertNotIn("embedded", result.stdout + result.stderr)

    def test_missing_and_empty_allow_blank_input(self):
        for prompt in PROMPTS:
            for old in (None, b"TOKEN=\n", b"TOKEN=''\n"):
                with self.subTest(prompt=prompt, old=old):
                    self.env_file.unlink(missing_ok=True)
                    if old is not None:
                        self.env_file.write_bytes(old)
                    result = self.invoke(prompt, "\n")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(self.env_file.read_bytes(), b"TOKEN=''\n")
                    if old is None:
                        self.assertEqual(stat.S_IMODE(self.env_file.stat().st_mode), 0o600)

    def test_enter_keeps_decoded_values(self):
        for prompt in PROMPTS:
            for old, expected in (("plain", "plain"), ('"two words"', "two words"),
                                  ("'trailing\\'", "trailing\\"),
                                  ("O'Brien", "O'Brien"),
                                  (r"'it'\''s saved'", "it's saved")):
                with self.subTest(prompt=prompt, old=old):
                    self.env_file.write_text(f"TOKEN={old}\n", encoding="utf-8")
                    result = self.invoke(prompt, "\n", '\n"$1" TOKEN Value\nprintf %s "$TOKEN" > saved\n')
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual((self.root / "saved").read_bytes(), expected.encode())
                    self.assertNotIn(expected, result.stdout + result.stderr)

    def terminal(self, script, secret=None):
        import termios

        master, slave = os.openpty()
        try:
            with subprocess.Popen([BASH, "-c", script], stdin=slave, stdout=slave,
                                  stderr=slave, **self.options) as process:
                try:
                    if secret is not None:
                        # Sending before read -s takes effect would echo even a correct secret prompt.
                        deadline = time.monotonic() + 5
                        while termios.tcgetattr(slave)[3] & termios.ECHO:
                            if process.poll() is not None or time.monotonic() >= deadline:
                                self.fail("Secret prompt did not disable terminal echo")
                            time.sleep(0.01)
                        os.write(master, secret + b"\n")
                    process.wait(timeout=5)
                finally:
                    if process.poll() is None:
                        process.kill()
                output = b""
                while select.select([master], [], [], 0)[0]:
                    output += os.read(master, 4096)
                self.assertEqual(process.returncode, 0, output)
                return output
        finally:
            os.close(slave)
            os.close(master)

    def test_secret_is_hidden_on_terminal(self):
        secret = b"synthetic'key"
        output = self.terminal(self.library + '\nask_secret TOKEN Value\nwrite_env TOKEN "$TOKEN"\n', secret)
        self.assertNotIn(secret, output)
        self.assertEqual(self.env_file.read_bytes(), b"TOKEN='synthetic'\\''key'\n")

    def test_terminal_styles(self):
        # Deterministic terminfo capabilities, including a color terminal without dim.
        tput = '''
tput() {
    case "$1" in
        colors) [[ $mode != failed ]] || return 1; echo "$colors" ;;
        *) [[ $mode != "$*" ]] || return 1; printf '<%s>' "$*" ;;
    esac
}
'''
        stage = '\nnote ready\nprintf "%s%s%s%s\\n" "$BOLD" "$BLUE" "$GREEN" "$YELLOW"\n'
        plain = [b"  ready", b""]
        styles = b"<bold><setaf 4><setaf 2><setaf 3>"
        for mode in ("missing", "failed", "few", "full", "dim", "bold", "sgr0", "setaf 4", "setaf 2", "setaf 3"):
            with self.subTest(mode=mode):
                prefix = "PATH=/nonexistent\n" if mode == "missing" else (
                    f"mode='{mode}'\ncolors={2 if mode == 'few' else 8}\n" + tput)
                output = self.terminal(prefix + self.library + stage)
                if mode in ("missing", "failed", "few"):
                    self.assertEqual(output.splitlines(), plain)
                else:
                    dim = b"\033[2m" if mode == "dim" else b"<dim>"
                    reset = b"" if mode == "sgr0" else b"<sgr0>"
                    self.assertEqual(output.splitlines(), [b"  " + dim + b"ready" + reset,
                                                          styles.replace(f"<{mode}>".encode(), b"")])
        piped = subprocess.run([BASH, "-c", "mode=full\ncolors=8\n" + tput + self.library + stage],
                               capture_output=True, check=True, timeout=5, **self.options)
        self.assertEqual(piped.stdout.splitlines(), plain)


if __name__ == "__main__":
    unittest.main()
