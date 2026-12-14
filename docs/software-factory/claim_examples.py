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


def examples(scenario):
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

        def commit(name, *, empty=True):
            git("-C", "worker", "-c", "user.name=Example", "-c",
                "user.email=test@example.invalid", "commit", *(["--allow-empty"] if empty else []), "-m", name)
            return git("-C", "worker", "rev-parse", "HEAD").stdout.strip()

        base = commit("main")
        first = commit("attempt A")
        git("-C", "worker", "checkout", "--detach", base)
        second = commit("attempt B")
        ref = "refs/heads/agent/issue-42"

        def claim(oid):
            return git("-C", "worker", "push", "--force-with-lease=" + ref + ":",
                       remote, oid + ":" + ref, check=False).returncode

        # Synthetic preflight before any simulated issue write.
        prs = []
        writes = []

        def start(current, *, scope="document validation", access=True):
            if scope != "document validation" or not access:
                return "review"
            branch = git("--git-dir", remote, "rev-parse", "--verify", "--quiet",
                         ref, check=False).stdout.strip() or None
            result = gate(current, branch=branch, pr=prs)
            if result == "claim":
                writes.append("claim")
            return result

        assert start(None) == "stop"
        assert start((42, 1234, 8, 9)) == "stop"
        for scope in ("unclear", "deploy"):
            assert start(approved, scope=scope) == "review"
        assert start(approved, access=False) == "review"
        assert not writes and not prs
        assert start(approved) == "claim"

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

        assert start(approved) == "stop"
        git("-C", "worker", "checkout", "--detach", winner)
        path = Path(directory) / "worker" / "README.md"

        def publish(*, current=approved, access=True, checks=True, extra=False):
            expected = winner

            def ready():
                actual = git("--git-dir", remote, "rev-parse", ref).stdout.strip()
                return access and gate(current, expected=expected, branch=actual,
                                       pr=prs) == "continue"

            if not ready():
                return "review"
            path.write_text("Run `just validate`.\n")
            writes.append("edit")
            if extra:
                (path.parent / "unexpected").touch()
            if not ready():
                return "review"
            git("-C", "worker", "add", "README.md")
            status = git("-C", "worker", "status", "--porcelain").stdout
            if status != "A  README.md\n" or not checks:
                return "review"
            git("-C", "worker", "diff", "--cached", "--check", base)
            tree = git("-C", "worker", "write-tree").stdout.strip()
            if not ready():
                return "review"
            oid = commit("Document validation", empty=False)
            writes.append("commit")
            git("-C", "worker", "merge-base", "--is-ancestor", winner, oid)
            if git("-C", "worker", "rev-parse", "HEAD^{tree}").stdout.strip() != tree:
                return "review"
            if not ready():
                return "review"
            git("-C", "worker", "push", "--force-with-lease=" + ref + ":" + expected,
                remote, oid + ":" + ref)
            writes.append("push")
            expected = oid
            if not ready():
                return "review"
            prs.append(("main", "agent/issue-42", oid, "Related issue #42"))
            writes.append("PR")
            return "published"

        assert publish(current=(42, 1234, 8, 9)) == "review"
        assert publish(access=False) == "review"
        assert writes == ["claim"] and not path.exists()
        if scenario != "success":
            assert publish(checks=scenario != "failed checks",
                           extra=scenario == "extra file") == "review"
            assert writes == ["claim", "edit"] and not prs
            return
        assert publish() == "published"
        published = git("--git-dir", remote, "rev-parse", ref).stdout.strip()
        assert published != winner
        assert start(approved) == "report"
        assert prs == [("main", "agent/issue-42", published, "Related issue #42")]
        assert writes == ["claim", "edit", "commit", "push", "PR"]


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without Python optimization")
    for scenario in ("failed checks", "extra file", "success"):
        examples(scenario)
    print("Offline claim and worker examples passed")
