"""Offline Phase 3 examples. Run with python3 docs/software-factory/claim_examples.py."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

# Synthetic results of complete review, including owner, revision and event IDs.
approved = (42, 1234, 7, 9)


def gate(current, *, expected=None, branch=None, pr=None, overlap=False, complete=True):
    if not complete or current != approved or overlap:
        return "stop"
    if pr:
        return "report"
    if branch != expected:
        return "stop"
    return "claim" if expected is None else "continue"


def examples():
    assert gate(approved) == "claim"
    assert gate(approved, branch="stale") == "stop"
    assert gate(approved, overlap=True) == "stop"
    assert gate(approved, complete=False) == "stop"
    for state in ("draft", "open", "closed", "merged"):
        assert gate(approved, pr=state) == "report"
    for current in (None, (42, 1234, 8, 9), (42, 1234, 7, 10)):
        assert gate(current, expected="mine", branch="mine") == "stop"

    with TemporaryDirectory() as directory:
        remote = str(Path(directory) / "remote.git")

        def git(*args, check=True):
            return run(["git", "-c", "protocol.allow=never", "-c",
                        "protocol.file.allow=always", *args], cwd=directory,
                       capture_output=True, text=True, check=check)

        git("init", "--bare", remote)
        git("init", "worker")

        def commit(name):
            git("-C", "worker", "-c", "user.name=Example", "-c",
                "user.email=test@example.invalid", "commit", "--allow-empty", "-m", name)
            return git("-C", "worker", "rev-parse", "HEAD").stdout.strip()

        base = commit("main")
        first = commit("attempt A")
        git("-C", "worker", "checkout", "--detach", base)
        second = commit("attempt B")
        ref = "refs/heads/agent/issue-42"

        def claim(oid):
            return git("-C", "worker", "push", "--force-with-lease=" + ref + ":",
                       remote, oid + ":" + ref, check=False).returncode

        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(claim, [first, second]))
        assert results.count(0) == 1
        winner = [first, second][results.index(0)]
        assert claim(commit("replay")) != 0
        tip = git("--git-dir", remote, "rev-parse", ref).stdout.strip()
        assert gate(approved, branch=tip, expected=winner) == "continue"
        assert gate(approved, branch=tip, expected=base) == "stop"
        assert gate(approved, branch=None, expected=winner) == "stop"
        assert gate(approved, branch=tip, expected=winner, pr="draft") == "report"


if __name__ == "__main__":
    examples()
    print("Offline claim examples passed")
