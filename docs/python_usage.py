"""Example Python ctypes wrapper for the rbx-decompile C-ABI shared library."""

from __future__ import annotations

import ctypes
import platform
import sys
from pathlib import Path

RBX_DECOMPILE_OK = 0
RBX_DECOMPILE_ERR_ARG = 1
RBX_DECOMPILE_ERR_FAILED = 2
RBX_DECOMPILE_ERR_INTERNAL = 3


class RbxDecompileError(RuntimeError):
    """Raised when rbx_decompile_luac returns a non-zero status code."""

    def __init__(self, status: int, message: str) -> None:
        self.status = status
        super().__init__(f"rbx-decompile failed (status {status}): {message}")


def default_library_name() -> str:
    """Return the platform-specific shared library filename."""
    system = platform.system()
    if system == "Windows":
        return "rbx-decompile.dll"
    if system == "Darwin":
        return "librbx-decompile.dylib"
    return "librbx-decompile.so"


class RbxDecompiler:
    """Thin ctypes wrapper around the rbx-decompile C-ABI library."""

    def __init__(self, library_path: str | Path | None = None) -> None:
        if library_path is not None:
            resolved = str(Path(library_path).resolve())
        else:
            local_candidate = Path(default_library_name())
            resolved = str(local_candidate.resolve()) if local_candidate.exists() else default_library_name()
        self._lib = ctypes.CDLL(resolved)
        self._bind_functions()

    def _bind_functions(self) -> None:
        # int rbx_decompile_luac(...)
        self._lib.rbx_decompile_luac.argtypes = [
            ctypes.c_char_p,                    # const uint8_t* data
            ctypes.c_size_t,                    # size_t data_len
            ctypes.c_int,                       # int roblox_opcodes
            ctypes.c_char_p,                    # const char* script_name
            ctypes.c_char_p,                    # const char* smart_types
            ctypes.c_int,                       # int exact_bytecode
            ctypes.POINTER(ctypes.c_void_p),    # char** out_source
            ctypes.POINTER(ctypes.c_size_t),    # size_t* out_source_len
            ctypes.POINTER(ctypes.c_void_p),    # char** out_error
        ]
        self._lib.rbx_decompile_luac.restype = ctypes.c_int

        # int rbx_decompile_is_bytecode(const uint8_t* data, size_t data_len)
        self._lib.rbx_decompile_is_bytecode.argtypes = [
            ctypes.c_char_p,
            ctypes.c_size_t,
        ]
        self._lib.rbx_decompile_is_bytecode.restype = ctypes.c_int

        # void rbx_decompile_free(void* ptr)
        self._lib.rbx_decompile_free.argtypes = [ctypes.c_void_p]
        self._lib.rbx_decompile_free.restype = None

        # void rbx_decompile_clear_cache(void)
        self._lib.rbx_decompile_clear_cache.argtypes = []
        self._lib.rbx_decompile_clear_cache.restype = None

        # const char* rbx_decompile_version(void)
        # Returned pointer is static and must NOT be passed to rbx_decompile_free().
        self._lib.rbx_decompile_version.argtypes = []
        self._lib.rbx_decompile_version.restype = ctypes.c_char_p

    def version(self) -> str:
        """Return the semantic version string of rbx-decompile."""
        raw = self._lib.rbx_decompile_version()
        return raw.decode("utf-8") if raw else ""

    def is_bytecode(self, data: bytes) -> bool:
        """Check whether data parses as valid Luau bytecode."""
        return bool(self._lib.rbx_decompile_is_bytecode(data, len(data)))

    def clear_cache(self) -> None:
        """Clear the in-memory decompilation cache."""
        self._lib.rbx_decompile_clear_cache()

    def decompile(
        self,
        data: bytes,
        *,
        roblox_opcodes: bool = False,
        script_name: str | None = None,
        smart_types: str | None = "roblox",
        exact_bytecode: bool = False,
    ) -> str:
        """Decompile Luau bytecode bytes into UTF-8 Luau source code."""
        out_source = ctypes.c_void_p()
        out_source_len = ctypes.c_size_t()
        out_error = ctypes.c_void_p()

        status = self._lib.rbx_decompile_luac(
            data,
            len(data),
            int(roblox_opcodes),
            script_name.encode("utf-8") if script_name is not None else None,
            smart_types.encode("utf-8") if smart_types is not None else None,
            int(exact_bytecode),
            ctypes.byref(out_source),
            ctypes.byref(out_source_len),
            ctypes.byref(out_error),
        )

        try:
            if status == RBX_DECOMPILE_OK:
                if not out_source.value:
                    return ""
                return ctypes.string_at(out_source.value, out_source_len.value).decode("utf-8")

            error_msg = (
                ctypes.string_at(out_error.value).decode("utf-8", errors="replace")
                if out_error.value
                else "unknown error"
            )
            raise RbxDecompileError(status, error_msg)
        finally:
            if out_source.value:
                self._lib.rbx_decompile_free(out_source)
            if out_error.value:
                self._lib.rbx_decompile_free(out_error)


def main() -> int:
    if len(sys.argv) < 2:
        print(f"Usage: python {Path(__file__).name} <path-to-bytecode.luauc> [path-to-library]")
        return 1

    bytecode_path = Path(sys.argv[1])
    library_path = sys.argv[2] if len(sys.argv) > 2 else None

    decompiler = RbxDecompiler(library_path)
    print(f"rbx-decompile version: {decompiler.version()}", file=sys.stderr)

    bytecode = bytecode_path.read_bytes()
    if not decompiler.is_bytecode(bytecode):
        print(f"Error: {bytecode_path} does not contain valid Luau bytecode.", file=sys.stderr)
        return 1

    source = decompiler.decompile(
        bytecode,
        roblox_opcodes=False,
        script_name=bytecode_path.name,
        smart_types="roblox",
        exact_bytecode=False,
    )
    print(source)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
