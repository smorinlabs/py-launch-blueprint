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

"""HTTP client library example — requires the ``http`` extra.

Install and run::

    pip install 'py-launch-blueprint[http]'
    PLBP_TOKEN=your-token python examples/http_client.py
"""

import os
import sys

from py_launch_blueprint import TOKEN_ENV_VAR, create_core


def main() -> None:
    """Query projects via the live HTTP adapter."""
    token = os.environ.get(TOKEN_ENV_VAR)
    if not token:
        print(f"Set {TOKEN_ENV_VAR} before running this example.", file=sys.stderr)
        raise SystemExit(1)

    core = create_core(source="api", token=token)
    for project in core.projects.list_projects(limit=10):
        print(f"{project.id}: {project.name} ({project.workspace or '-'})")


if __name__ == "__main__":
    main()
