"""Review an operator-pinned Git snapshot without checking out PR code."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

REPO = "jonsolakis/infra-jon"
ENV = {"PATH": os.environ["PATH"], "GIT_NO_REPLACE_OBJECTS": "1",
       "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def git(*args, data=None):
    return subprocess.run(["git", "-c", "core.hooksPath=/dev/null", *args],
                          input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          check=True, env=ENV).stdout


def oid(ref):
    return git("rev-parse", "--verify", ref).decode().strip()


def snapshot(plan):
    n = plan["issue"]
    require(type(n) is int and n > 0, "invalid task")
    branch = f"refs/heads/agent/issue-{n}"
    require(plan["repository"] == plan["head_repository"] == REPO and
            plan["branch"] == branch and plan["base_branch"] == "main",
            "fork or unexpected branch")
    base, head = plan["base"], plan["head"]
    require(oid("refs/heads/main") == base and oid(branch) == head and base != head,
            "revision changed")
    ancestor = git("merge-base", "--all", base, head).decode().strip()
    require(re.fullmatch("[0-9a-f]{40}", ancestor), "ambiguous history")
    names = git("diff", "--no-renames", "--name-only", "-z", ancestor, head)
    paths = names.decode().split("\0")[:-1]
    require(paths and all(re.fullmatch(r"[a-zA-Z0-9_./@+-]+", p) for p in paths),
            "empty or unsupported diff")
    return branch, ancestor, paths


def formatted(blob):
    with tempfile.TemporaryDirectory() as tmp:
        return subprocess.run(["tofu", "fmt", "-"], cwd=tmp, input=blob,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              env={"PATH": ENV["PATH"], "HOME": tmp},
                              check=True, timeout=15).stdout


def review(plan, seen):
    _, start, paths = snapshot(plan)
    scope = plan["required_additions"]
    require(isinstance(scope, dict) and scope, "missing issue criteria")
    head = plan["head"]
    findings = []

    def report(path, reason):
        key = json.dumps([REPO, plan["issue"], path, reason, scope], sort_keys=True)
        token = hashlib.sha256(key.encode()).hexdigest()
        findings.append(token)
        if token not in seen:
            print(token, path, reason)

    for path in sorted(set(paths) | set(scope)):
        if path not in scope:
            report(path, "outside approved issue scope")
        elif path not in paths:
            report(path, "missing requested change")
        else:
            lines = scope[path]
            require(isinstance(lines, list) and lines and
                    all(isinstance(s, str) and s.strip() for s in lines),
                    "missing expected lines")
            diff = git("diff", "--no-ext-diff", "--no-textconv", "--no-renames",
                       "-U0", start, head, "--", path).splitlines()
            for i, line in enumerate(lines, 1):
                if b"+" + line.encode() not in diff:
                    report(path, f"missing issue criterion {i}")
        if path.startswith("tofu/") and path.endswith(".tf") and path in paths:
            try:
                blob = git("cat-file", "blob", head + ":" + path)
                if formatted(blob) != blob:
                    report(path, "tofu fmt -check fails")
            except subprocess.SubprocessError:
                report(path, "cannot verify formatting")
        if path.startswith(("apps/", "clusters/")):
            report(path, "inspect Flux deployment on merge and workload cost")
        elif path.startswith(("tofu/", "helmfile/", "manifests/")):
            report(path, "inspect capacity, cost and manual deployment impact")
        elif path.startswith(".github/"):
            report(path, "inspect Actions usage, permissions and checks")
    for check in ("validate", "acceptance"):
        if plan["checks"].get(check) != {"head": head, "result": "pass"}:
            report(paths[0], f"{check} failed or lacks current evidence")
    for impact in ("cost", "deployment"):
        if plan.get(impact) != {"head": head, "reviewed": True}:
            report(paths[0], f"missing current {impact} assessment")
    snapshot(plan)
    print(f"#{plan['issue']} {head} findings={len(findings)} including previously reported")
    return int(bool(findings))


def main(action):
    parser = argparse.ArgumentParser()
    parser.add_argument("plan", type=Path)
    if action == review:
        parser.add_argument("--seen", type=Path)
    args = parser.parse_args()
    try:
        plan = json.loads(args.plan.read_text())
        if action == review:
            seen = set(args.seen.read_text().split()) if args.seen else set()
            return review(plan, seen)
        return action(plan)
    except (OSError, subprocess.SubprocessError, TypeError, KeyError, AttributeError,
            ValueError) as error:
        reason = str(error) if type(error) is ValueError else "unverified input or command failure"
        print(f"STOP: {reason}. Escalate to owner. Pause by skipping further runs.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(review))
