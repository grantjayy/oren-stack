"""Shorten the output of direct terminal calls with RTK, and leave a script's commands alone.

RTK saves tokens on output that the model reads. A script (execute_code) works on the output instead,
so shortened output is wrong data there. RTK owns and rewrites the folder `rtk-rewrite`, so this plugin
loads that code as it is and only decides when its hook runs. `rtk-rewrite` itself stays in
`plugins.disabled`: loaded on its own it would shorten script output again.
"""

import functools
import importlib.util
from collections.abc import Callable
from pathlib import Path
from typing import Any

from tools.builtin.files.tracking import is_programmatic_read

RTK_PLUGIN = Path(__file__).parent.parent / "rtk-rewrite" / "__init__.py"


def _from_script(tool_call_id: str) -> bool:
    """True for a call that a script makes.

    A subagent that a script starts inherits core's script marker, so the marker alone would also skip the
    subagent's direct calls. Only the model gives a call an id of its own: core runs a script's call with no
    id, or with `<id of the execute_code call>#<number>` when it goes through Tool Search.
    """
    return is_programmatic_read() and (not tool_call_id or "#" in tool_call_id)


class _DirectCallsOnly:
    """The plugin context that RTK registers with. Its hooks skip every call that a script makes."""

    def __init__(self, ctx: Any) -> None:
        self._ctx = ctx

    def __getattr__(self, name: str) -> Any:
        return getattr(self._ctx, name)

    def register_hook(self, name: str, callback: Callable[..., Any], **options: Any) -> Any:
        @functools.wraps(callback)
        def direct_only(*args: Any, **kwargs: Any) -> Any:
            return None if _from_script(kwargs.get("tool_call_id", "")) else callback(*args, **kwargs)

        return self._ctx.register_hook(name, direct_only, **options)


def register(ctx: Any) -> None:
    spec = importlib.util.spec_from_file_location("rtk_rewrite_for_direct_calls", RTK_PLUGIN)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load RTK's Hermes plugin: {RTK_PLUGIN}")
    rtk = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rtk)
    rtk.register(_DirectCallsOnly(ctx))
