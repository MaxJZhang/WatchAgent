import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.ci_scope import android_tasks

HOOKS = Path(__file__).resolve().parents[1] / ".githooks"


class ScopeTest(unittest.TestCase):
    def test_docs_and_tools_skip_apks(self):
        self.assertEqual(android_tasks(["README.md", "docs/a.md", "scripts/check_docs.py"]), [])

    def test_module_moves_and_unknown_inputs(self):
        self.assertEqual(android_tasks(["wear/src/a.kt", "docs/b.md"]), ["wear"])
        self.assertEqual(android_tasks(["mobile/build.gradle.kts"]), ["mobile"])
        self.assertEqual(set(android_tasks(["mobile/a", "wear/a"])), {"wear", "mobile"})
        for path in ["gradle.properties", "shared/api.kt", ".github/workflows/ci.yml"]:
            self.assertEqual(set(android_tasks([path])), {"wear", "mobile"})


class PushTest(unittest.TestCase):
    def test_local_remote_only(self):
        with tempfile.TemporaryDirectory() as folder:
            env = {k: v for k, v in os.environ.items()
                   if not k.startswith("GIT_") and k != "WATCHAGENT_SYNC"}
            env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                       GIT_ALLOW_PROTOCOL="file")

            def git(*args, reason=None, success=True):
                result = subprocess.run(
                    ["git", "-c", f"core.hooksPath={HOOKS}", "-c", "user.name=Test",
                     "-c", "user.email=test@example.invalid", *args],
                    cwd=folder, env={**env, "WATCHAGENT_SYNC": reason or ""},
                    capture_output=True, text=True,
                )
                self.assertEqual(result.returncode == 0, success, result.stderr)
                return result.stdout.strip()

            git("init", "--object-format=sha256", "-b", "main")
            git("init", "--object-format=sha256", "--bare", "remote.git")
            git("remote", "add", "origin", "./remote.git")
            git("commit", "--allow-empty", "-m", "first")
            git("push", "origin", "main", success=False)
            self.assertEqual(git("ls-remote", "origin"), "")
            git("push", "origin", "main", reason="module")
            git("commit", "--allow-empty", "-m", "second")
            git("push", "origin", "main", reason="auto", success=False)
            git("push", "origin", "main:other", reason="manual", success=False)
            git("push", "origin", "main", "main:other", reason="module", success=False)
            git("push", "origin", "main", reason="manual")
            git("push", "origin", ":main", reason="manual", success=False)
            git("checkout", "--orphan", "other")
            git("commit", "--allow-empty", "-m", "unrelated")
            git("branch", "-M", "main")
            git("push", "--force", "origin", "main", reason="module", success=False)
