from asyncio import to_thread
from time import thread_time
from typing import Any, Callable, Final, NamedTuple, cast

from lupa.lua54 import LuaError, LuaRuntime

from src.domain.exceptions.invalid_pattern import InvalidPatternError
from src.domain.validators.pattern.abstract import AbstractPatternValidator, PATTERN_MAX_SIZE

class FrameTime(NamedTuple):
    """
    Moment of time to check a pattern at.
    """

    elapsed_millis: int
    """
    Milliseconds since the pattern started.
    """

    unix_millis: int
    """
    Unix time in milliseconds, 0 if the board does not know it yet.
    """


_FRAME_TIMES: Final[tuple[FrameTime, ...]] = (
    FrameTime(elapsed_millis=0, unix_millis=0),
    FrameTime(elapsed_millis=250, unix_millis=1_767_225_600_250),
    FrameTime(elapsed_millis=1_000, unix_millis=1_767_225_601_000),
    FrameTime(elapsed_millis=60_000, unix_millis=1_767_225_660_000),
    FrameTime(elapsed_millis=3_600_000, unix_millis=1_767_229_200_000),
)

_SANDBOX: Final[str] = r"""
local SAFE_GLOBALS = {
    "assert", "error", "ipairs", "next", "pairs", "select", "tonumber", "tostring", "type",
}

local SAFE_LIBRARIES = {
    math = {
        "abs", "acos", "asin", "atan", "ceil", "cos", "deg", "exp", "floor", "fmod", "huge", "log",
        "max", "maxinteger", "min", "mininteger", "modf", "pi", "rad", "random", "sin", "sqrt",
        "tan", "tointeger", "type", "ult",
    },
    string = {
        "byte", "char", "format", "len", "lower", "rep", "reverse", "sub", "upper",
    },
    table = {
        "concat", "insert", "pack", "remove", "sort", "unpack",
    },
}

local HOOK_STEP = 1000

local sethook = debug.sethook

local function safe_rep(s, n, separator)
    if s == "" and (separator == nil or separator == "") and (math.tointeger(tonumber(n)) or 0) > 1 then
        n = 1
    end

    local ok, result = pcall(string.rep, s, n, separator)

    if not ok then
        error(result, 2)
    end

    return result
end

local env = {}

for _, name in ipairs(SAFE_GLOBALS) do
    env[name] = _G[name]
end

for library, names in pairs(SAFE_LIBRARIES) do
    local copy = {}

    for _, name in ipairs(names) do
        copy[name] = _G[library][name]
    end

    env[library] = copy
end

env.string.rep = safe_rep
getmetatable("").__index = env.string

collectgarbage()

return function(code, instruction_limit)
    local function guarded(fn, ...)
        local steps = 0

        sethook(function()
            steps = steps + 1

            if steps * HOOK_STEP > instruction_limit then
                error("instruction limit exceeded", 0)
            end
        end, "", HOOK_STEP)

        local ok, result = pcall(fn, ...)
        sethook()

        return ok, result
    end

    local chunk, syntax_error = load(code, "=pattern", "t", env)

    if chunk == nil then
        return nil, syntax_error
    end

    local ok, chunk_error = guarded(chunk)

    if not ok then
        return nil, tostring(chunk_error)
    end

    if type(env.f) ~= "function" then
        return nil, "pattern must define function f(x, y, context)"
    end

    local context

    local set_context = function(elapsed_millis, unix_millis, display_width, display_height)
        context = {
            elapsed_millis = elapsed_millis,
            unix_millis = unix_millis,
            display_width = display_width,
            display_height = display_height,
        }
    end

    local f = function(x, y)
        return guarded(env.f, x, y, context)
    end

    return f, nil, set_context
end
"""


class DefaultPatternValidator(AbstractPatternValidator):
    """
    Pattern validator which runs a pattern in a Lua sandbox.

    The sandbox only exposes pure functions: no I/O, no load or require, no debug, no metatables and no pcall,
    which could swallow the instruction limit error. Every call is aborted after the instruction limit.
    The total time is limited as well: library functions may work for long within a single instruction.
    String methods are replaced as well, so ("x"):find(...) cannot reach the full string library.
    """

    def __init__(
            self,
            *,
            max_size: int | None = None,
            max_memory: int | None = None,
            instruction_limit: int | None = None,
            max_time: float | None = None,
            width: int | None = None,
            height: int | None = None,
            times: tuple[FrameTime, ...] | None = None,
    ) -> None:
        """
        Initialize the validator.

        :param max_size: Maximum size of source code in bytes, defaults to 4096.
        :param max_memory: Maximum memory of the pattern in bytes, without the sandbox itself. Defaults to 48 KB,
            the same as on boards.
        :param instruction_limit: Maximum number of Lua instructions per call, defaults to 10000.
        :param max_time: Maximum CPU time of the whole validation in seconds, defaults to 5.
        :param width: Width of the checked display, defaults to 32.
        :param height: Height of the checked display, defaults to 16.
        :param times: Moments of time to check each pixel at.
        """

        self._max_size: int = max_size if max_size is not None else PATTERN_MAX_SIZE
        self._max_memory: int = max_memory if max_memory is not None else 48 * 1024
        self._instruction_limit: int = instruction_limit if instruction_limit is not None else 10_000
        self._max_time: float = max_time if max_time is not None else 5
        self._width: int = width if width is not None else 32
        self._height: int = height if height is not None else 16
        self._times: tuple[FrameTime, ...] = times if times is not None else _FRAME_TIMES

    async def validate(
            self,
            code: str,
    ) -> None:
        await to_thread(self._validate, code)

    def _validate(
            self,
            code: str,
    ) -> None:
        """
        Validate a pattern synchronously. Runs in a separate thread, as it may take a while.

        :param code: Lua source code of the pattern.
        :raises InvalidPatternError: If the pattern is invalid.
        """

        if not code.strip():
            raise InvalidPatternError("Pattern is empty")

        if len(code.encode()) > self._max_size:
            raise InvalidPatternError(f"Pattern is larger than {self._max_size} bytes")

        try:
            self._run(code)
        except LuaError as exception:
            raise InvalidPatternError(f"Pattern failed: {exception}") from None

    def _run(
            self,
            code: str,
    ) -> None:
        """
        Run a pattern for every pixel of the display at every moment of time.

        :param code: Lua source code of the pattern.
        :raises InvalidPatternError: If the pattern fails or does not return a boolean.
        :raises LuaError: If the Lua runtime itself fails, for example when it runs out of memory.
        """

        runtime: Any = cast(Callable[..., Any], LuaRuntime)(
            register_eval=False,
            register_builtins=False,
            max_memory=0,
        )

        deadline: float = thread_time() + self._max_time

        sandbox: Callable[..., Any] = runtime.execute(_SANDBOX)
        runtime.set_max_memory(runtime.get_memory_used() + self._max_memory)

        f, error, *rest = sandbox(code, self._instruction_limit)

        if f is None:
            raise InvalidPatternError(f"Pattern failed: {error}")

        set_context: Callable[..., None] = rest[0]

        for time in self._times:
            set_context(time.elapsed_millis, time.unix_millis, self._width, self._height)

            for y in range(self._height):
                for x in range(self._width):
                    ok, result = f(x, y)

                    if not ok:
                        raise InvalidPatternError(f"f({x}, {y}) at {time.elapsed_millis} ms failed: {result}")

                    if not isinstance(result, bool):
                        raise InvalidPatternError(f"f({x}, {y}) at {time.elapsed_millis} ms must return a boolean")

                    if thread_time() > deadline:
                        raise InvalidPatternError("Pattern is too slow")
