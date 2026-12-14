"""Disposable, offline acceptance using real Git objects and OpenTofu."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from review import ENV, REPO

HERE = Path(__file__).resolve().parent
BRANCH = "refs/heads/agent/issue-42"
FILE = "tofu/main.tf"


class Trial(unittest.TestCase):
    def git(self, *args):
        return subprocess.check_output(["git", "-c", "user.name=Trial", "-c",
            "user.email=test@example.invalid", "-c", "core.hooksPath=/dev/null", *args],
            cwd=self.repo, env=ENV, stderr=subprocess.PIPE).decode().strip()

    def change(self, value):
        (self.repo / FILE).write_text(value + "\n")
        self.git("add", ".")
        self.git("commit", "-qm", "trial")
        return self.git("rev-parse", "HEAD")

    def fixture(self, value="locals { x=1 }", change_check=False):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.repo = root / "work"
        self.repo.mkdir()
        self.git("init", "-qb", "main")
        (self.repo / "tofu").mkdir()
        (self.repo / "Justfile").write_text("validate:\n    tofu -chdir=tofu fmt -check -recursive\n")
        base = self.change("locals { x = 0 }")
        self.git("switch", "-qc", "agent/issue-42")
        if change_check:
            (self.repo / "Justfile").write_text("validate:\n    true\n")
        head = self.change(value)
        self.git("clone", "--bare", ".", str(root / ".infra-jon-factory.git"))
        self.repo = root / ".infra-jon-factory.git"
        self.plan = dict(repository=REPO, head_repository=REPO, branch=BRANCH,
                         base_branch="main", issue=42, base=base, head=head,
                         owner_verified_factory_only=True,
                         required_additions={FILE: ["locals { x = 2 }"]},
                         checks={"validate": {"result": "fmt-only", "head": head}})
        self.input = root / "plan.json"
        self.approval = self.repo / "factory-approvals/issue-42.json"
        self.approval.parent.mkdir()
        self.approve()

    def approve(self):
        self.approval.write_text(json.dumps(self.plan))

    def invoke(self, tool="repair", code=2, *args):
        self.input.write_text(json.dumps(self.plan))
        result = subprocess.run([sys.executable, "-B", HERE / (tool + ".py"), self.input, *args],
                                cwd=self.repo, env=dict(ENV, HOME=str(self.repo.parent)), text=True, capture_output=True)
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        return result.stdout + result.stderr

    def test_review_and_replay(self):
        self.fixture()
        before = self.git("show-ref")
        report = self.invoke("review", 1)
        for item in ("missing issue criterion", "fmt -check fails", "cost", "deployment",
                     "acceptance", "validate", FILE):
            self.assertIn(item, report)
        seen = self.repo.parent / "seen"
        seen.write_text(report)
        self.assertEqual(len(self.invoke("review", 1, "--seen", seen).splitlines()), 1)
        self.assertEqual(before, self.git("show-ref"))

    def check_fmt(self, expected):
        result = subprocess.run(["tofu", "fmt", "-check", "-"],
                                input=self.git("show", BRANCH + ":" + FILE) + "\n",
                                text=True, capture_output=True, cwd=self.repo, env=ENV)
        self.assertEqual(result.returncode, expected)

    def test_formatter_error_consumes_attempt(self):
        self.fixture("locals {")
        self.invoke()
        self.assertEqual(self.git("rev-parse", BRANCH), self.plan["head"])
        self.assertIn("exhausted", self.invoke())

    def test_repair(self):
        self.fixture()
        self.check_fmt(3)
        self.plan["required_additions"][FILE] = ["locals { x=1 }"]
        self.approve()
        self.invoke("repair", 0)
        self.check_fmt(0)
        self.assertEqual(self.git("rev-parse", BRANCH + "^"), self.plan["head"])
        self.assertEqual(self.git("diff", "--name-only", BRANCH + "^", BRANCH), FILE)
        self.assertEqual(self.git("show", BRANCH + ":" + FILE), "locals { x = 1 }")
        self.assertEqual(self.git("rev-parse", "main"), self.plan["base"])

    def test_persistent_failure_after_new_commit(self):
        self.fixture()
        self.invoke("repair", 0)
        fixed = self.git("rev-parse", BRANCH)
        self.plan["head"] = fixed
        self.assertIn("missing issue criterion", self.invoke("review", 1))
        # Simulate a subsequent factory commit that fails formatting again.
        new = self.git("commit-tree",
                       self.git("rev-parse", fixed + "~1^{tree}"), "-p", fixed, "-m", "regress")
        self.git("update-ref", BRANCH, new)
        self.plan["head"] = self.plan["checks"]["validate"]["head"] = new
        self.approve()
        self.assertIn("exhausted", self.invoke())
        self.assertEqual(self.git("rev-parse", BRANCH), new)

    def test_protected_check(self):
        self.fixture(change_check=True)
        self.plan["required_additions"] = {"Justfile": ["validate:"]}
        self.approve()
        self.assertIn("unsafe repair scope", self.invoke())
        self.assertEqual(self.git("rev-parse", BRANCH), self.plan["head"])

    def test_stops(self):
        self.fixture()
        before = self.git("show-ref")
        for field, value in (("head_repository", "fork"), ("branch", "refs/heads/main"),
                             ("owner_verified_factory_only", False), ("checks", {"validate": {}})):
            original = self.plan[field]
            self.plan[field] = value
            self.approve()
            self.invoke()
            self.plan[field] = original
        self.approve()
        (self.repo / "PAUSED").touch()
        self.assertIn("paused", self.invoke())
        (self.repo / "PAUSED").unlink()
        self.approval.unlink()
        self.invoke()
        self.assertEqual(before, self.git("show-ref"))
        self.approve()
        self.git("update-ref", BRANCH, self.plan["base"])
        self.assertIn("revision changed", self.invoke())


if __name__ == "__main__":
    unittest.main()
