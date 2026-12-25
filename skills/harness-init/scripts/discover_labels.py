"""Read the GitHub label catalog and recent issue counts without changing the project."""
import argparse
import collections
import json
import os
import re
import subprocess

BUG = re.compile(r"(?<![^\W_])(bugs?|defects?|regressions?|regresiones|regresión|fallos?|error(?:es|s)?|flaky|test[-_ ]infra|toolchain)(?![^\W_])", re.I)
DESCRIPTION = re.compile(r"something isn't working|unexpected behavio[u]?r|does not work|no funciona|comportamiento inesperado", re.I)


def read(*command):
    result = subprocess.run(command, capture_output=True, text=True, timeout=60, check=True)
    return result.stdout.strip()


def repository():
    try:
        remote = read("git", "remote", "get-url", "origin")
    except (OSError, subprocess.SubprocessError):
        return None
    match = re.fullmatch(r"(?:https://(?:[^/@]+@)?github\.com/|git@github\.com:|ssh://git@github\.com/)([\w.-]+/[\w.-]+?)(?:\.git)?/?", remote)
    return match[1] if match else None


def discover(repo):
    report = {"repo": repo, "labels": [], "sample": None, "warnings": []}
    if not repo:
        report["warnings"].append("No GitHub repository selected. Manual labels are available.")
        return report
    labels = {}
    counts = collections.Counter()
    try:
        pages = json.loads(read("gh", "api", "--hostname", "github.com", "--paginate", "--slurp",
                                f"repos/{repo}/labels?per_page=100"))
        labels = {row["name"]: row.get("description") or "" for page in pages for row in page}
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError):
        report["warnings"].append("Cannot read the label catalog. Check gh authentication and repository access.")
    try:
        issues = json.loads(read("gh", "issue", "list", "--repo", "github.com/" + repo,
                                 "--state", "all", "--limit", "200", "--json", "labels"))
        for issue in issues:
            for label in issue["labels"]:
                labels.setdefault(label["name"], label.get("description") or "")
                counts[label["name"]] += 1
        report["sample"] = len(issues)
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError):
        report["warnings"].append("Issue usage unavailable. Suggestions use label metadata only.")
    for name, description in labels.items():
        reason = "name" if BUG.search(name) else "description" if DESCRIPTION.search(description) else None
        report["labels"].append(dict(name=name, reason=reason, count=counts[name] if report["sample"] is not None else None))
    report["labels"].sort(key=lambda row: (not row["reason"], -(row["count"] or 0), row["name"].casefold()))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", nargs="?", default=".")
    parser.add_argument("--repo", help="GitHub OWNER/REPO instead of origin")
    args = parser.parse_args()
    os.chdir(args.project)
    repo = args.repo or repository()
    if repo and not re.fullmatch(r"[a-zA-Z0-9-]+/[a-zA-Z0-9_][a-zA-Z0-9_.-]*", repo):
        parser.error("Use OWNER/REPO.")
    print(json.dumps(discover(repo), ensure_ascii=False))
