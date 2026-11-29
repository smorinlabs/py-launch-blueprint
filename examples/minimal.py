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

"""Minimal library example — requires only the base ``pydantic`` dependency.

Run without any optional extras::

    python examples/minimal.py
"""

from py_launch_blueprint import Project, create_core


def main() -> None:
    """List and fetch projects using the built-in in-memory repository."""
    core = create_core(
        source="memory",
        projects=[
            Project(id="101", name="Launch Core", workspace="Platform"),
            Project(id="102", name="Docs Refresh", workspace="DX"),
        ],
        workspaces={"Platform": "ws-1", "DX": "ws-2"},
    )
    platform_projects = core.projects.list_projects(workspace="Platform")
    for project in platform_projects:
        print(f"{project.id}: {project.name} ({project.workspace})")

    fetched = core.projects.get_project("102")
    print(f"Fetched by ID: {fetched.name}")


if __name__ == "__main__":
    main()
