"""One supervised local formatting repair in the owner's dedicated bare mirror."""
import json
from pathlib import Path
import re
import sys

from review import formatted, git, main, require, snapshot


def transaction(branch, plan, commands):
    data = f"verify refs/heads/main {plan['base']}\n" + commands
    git("update-ref", "--no-deref", "--stdin", data=data.encode())


def repair(plan):
    require(Path.cwd() == Path.home().resolve() / ".infra-jon-factory.git" and
            git("rev-parse", "--is-bare-repository").strip() == b"true" and
            git("rev-parse", "--absolute-git-dir").decode().strip() == str(Path.cwd()),
            "run at the root of the dedicated bare mirror")
    branch, start, paths = snapshot(plan)
    task = f"issue-{plan['issue']}"
    spent = "refs/factory/attempts/" + task
    head = plan["head"]
    print(f"#{plan['issue']} {head} Validate: inspect current failure in {', '.join(paths)}",
          file=sys.stderr, flush=True)
    require(not git("for-each-ref", "--format=%(refname)", spent),
            "attempt exhausted, inspect remaining CI failure manually")
    approval = Path("factory-approvals") / (task + ".json")

    def authorized():
        require(not Path("PAUSED").exists(), "repair paused")
        require(plan.get("owner_verified_factory_only") is True and
                json.loads(approval.read_text()) == plan,
                "missing approval or human change")

    authorized()
    require(plan["checks"]["validate"] == {"head": head, "result": "fmt-only"},
            "unclear CI failure, inspect Validate manually")
    require(start == plan["base"] and len(paths) == 1 and
            re.fullmatch(r"tofu/[A-Za-z0-9_-]+\.tf", paths[0]) and
            list(plan["required_additions"]) == paths, "unsafe repair scope")
    path = paths[0]
    require(git("ls-tree", head, "--", path).startswith(b"100644 blob "),
            "expected regular file")
    authorized()
    transaction(branch, plan, f"verify {branch} {head}\ncreate {spent} {head}\n")
    # Even a crash, mismatch or failed formatter now consumes the task's budget.
    original = git("cat-file", "blob", head + ":" + path)
    fixed = formatted(original)
    require(fixed and fixed != original and formatted(fixed) == fixed,
            "format failure not reproduced or persists")
    blob = git("hash-object", "-w", "--stdin", data=fixed).strip()
    for directory, name in (("tofu", path.split("/")[1]), ("", "tofu")):
        entries = git("ls-tree", "-z", head + ":" + directory).split(b"\0")[:-1]
        for i, entry in enumerate(entries):
            metadata, filename = entry.split(b"\t", 1)
            if filename == name.encode():
                entries[i] = metadata.rsplit(b" ", 1)[0] + b" " + blob + b"\t" + filename
                break
        else:
            raise ValueError("missing tree entry")
        blob = git("mktree", "-z", data=b"\0".join(entries) + b"\0").strip()
    tree = blob.decode()
    require(git("diff", "--name-only", head, tree).decode().splitlines() == paths,
            "unexpected repair diff")
    commit = git("-c", "user.name=Factory", "-c", "user.email=factory@example.invalid",
                 "commit-tree", tree, "-p", head, "-m", f"Format {path} for {task}").decode().strip()
    authorized()
    transaction(branch, plan, f"verify {spent} {head}\nupdate {branch} {commit} {head}\n")
    print(f"Local candidate {commit}. Formatting passed. Full CI pending. "
          "Owner must review and validate. Escalate any failure, no retries.")
    return 0


if __name__ == "__main__":
    sys.exit(main(repair))
