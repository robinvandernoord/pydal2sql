"""
Cli-specific support.
"""

import contextlib
import functools
import os
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any, Never, TypeAlias

import dotenv
import rich
import typer
from pydal2sql_core.state import (
    DEFAULT_VERBOSITY,
    AbstractConfig,
    ApplicationState,
    Config,
    DB_Types,
    DynamicEnum,
    MaybeConfig,
    ReprEnumMeta,
    Verbosity,
    Verbosity_Comparable,
    create_enum_from_literal,
    get_pydal2sql_config,
    state,
)

__all__ = [
    "DEFAULT_VERBOSITY",
    "IS_DEBUG",
    "AbstractConfig",
    "ApplicationState",
    "Config",
    "DB_Types",
    "DynamicEnum",
    "MaybeConfig",
    "ReprEnumMeta",
    "Verbosity",
    "Verbosity_Comparable",
    "create_enum_from_literal",
    "get_pydal2sql_config",
    "is_debug",
    "state",
    "with_exit_code",
]

EXIT_CODE_SUCCESS = 0
EXIT_CODE_ERROR = 1

T_Command_Return = bool | int | None
# any @app.command() method: anything as input, bool or int as output
T_Command: TypeAlias = Callable[..., T_Command_Return]
# calls a T_Command with the same (kw)args and handles its output
T_Inner_Wrapper: TypeAlias = Callable[..., int | None]
# takes the T_Command and returns the inner wrapper
T_Outer_Wrapper: TypeAlias = Callable[[T_Command], T_Inner_Wrapper]

PROJECT_ROOT_MARKERS = (".git", ".hg", "pyproject.toml")


def find_project_root(start: Path | None = None) -> Path:
    """
    Return the closest parent directory (including `start` itself) that contains .git, .hg or pyproject.toml.

    Falls back to `start` (default: the current working directory) when no marker is found.
    """
    start = (start or Path.cwd()).resolve()
    for directory in (start, *start.parents):
        if any((directory / marker).exists() for marker in PROJECT_ROOT_MARKERS):
            return directory
    return start


def with_exit_code(hide_tb: bool = True) -> T_Outer_Wrapper:
    """
    Convert the return value of an app.command (bool or int) to an typer Exit with return code, \
    Unless the return value is Falsey, in which case the default exit happens (with exit code 0 indicating success).

    Usage:
    > @app.command()
    > @with_exit_code()
    def some_command(): ...

    When calling a command from a different command, _suppress=True can be added to not raise an Exit exception.

    """

    def outer_wrapper(func: T_Command) -> T_Inner_Wrapper:
        @functools.wraps(func)
        def inner_wrapper(*args: Any, **kwargs: Any) -> Never:
            try:
                result = func(*args, **kwargs)
            except Exception as e:
                result = EXIT_CODE_ERROR
                if hide_tb:
                    rich.print(f"[red]{e}[/red]", file=sys.stderr)
                else:  # pragma: no cover
                    raise e
            finally:
                sys.stdout.flush()
                sys.stderr.flush()

            if result is True:
                # assume no issue then
                result = EXIT_CODE_SUCCESS
            elif result is False:
                result = EXIT_CODE_ERROR

            raise typer.Exit(code=int(result or 0))

        return inner_wrapper

    return outer_wrapper


def _is_debug() -> bool:  # pragma: no cover
    dotenv.load_dotenv(find_project_root() / ".env")

    return os.getenv("IS_DEBUG") == "1"


def is_debug() -> bool:  # pragma: no cover
    """
    Returns whether IS_DEBUG = 1 in the .env.
    """
    with contextlib.suppress(Exception):
        return _is_debug()
    return False


IS_DEBUG = is_debug()
