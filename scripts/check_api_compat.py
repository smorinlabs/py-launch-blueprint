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

"""Static Python public-API breaking-change check via ``griffe check`` (ADR 0020).

Compares the current ``src/<pkg>`` public API against the latest library-first
Git tag (or an explicit ``--against <ref>``). Skips cleanly with an explicit
notice when no library-first baseline tag exists yet (for example before the
first post-ADR-0020 release or in a freshly stamped ``template-press`` repo),
after verifying ``griffe`` can load the current package cleanly.
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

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


def find_baseline_tag(module_name: str, *, root: Path = ROOT) -> str | None:
    """Return the latest reachable ``v*`` tag on the library-first layout, or None."""
    tags = _git("tag", "--list", "v*", "--sort=-v:refname", cwd=root)
    if tags.returncode != 0:
        return None
    for raw in tags.stdout.splitlines():
        tag = raw.strip()
        if not tag:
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


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--against",
        default=None,
        help="Explicit Git ref to compare against (default: latest library-first v* tag).",
    )
    parser.add_argument(
        "--format",
        default="oneline",
        choices=["oneline", "verbose", "markdown", "github", "azdo"],
        help="Griffe output format.",
    )
    parser.add_argument(
        "--allow-declared-breaking",
        action="store_true",
        help="Warn instead of failing when commits since baseline declare feat!:/BREAKING CHANGE.",
    )
    args = parser.parse_args()

    module_name = _module_name(ROOT)
    baseline = args.against or find_baseline_tag(module_name, root=ROOT)

    if baseline is None:
        print(
            f"INFO: no library-first baseline tag found for {module_name} — "
            "verifying griffe loads current package cleanly."
        )
        load_res = subprocess.run(  # noqa: S603
            [
                sys.executable,
                "-c",
                f"import griffe; pkg = griffe.load({module_name!r}, search_paths=['src']); "
                "assert pkg.exports, 'expected non-empty __all__ exports'",
            ],
            cwd=ROOT,
            check=False,
        )
        return load_res.returncode

    print(
        f"==> Checking public API compatibility for {module_name} against {baseline}..."
    )
    res = subprocess.run(  # noqa: S603
        [
            _exe("griffe"),
            "check",
            "--search",
            "src",
            module_name,
            "--against",
            baseline,
            "--format",
            args.format,
        ],
        cwd=ROOT,
        check=False,
    )
    if res.returncode != 0 and args.allow_declared_breaking:
        if has_declared_breaking_change(baseline, root=ROOT):
            print(
                f"WARN: breaking API changes detected against {baseline}, "
                "allowed because commits declare a breaking change."
            )
            return 0
    return res.returncode


if __name__ == "__main__":
    raise SystemExit(main())
