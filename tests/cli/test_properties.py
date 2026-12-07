"""Property-based tests for CLI renderers and formatting helpers (ADR 0021).

Exercises ``cli/output.py``, ``cli/renderers.py``, and ``cli/format.py`` across
arbitrary ``Project`` lists containing Unicode, pipes, quotes, commas, newlines,
Rich-markup brackets, and ANSI escape sequences.
"""

import io
import json
import re
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from rich.console import Console

from py_launch_blueprint.cli.exit_codes import ExitCode
from py_launch_blueprint.cli.format import relative_time, rich_link
from py_launch_blueprint.cli.output import OutputMode, Renderer
from py_launch_blueprint.cli.renderers import to_table_view
from py_launch_blueprint.core import ConfigPath, Project, ProjectList

# Printable Unicode biased toward delimiters, quotes, markup brackets, and
# Unicode so shrinking hits rendering corner cases quickly.
_special_chars = st.sampled_from(
    [*list("|\"',\\[]/\t"), "[/]", "[bold]", "[/bold]", "\x1b[31m", "\x1b[0m"]
)

_printable_no_newline = st.text(
    st.characters(exclude_categories=("Cs", "Cc")),
    max_size=32,
)

# Project IDs: single-line printable strings with delimiters & markup tokens.
_project_id = st.one_of(
    _printable_no_newline.filter(bool),
    st.lists(
        st.one_of(
            st.text(
                st.characters(exclude_categories=("Cs", "Cc")),
                min_size=1,
                max_size=8,
            ),
            st.sampled_from(["|", '"', "'", ",", "\\", "[/]", "[red]"]),
        ),
        min_size=1,
        max_size=4,
    ).map("".join),
)

# Names/workspaces may also include line breaks (newlines / CRLF).
_cell_text = st.one_of(
    _printable_no_newline,
    st.lists(
        st.one_of(
            _printable_no_newline,
            st.sampled_from(["|", '"', "'", ",", "\\", "\n", "\r\n", "[/]", "[bold]x"]),
        ),
        min_size=1,
        max_size=5,
    ).map("".join),
)

# Adversarial text for JSON mode also injects raw ANSI escape sequences.
_ansi_text = st.lists(
    st.one_of(_cell_text, _special_chars),
    min_size=0,
    max_size=4,
).map("".join)

_project = st.builds(
    Project,
    id=_project_id,
    name=_cell_text,
    workspace=st.none() | _cell_text,
)

_ansi_project = st.builds(
    Project,
    id=_ansi_text,
    name=_ansi_text,
    workspace=st.none() | _ansi_text,
)

_color_mode = st.sampled_from(["auto", "always", "never"])


# -- JSON mode invariants ----------------------------------------------------


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    projects=st.lists(_ansi_project, max_size=10),
    color=_color_mode,
)
def test_json_mode_parses_cleanly_without_ansi_escapes(
    capsys,
    tmp_path: Path,
    projects: list[Project],
    color: str,
):
    """JSON output is always valid JSON, lossless, and free of raw ANSI escapes."""
    payload_model = ProjectList(projects=projects)

    Renderer(OutputMode.JSON, color=color).render(payload_model)
    out = capsys.readouterr().out
    assert "\x1b" not in out
    parsed = json.loads(out)
    assert isinstance(parsed, dict)
    assert ProjectList.model_validate_json(out) == payload_model

    # --output-file produces the exact same parseable JSON payload.
    target = tmp_path / "projects.json"
    Renderer(OutputMode.JSON, color=color, output_file=str(target)).render(
        payload_model
    )
    assert capsys.readouterr().out == ""
    file_out = target.read_text(encoding="utf-8")
    assert "\x1b" not in file_out
    assert ProjectList.model_validate_json(file_out) == payload_model


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    message=_ansi_text,
    code=st.sampled_from(list(ExitCode)),
    error_code=st.none() | _ansi_text,
    hint=st.none() | _ansi_text,
)
def test_json_error_always_emits_valid_stderr_json_without_ansi(
    capsys,
    message: str,
    code: ExitCode,
    error_code: str | None,
    hint: str | None,
):
    """JSON errors stay structured on stderr with empty stdout and zero raw ESC."""
    Renderer(OutputMode.JSON, color="always").error(
        message, code, error_code=error_code, hint=hint
    )
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "\x1b" not in captured.err
    body = json.loads(captured.err)["error"]
    assert body["code"] == int(code)
    assert body["name"] == code.name
    assert body["message"] == message
    if error_code:
        assert body["error_code"] == error_code
    else:
        assert "error_code" not in body
    if hint:
        assert body["hint"] == hint
    else:
        assert "hint" not in body


# -- Markdown mode invariants ------------------------------------------------


_UNESCAPED_PIPE = re.compile(r"(?<!\\)\|")


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    projects=st.lists(_project, max_size=10),
    color=_color_mode,
)
def test_markdown_mode_preserves_row_counts_escaped_pipes_and_ids(
    capsys,
    projects: list[Project],
    color: str,
):
    """Markdown tables keep exact row counts, escaped pipes, exact IDs, and no ANSI."""
    model = ProjectList(projects=projects)
    Renderer(OutputMode.MARKDOWN, color=color).render(model)
    out = capsys.readouterr().out
    assert "\x1b" not in out

    if not projects:
        assert out.strip() == "No projects found."
        return

    lines = out.rstrip("\n").split("\n")
    assert lines[0] == f"## Projects ({len(projects)})"
    assert lines[1] == ""
    assert lines[2] == "| Name | Workspace | ID |"
    assert lines[3] == "| --- | --- | --- |"

    data_rows = lines[4:]
    assert len(data_rows) == len(projects)

    for project, row in zip(projects, data_rows, strict=True):
        assert row.startswith("| ")
        assert row.endswith(" |")
        # Splitting on unescaped pipes must yield: "", name, workspace, id, "".
        parts = _UNESCAPED_PIPE.split(row)
        assert len(parts) == 5, f"unescaped pipe broke row structure: {row!r}"
        # Strip the single framing space on each side of column 3 (ID).
        raw_id_cell = parts[3][1:-1]
        assert raw_id_cell.replace("\\|", "|") == project.id


# -- Text mode & TableView invariants ----------------------------------------


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(projects=st.lists(_project, max_size=8))
def test_text_mode_plain_preserves_ids_and_emits_no_ansi(
    tmp_path: Path,
    projects: list[Project],
):
    """Plain TEXT rendering never crashes on Rich brackets and emits zero ANSI."""
    model = ProjectList(projects=projects)
    renderer = Renderer(OutputMode.TEXT, color="never")

    buf = io.StringIO()
    # Wide console prevents column wrapping from splitting project IDs across lines.
    console = Console(file=buf, highlight=False, no_color=True, width=1000)
    renderer._render_text(model, console)
    rendered = buf.getvalue()

    assert "\x1b" not in rendered
    if not projects:
        assert "No projects found." in rendered
    else:
        assert f"Projects ({len(projects)})" in rendered
        for project in projects:
            assert project.id in rendered

    # File destination (default color="auto") also suppresses ANSI escapes.
    target = tmp_path / "projects.txt"
    Renderer(OutputMode.TEXT, output_file=str(target)).render(model)
    file_body = target.read_text(encoding="utf-8")
    assert "\x1b" not in file_body


@given(projects=st.lists(_project, max_size=12))
def test_project_list_table_view_invariants(projects: list[Project]):
    """to_table_view preserves exact cardinality, column arity, and empty notes."""
    view = to_table_view(ProjectList(projects=projects))
    assert view.title == f"Projects ({len(projects)})"
    assert view.columns == ["Name", "Workspace", "ID"]
    assert len(view.rows) == len(projects)
    assert view.rich_rows is None
    assert view.human_note == ("No projects found." if not projects else None)
    for project, row in zip(projects, view.rows, strict=True):
        assert row == [project.name, project.workspace or "-", project.id]


# -- cli/format.py & ConfigPath rendering invariants -------------------------


@given(
    path_str=st.one_of(
        _project_id,
        _project_id.map(lambda s: f"{Path.cwd().anchor}cfg/{s}"),
    ),
    exists=st.booleans(),
)
def test_config_path_view_is_plain_safe_and_markup_safe(path_str: str, exists: bool):
    """ConfigPath plain rows carry no markup; TEXT mode never crashes on brackets."""
    cp = ConfigPath(path=path_str, exists=exists)
    view = to_table_view(cp)
    assert view.rows == [[path_str, "yes" if exists else "no"]]
    assert "[link=" not in view.rows[0][0] or "[link=" in path_str

    buf = io.StringIO()
    console = Console(file=buf, highlight=False, no_color=True, width=1000)
    Renderer(OutputMode.TEXT, color="never")._render_text(cp, console)
    rendered = buf.getvalue()
    assert "\x1b" not in rendered
    if not path_str.endswith("\\\\"):
        assert path_str in rendered


@given(text=_printable_no_newline)
def test_rich_link_escapes_arbitrary_text_in_plain_console(text: str):
    """rich_link always parses cleanly in Rich and emits no ANSI in no-color mode."""
    markup = rich_link(text, "https://example.com/path")
    buf = io.StringIO()
    console = Console(file=buf, highlight=False, no_color=True, width=1000)
    console.print(markup, end="")
    rendered = buf.getvalue()
    assert "\x1b" not in rendered
    # Upstream rich.markup.escape does not double an already-even trailing
    # backslash run before `[/link]`; for all other text, output is verbatim.
    if not text.endswith("\\\\"):
        assert rendered == text


_REL_TIME_PATTERN = re.compile(
    r"^(?:just now|(?:in )?([1-9]\d*) (minute|hour|day|month|year)(s)?(?: ago)?)$"
)


@given(
    base_seconds=st.integers(min_value=1_000_000_000, max_value=2_000_000_000),
    delta_seconds=st.integers(min_value=0, max_value=10 * 365 * 86400),
    offset_hours=st.integers(min_value=-12, max_value=12),
)
def test_relative_time_symmetry_pluralization_and_timezone_invariance(
    base_seconds: int,
    delta_seconds: int,
    offset_hours: int,
):
    """relative_time is symmetric across past/future, properly pluralized, and TZ-safe."""
    now = datetime.fromtimestamp(base_seconds, tz=UTC)
    past = now - timedelta(seconds=delta_seconds)
    future = now + timedelta(seconds=delta_seconds)

    past_str = relative_time(past, now=now)
    future_str = relative_time(future, now=now)

    if delta_seconds < 60:
        assert past_str == "just now"
        assert future_str == "just now"
    else:
        assert past_str.endswith(" ago")
        assert future_str.startswith("in ")
        assert past_str.removesuffix(" ago") == future_str.removeprefix("in ")

        match = _REL_TIME_PATTERN.match(past_str)
        assert match is not None, f"unexpected phrase: {past_str!r}"
        count = int(match.group(1))
        plural_s = match.group(3)
        assert (plural_s == "s") == (count != 1)

    # Naive datetimes are treated as UTC; fixed offsets produce identical output.
    assert relative_time(past.replace(tzinfo=None), now=now) == past_str
    assert relative_time(past, now=now.replace(tzinfo=None)) == past_str
    tz = timezone(timedelta(hours=offset_hours))
    assert relative_time(past.astimezone(tz), now=now.astimezone(tz)) == past_str
