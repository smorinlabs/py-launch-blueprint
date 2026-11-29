# Copyright (c) 2026, Steve Morin
#
# Permission is hereby granted, free of charge, to any person obtaining a copy of
# this software and associated documentation files (the "Software"), to deal in
# the Software without restriction, including without limitation the rights to
# use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of
# the Software, and to permit persons to whom the Software is furnished to do so,
# subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS
# FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR
# COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER
# IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN
# CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

"""Static Python public-API breaking-change check via ``griffe`` (ADR 0020).

Compares the current ``src/<pkg>`` public API against the latest reachable
library-first Git tag (or an explicit ``--against <ref>``). Skips cleanly with
an explicit notice when no library-first baseline tag exists yet (for example
before the first post-ADR-0020 release or in a freshly stamped ``template-press``
repo), after verifying ``griffe`` can load the current package cleanly.
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import griffe

ROOT = Path(__file__).resolve().parents[1]
BREAKING_COMMIT_RE = re.compile(
    r"^(?:[a-z]+(?:\([^)]+\))?!:|BREAKING[ -]CHANGE:)", re.MULTILINE
)


def _exe(name: str) -> str:
    resolved = shutil.which(name)
    if resolved is None:
        raise FileNotFoundError(f"required executable not found on PATH: {name}")
    return resolved


def _git(*args: str, cwd: Path = ROOT) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603 - explicit git inspection
        [_exe("git"), *args],
        cwd=cwd,
        text=True,
        capture_output=True,
        check=False,
    )


def _module_name(root: Path = ROOT) -> str:
    pyproject = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    return str(pyproject["tool"]["uv"]["build-backend"]["module-name"])


def _peeled_commit(ref: str, *, root: Path = ROOT) -> str | None:
    res = _git("rev-parse", f"{ref}^{{commit}}", cwd=root)
    if res.returncode != 0:
        return None
    commit = res.stdout.strip()
    return commit or None


def _is_library_first_tag(tag: str, module_name: str, *, root: Path = ROOT) -> bool:
    """Return True if ``tag`` already has the post-ADR-0020 library-first layout."""
    # Positive marker introduced by ADR 0020: core/_version.py exists and
    # neither legacy core/format.py nor core/logging.py is present.
    marker = _git(
        "cat-file", "-e", f"{tag}:src/{module_name}/core/_version.py", cwd=root
    )
    if marker.returncode != 0:
        return False
    legacy_format = _git(
        "cat-file", "-e", f"{tag}:src/{module_name}/core/format.py", cwd=root
    )
    legacy_logging = _git(
        "cat-file", "-e", f"{tag}:src/{module_name}/core/logging.py", cwd=root
    )
    return legacy_format.returncode != 0 and legacy_logging.returncode != 0


def find_baseline_tag(
    module_name: str, *, root: Path = ROOT, exclude_head: bool = False
) -> str | None:
    """Return the latest reachable ``v*`` tag on the library-first layout, or None.

    Only tags merged into ``HEAD`` are considered so tags on divergent branches
    are never selected ahead of a reachable ancestor. When ``exclude_head`` is
    True (e.g. during a tag-triggered release build), tags pointing to ``HEAD``
    itself are skipped so the release is compared against the previous tag.
    """
    tags = _git(
        "tag", "--list", "v*", "--merged", "HEAD", "--sort=-v:refname", cwd=root
    )
    if tags.returncode != 0:
        return None
    head_commit = _peeled_commit("HEAD", root=root) if exclude_head else None
    for raw in tags.stdout.splitlines():
        tag = raw.strip()
        if not tag:
            continue
        if head_commit is not None and _peeled_commit(tag, root=root) == head_commit:
            continue
        if _is_library_first_tag(tag, module_name, root=root):
            return tag
    return None


def has_declared_breaking_change(since_ref: str, *, root: Path = ROOT) -> bool:
    """Return True if any commit since ``since_ref`` declares a breaking change."""
    log = _git("log", f"{since_ref}..HEAD", "--format=%B", cwd=root)
    if log.returncode != 0:
        return False
    return bool(BREAKING_COMMIT_RE.search(log.stdout))


def check_api_compat(
    module_name: str,
    *,
    root: Path = ROOT,
    against: str | None = None,
    exclude_head: bool = False,
    fmt: str = "oneline",
    allow_declared_breaking: bool = False,
) -> int:
    """Run the Griffe compatibility check and return a process exit code.

    Exit codes:
        * ``0`` — compatible, no baseline tag yet (current package loads cleanly),
          or breakages waived via ``allow_declared_breaking`` with a matching
          conventional breaking-change commit.
        * ``1`` — breaking public-API changes detected without a waiver.
        * ``2`` — comparison execution failure (e.g. invalid Git ref, worktree
          creation error, or Griffe load error); never waived.
    """
    baseline = against or find_baseline_tag(
        module_name, root=root, exclude_head=exclude_head
    )

    if baseline is None:
        print(
            f"INFO: no library-first baseline tag found for {module_name} — "
            "verifying griffe loads current package cleanly."
        )
        try:
            pkg = griffe.load(module_name, search_paths=[root / "src"])
        except Exception as exc:
            print(f"ERROR: griffe failed to load {module_name}: {exc}", file=sys.stderr)
            return 2
        if not getattr(pkg, "exports", None):
            print(
                f"ERROR: {module_name} loaded with empty __all__ exports",
                file=sys.stderr,
            )
            return 2
        return 0

    print(
        f"==> Checking public API compatibility for {module_name} against {baseline}..."
    )
    try:
        old_package = griffe.load_git(
            module_name,
            ref=baseline,
            repo=root,
            search_paths=["src"],
            resolve_aliases=True,
        )
        new_package = griffe.load(
            module_name,
            search_paths=[root / "src"],
            resolve_aliases=True,
        )
        breakages = list(griffe.find_breaking_changes(old_package, new_package))
    except Exception as exc:
        print(
            f"ERROR: griffe comparison against {baseline} failed to execute: {exc}",
            file=sys.stderr,
        )
        return 2

    if not breakages:
        return 0

    style = griffe.ExplanationStyle(fmt)
    for breakage in breakages:
        print(breakage.explain(style=style), file=sys.stderr)

    if allow_declared_breaking and has_declared_breaking_change(baseline, root=root):
        print(
            f"WARN: breaking API changes detected against {baseline}, "
            "allowed because commits declare a breaking change."
        )
        return 0
    return 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--against",
        default=None,
        help="Explicit Git ref to compare against (default: latest reachable library-first v* tag).",
    )
    parser.add_argument(
        "--exclude-head",
        action="store_true",
        help="Skip tags pointing at HEAD (use in release tag builds to compare against the prior tag).",
    )
    parser.add_argument(
        "--format",
        default="oneline",
        choices=[e.value for e in griffe.ExplanationStyle],
        help="Griffe output format.",
    )
    parser.add_argument(
        "--allow-declared-breaking",
        action="store_true",
        help="Warn instead of failing when commits since baseline declare feat!:/BREAKING CHANGE.",
    )
    args = parser.parse_args()

    module_name = _module_name(ROOT)
    return check_api_compat(
        module_name,
        root=ROOT,
        against=args.against,
        exclude_head=args.exclude_head,
        fmt=args.format,
        allow_declared_breaking=args.allow_declared_breaking,
    )


if __name__ == "__main__":
    raise SystemExit(main())
