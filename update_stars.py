#!/usr/bin/env python3
"""Update stars.json from GitHub. For maintainers; not part of the installed skill.

Needs the GitHub CLI (gh). It sends only the public repository names. If one
repository cannot be read, its last count is kept and the name is reported.
"""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import os
import subprocess
import sys
from urllib.parse import urlsplit

from bioskills import ROOT, load_catalog, requirements

# Sources whose public page is not the repository itself.
REPOSITORIES = {"clawbio": "ClawBio/ClawBio"}


def repositories(sources):
    return {sid: REPOSITORIES.get(sid) or "/".join(urlsplit(source["url"]).path.strip("/").split("/")[:2])
            for sid, source in sources.items()}


def github_stars(repository):
    run = subprocess.run([os.environ.get("GH_BIN", "gh"), "api", f"repos/{repository}",
                          "--jq", ".stargazers_count"], capture_output=True, text=True, timeout=20)
    if run.returncode or not run.stdout.strip().isdigit():
        return None
    return int(run.stdout)


def update(data, read=github_stars):
    """Return the new file contents, the changed counts and the failed sources."""
    previous = data.stars["stars"]
    repos = repositories(data["sources"])
    with ThreadPoolExecutor(4) as pool:
        counts = dict(zip(repos, pool.map(read, repos.values())))
    failed = sorted(sid for sid, count in counts.items() if count is None)
    requirements(len(failed) <= len(counts) // 4, "too many repositories could not be read")
    stars = {}
    for sid in sorted(counts):
        count = previous.get(sid) if counts[sid] is None else counts[sid]
        if count is not None:
            stars[sid] = count
    changed = {sid: (previous.get(sid), count) for sid, count in stars.items()
               if previous.get(sid) != count}
    return {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "stars": stars}, changed, failed


def main():
    try:
        value, changed, failed = update(load_catalog(ROOT / "catalog.json"))
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"update_stars: {error}", file=sys.stderr)
        return 1
    (ROOT / "stars.json").write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"sources": len(value["stars"]), "changed": len(changed), "failed": failed}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
