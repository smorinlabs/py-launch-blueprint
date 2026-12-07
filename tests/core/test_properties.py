"""Property-based tests for pure core invariants (WL-013, ADR 0021).

Example-based tests check the cases we thought of; these check a *property* of
every input Hypothesis can generate at high-ROI pure seams:

* Domain model JSON wire round-trip (``Project``).
* Config file atomic TOML write→read round-trip (``write_config_data``).
* XDG and Windows-native path resolution (``core/paths.py``, ADR 0011).
* Config secret rejection, schema validation, and layered degradation
  (``core/config.py``, ``core/settings.py``, ADR 0002, ADR 0004).

Reaching into private helpers (``_read_toml``, ``_WINDOWS``) is the documented
test exemption (HEX-35). Zero CLI or web imports so ``just test-core`` stays
isolated.
"""

import os
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from py_launch_blueprint.core import (
    TOKEN_ENV_VAR,
    ConfigError,
    Project,
    Settings,
    allowed_values,
    coerce_value,
    get_file_value,
    load_config,
    parse_key,
    paths,
    set_config_value,
    writable_keys,
    write_config_data,
)
from py_launch_blueprint.core.config import _read_toml
from py_launch_blueprint.core.settings import settings_from_layers

# Real-world-ish text: any unicode except surrogates (not valid UTF-8) and
# control chars — so the property is about *our* round-trip, not the encoder's
# escaping minutiae. Identifiers/names/config values don't carry control chars.
_text = st.text(st.characters(exclude_categories=("Cs", "Cc")), max_size=60)


@given(pid=_text, name=_text, workspace=st.none() | _text)
def test_project_survives_json_round_trip(pid: str, name: str, workspace: str | None):
    """Every Project re-parses from its own JSON unchanged (the wire contract)."""
    project = Project(id=pid, name=name, workspace=workspace)
    assert Project.model_validate_json(project.model_dump_json()) == project


# Config is section-tables of scalars. int bounded to TOML's 64-bit range;
# keys are identifier-shaped, as the real schema's keys are.
_key = st.text(
    alphabet="abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_",
    min_size=1,
    max_size=24,
)
_scalar = st.booleans() | st.integers(-(2**63), 2**63 - 1) | _text
_config_data = st.dictionaries(
    keys=_key,
    values=st.dictionaries(keys=_key, values=_scalar, max_size=6),
    max_size=6,
)


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(data=_config_data)
def test_config_write_read_round_trips(tmp_path: Path, data: dict[str, Any]):
    """write_config_data always emits TOML that _read_toml reads back identically.

    `tmp_path` is reused across examples, but each example fully overwrites the
    file atomically and reads its own data back — no cross-example leakage —
    hence the function-scoped-fixture health check is suppressed deliberately.
    """
    target = tmp_path / "plbp_config.toml"
    write_config_data(target, data)
    assert _read_toml(target) == data


# -- XDG & Windows path resolution invariants (ADR 0011) ---------------------

_XDG_ENV_VARS = (
    "XDG_CONFIG_HOME",
    "XDG_DATA_HOME",
    "XDG_STATE_HOME",
    "XDG_CACHE_HOME",
    "XDG_CONFIG_DIRS",
)

_DIR_KINDS: tuple[tuple[str, Callable[[], Path], Callable[[], Path]], ...] = (
    ("XDG_CONFIG_HOME", paths.config_home, paths.config_dir),
    ("XDG_DATA_HOME", paths.data_home, paths.data_dir),
    ("XDG_STATE_HOME", paths.state_home, paths.state_dir),
    ("XDG_CACHE_HOME", paths.cache_home, paths.cache_dir),
)

# Path segments safe across POSIX and Windows: no path separators, drive/list
# separators (:/;), surrogates, control chars, or dot-navigation segments.
_path_segment = st.text(
    st.characters(
        exclude_categories=("Cs", "Cc"),
        exclude_characters="/\\:;",
    ),
    min_size=1,
    max_size=20,
).filter(lambda s: s not in {".", ".."} and bool(s.strip()))

_abs_segments = st.lists(_path_segment, min_size=1, max_size=4)

# Values that are empty or relative on every platform (never absolute).
_relative_or_empty = st.one_of(
    st.just(""),
    st.just("."),
    st.just(".."),
    st.just("   "),
    st.lists(_path_segment, min_size=1, max_size=3).map("/".join),
    _path_segment.map(lambda s: f"./{s}"),
    _path_segment.map(lambda s: f"../{s}"),
)


def _anchor_path(*segments: str) -> Path:
    """Build a host-native absolute Path (works identically on POSIX & Windows)."""
    return Path(Path.cwd().anchor, *segments)


@given(
    is_windows=st.booleans(),
    kind=st.sampled_from(_DIR_KINDS),
    segments=_abs_segments,
)
def test_xdg_absolute_override_resolves_under_app_on_both_platforms(
    is_windows: bool,
    kind: tuple[str, Callable[[], Path], Callable[[], Path]],
    segments: list[str],
):
    """Any absolute XDG_*_HOME override wins and resolves to <override>/<app>."""
    env_var, home_fn, dir_fn = kind
    override = _anchor_path(*segments)
    assert override.is_absolute()

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(paths, "_WINDOWS", is_windows)
        for var in (*_XDG_ENV_VARS, "APPDATA", "LOCALAPPDATA", "PROGRAMDATA"):
            mp.delenv(var, raising=False)
        mp.setenv(env_var, str(override))

        assert home_fn() == override
        # Even for cache on Windows, an explicit XDG override keeps <base>/<app>.
        assert dir_fn() == override / paths.APP_NAME


@given(
    is_windows=st.booleans(),
    kind=st.sampled_from(_DIR_KINDS),
    bad_value=_relative_or_empty,
    use_win_env=st.booleans(),
)
def test_xdg_relative_or_empty_never_overrides_defaults(
    is_windows: bool,
    kind: tuple[str, Callable[[], Path], Callable[[], Path]],
    bad_value: str,
    use_win_env: bool,
):
    """Relative or empty XDG_*_HOME values are always ignored in favor of defaults."""
    assert not bad_value or not Path(bad_value).is_absolute()
    env_var, home_fn, dir_fn = kind

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(paths, "_WINDOWS", is_windows)
        for var in (*_XDG_ENV_VARS, "APPDATA", "LOCALAPPDATA", "PROGRAMDATA"):
            mp.delenv(var, raising=False)
        if use_win_env:
            mp.setenv("APPDATA", str(_anchor_path("win-roaming")))
            mp.setenv("LOCALAPPDATA", str(_anchor_path("win-local")))

        expected_home = home_fn()
        expected_dir = dir_fn()

        mp.setenv(env_var, bad_value)
        assert home_fn() == expected_home
        assert dir_fn() == expected_dir


_config_dir_entry = st.one_of(
    st.tuples(st.just(True), _abs_segments),
    st.tuples(st.just(False), _relative_or_empty),
)


@given(
    is_windows=st.booleans(),
    entries=st.lists(_config_dir_entry, max_size=6),
)
def test_xdg_config_dirs_filters_non_absolute_and_preserves_order(
    is_windows: bool,
    entries: list[tuple[bool, Any]],
):
    """XDG_CONFIG_DIRS drops empty/relative items, keeps precedence, and falls back."""
    sep = ";" if is_windows else os.pathsep
    raw_parts: list[str] = []
    expected_abs: list[Path] = []
    for is_abs, payload in entries:
        if is_abs:
            p = _anchor_path(*payload)
            raw_parts.append(str(p))
            expected_abs.append(p)
        else:
            raw_parts.append(payload)

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(paths, "_WINDOWS", is_windows)
        mp.delenv("PROGRAMDATA", raising=False)
        mp.setenv("XDG_CONFIG_DIRS", sep.join(raw_parts))

        expected = (
            expected_abs
            if expected_abs
            else ([Path("C:/ProgramData")] if is_windows else [Path("/etc/xdg")])
        )
        assert paths.config_dirs() == expected
        assert paths.system_config_files() == [
            d / paths.APP_NAME / paths.CONFIG_FILENAME for d in expected
        ]


# -- Config secret rejection & schema/layer invariants (ADR 0002, ADR 0004) --

_WRITABLE_KEYS = tuple(writable_keys())
_WRITABLE_KEY_SET = frozenset(_WRITABLE_KEYS)

_secret_like_keys = st.sampled_from(
    [
        "token",
        "api_key",
        "secret",
        "password",
        "auth.token",
        "output.token",
        "logging.token",
        "secrets.token",
        "output.secret",
        "logging.api_key",
    ]
)
_unknown_dotted_key = st.one_of(
    _secret_like_keys,
    _text.filter(lambda s: s not in _WRITABLE_KEY_SET),
    st.tuples(_key, _key)
    .map(lambda pair: f"{pair[0]}.{pair[1]}")
    .filter(lambda s: s not in _WRITABLE_KEY_SET),
)


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    file_token=_text.filter(bool),
    token_override=st.none() | _text,
    env_token=st.none() | _text,
)
def test_load_config_never_reads_token_from_file(
    tmp_path: Path,
    file_token: str,
    token_override: str | None,
    env_token: str | None,
):
    """ADR 0002: tokens placed anywhere in TOML config are always ignored."""
    cfg_file = tmp_path / "secret_probe.toml"
    write_config_data(
        cfg_file,
        {
            "token": file_token,
            "auth": {"token": file_token},
            "output": {"token": file_token, "format": "json"},
            "logging": {"token": file_token, "level": "info"},
        },
    )

    with pytest.MonkeyPatch.context() as mp:
        if env_token is None:
            mp.delenv(TOKEN_ENV_VAR, raising=False)
        else:
            mp.setenv(TOKEN_ENV_VAR, env_token)

        cfg = load_config(config_file=str(cfg_file), token_override=token_override)

    if token_override:
        assert cfg.token == token_override
        assert cfg.source == "flag"
    elif env_token:
        assert cfg.token == env_token
        assert cfg.source == "env"
    else:
        assert cfg.token is None
        assert cfg.source is None
    # Valid sibling settings still load cleanly alongside ignored secret keys.
    assert cfg.settings.output.format == "json"
    assert cfg.settings.logging.level == "info"
    assert cfg.warnings == []


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(bad_key=_unknown_dotted_key, raw_value=_text)
def test_config_rejects_unknown_and_secret_keys(
    tmp_path: Path,
    bad_key: str,
    raw_value: str,
):
    """Unknown and secret-shaped keys always fail parse_key and never write files."""
    with pytest.raises(ConfigError):
        parse_key(bad_key)

    target = tmp_path / "never_created.toml"
    if target.exists():
        target.unlink()
    with pytest.raises(ConfigError):
        set_config_value(target, bad_key, raw_value)
    assert not target.exists()


def _valid_pair_strategy() -> st.SearchStrategy[tuple[str, str]]:
    branches: list[st.SearchStrategy[tuple[str, str]]] = []
    for dotted in _WRITABLE_KEYS:
        section, field = parse_key(dotted)
        choices = allowed_values(section, field)
        if choices is not None:
            branches.append(st.tuples(st.just(dotted), st.sampled_from(choices)))
        else:
            branches.append(st.tuples(st.just(dotted), _text))
    return st.one_of(*branches)


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(pair=_valid_pair_strategy())
def test_writable_key_set_get_and_load_round_trip(
    tmp_path: Path,
    pair: tuple[str, str],
):
    """Every valid (writable_key, value) persists, reads back, and loads cleanly."""
    dotted, value = pair
    section, field = parse_key(dotted)
    target = tmp_path / "roundtrip.toml"
    if target.exists():
        target.unlink()

    coerced = set_config_value(target, dotted, value)
    assert coerced == value
    assert get_file_value(target, dotted) == value

    with pytest.MonkeyPatch.context() as mp:
        mp.delenv(TOKEN_ENV_VAR, raising=False)
        cfg = load_config(config_file=str(target))
    assert getattr(getattr(cfg.settings, section), field) == value
    assert cfg.warnings == []


_CONSTRAINED_KEYS = tuple(
    (section, field, choices)
    for dotted in _WRITABLE_KEYS
    for section, field in [parse_key(dotted)]
    if (choices := allowed_values(section, field)) is not None
)


@given(
    spec=st.sampled_from(_CONSTRAINED_KEYS),
    raw=_text,
)
def test_coerce_value_rejects_disallowed_literals(
    spec: tuple[str, str, tuple[str, ...]],
    raw: str,
):
    """Constrained Literal keys accept only their declared values and reject all else."""
    section, field, choices = spec
    if raw in choices:
        assert coerce_value(section, field, raw) == raw
    else:
        with pytest.raises(ConfigError):
            coerce_value(section, field, raw)


_arbitrary_layer_value = st.one_of(
    st.none(),
    st.booleans(),
    st.integers(-1000, 1000),
    _text,
    st.lists(st.integers(0, 10), max_size=3),
    st.dictionaries(_key, _text, max_size=3),
)
_section_names = st.sampled_from(["output", "logging", "auth", "unknown"])
_field_names = st.sampled_from(
    ["format", "color", "level", "file", "file_level", "token", "extra"]
)
_arbitrary_layer = st.dictionaries(
    keys=_section_names,
    values=st.one_of(
        _arbitrary_layer_value,
        st.dictionaries(keys=_field_names, values=_arbitrary_layer_value, max_size=5),
    ),
    max_size=4,
)


@given(layers=st.lists(_arbitrary_layer, max_size=4))
def test_settings_from_layers_never_crashes_on_arbitrary_layers(
    layers: list[dict[str, Any]],
):
    """ADR 0004: invalid config values degrade to warnings and valid Settings."""
    resolved, warnings = settings_from_layers(layers)
    assert isinstance(resolved, Settings)
    assert all(isinstance(w, str) and w for w in warnings)


def _sparse_valid_layer() -> st.SearchStrategy[dict[str, dict[str, str]]]:
    output_layer = st.fixed_dictionaries(
        {},
        optional={
            "format": st.sampled_from(["text", "json", "markdown"]),
            "color": st.sampled_from(["auto", "always", "never"]),
        },
    )
    logging_layer = st.fixed_dictionaries(
        {},
        optional={
            "level": st.sampled_from(["debug", "info", "warning", "error", "critical"]),
            "file": _text,
            "file_level": st.sampled_from(
                ["debug", "info", "warning", "error", "critical"]
            ),
            "format": st.sampled_from(["text", "json"]),
        },
    )
    return st.fixed_dictionaries(
        {},
        optional={"output": output_layer, "logging": logging_layer},
    )


@given(low=_sparse_valid_layer(), high=_sparse_valid_layer())
def test_settings_from_layers_precedence(
    low: dict[str, dict[str, str]],
    high: dict[str, dict[str, str]],
):
    """Higher-precedence layers override lower layers; unset keys keep defaults."""
    resolved, warnings = settings_from_layers([low, high])
    assert warnings == []
    defaults = Settings()
    for dotted in _WRITABLE_KEYS:
        section, field = parse_key(dotted)
        expected = high.get(section, {}).get(
            field,
            low.get(section, {}).get(field, getattr(getattr(defaults, section), field)),
        )
        assert getattr(getattr(resolved, section), field) == expected
