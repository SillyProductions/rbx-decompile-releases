# rbx-decompile Library Files

In each `rbx-decompile` release, we include C-ABI shared library files for each supported platform:

| Platform | Library Files |
| --- | --- |
| Windows (`windows-amd64`) | `rbx-decompile.dll`, `rbx-decompile.h`, `rbx-decompile.def`, `rbx-decompile.lib` |
| Linux (`linux-amd64`, `linux-arm64`) | `librbx-decompile.so`, `rbx-decompile.h` |
| macOS (`darwin-arm64`, `darwin-amd64`) | `librbx-decompile.dylib`, `rbx-decompile.h` |

## Usage

Usage of shared library files differs from language to language. If your preferred language is not included as an example below, search online for `"How to use Foreign Function Interfaces in <language>"` where `<language>` is your preferred programming language.

## Library Documentation

All exported C-ABI symbols are declared in `rbx-decompile.h`.

### Status Codes

Functions that return a status code use the following values:

| Constant | Value | Description |
| --- | --- | --- |
| `RBX_DECOMPILE_OK` | `0` | Operation succeeded. |
| `RBX_DECOMPILE_ERR_ARG` | `1` | Invalid argument passed to the function. |
| `RBX_DECOMPILE_ERR_FAILED` | `2` | Decompilation failed (see `out_error` for details). |
| `RBX_DECOMPILE_ERR_INTERNAL` | `3` | Internal error occurred. |

### Exported Functions

#### `rbx_decompile_luac`

```c
int rbx_decompile_luac(
    const uint8_t* data,
    size_t data_len,
    int roblox_opcodes,
    const char* script_name,
    const char* smart_types,
    int exact_bytecode,
    char** out_source,
    size_t* out_source_len,
    char** out_error
);
```

Decompiles standalone Luau bytecode into UTF-8 Luau source code.

- `data` - Pointer to compiled Luau bytecode bytes.
- `data_len` - Byte length of `data`.
- `roblox_opcodes` - Opcode encoding format. Pass `0` for standard upstream encoding, or a non-zero value for Roblox specialized opcode encoding.
- `script_name` - Optional NUL-terminated UTF-8 script name hint (pass `NULL` if unused).
- `smart_types` - Optional NUL-terminated UTF-8 smart-typing mode:
  - `"roblox"` (or `NULL` / `""`) - Standard decompilation with automatic smart-typing (default).
  - `"none"` - Fast decompilation without smart-typing.
- `exact_bytecode` - Pass `0` for standard idiomatic output, or a non-zero value for exact decompilation (zero cosmetic rewrites, preserves all lineinfo with blank lines so recompiled bytecode matches 1:1).
- `out_source` - Required. On success, receives a heap-allocated NUL-terminated UTF-8 source string. Must be freed with `rbx_decompile_free()`.
- `out_source_len` - Optional (`NULL` allowed). Receives the byte length of `*out_source`, excluding the NUL terminator.
- `out_error` - Optional (`NULL` allowed). On failure, receives a heap-allocated NUL-terminated UTF-8 error string. Must be freed with `rbx_decompile_free()`.

Returns `RBX_DECOMPILE_OK` (`0`) on success, or a non-zero status code on failure.

#### `rbx_decompile_is_bytecode`

```c
int rbx_decompile_is_bytecode(const uint8_t* data, size_t data_len);
```

Checks whether the buffer `[data, data + data_len)` parses as valid Luau bytecode. Returns `1` if valid, or `0` otherwise.

#### `rbx_decompile_free`

```c
void rbx_decompile_free(void* ptr);
```

Frees any buffer or error string allocated by `rbx_decompile_*` functions (such as `out_source` and `out_error`). Passing `NULL` is a safe no-op.

#### `rbx_decompile_clear_cache`

```c
void rbx_decompile_clear_cache(void);
```

Clears the in-memory decompilation cache.

#### `rbx_decompile_version`

```c
const char* rbx_decompile_version(void);
```

Returns the semantic version of `rbx-decompile` as a static NUL-terminated UTF-8 string. Do **not** pass the returned pointer to `rbx_decompile_free()`.

### Memory Management

- Always free buffers returned through `out_source` and `out_error` using `rbx_decompile_free()` rather than your language or runtime's own allocator/free function.
- In FFI bindings (such as Python `ctypes` or C# P/Invoke), receive `out_source` and `out_error` as raw pointers (`c_void_p`, `IntPtr`, etc.), copy/decode the UTF-8 string, and then pass the original pointer to `rbx_decompile_free()`.
- Never pass the pointer returned by `rbx_decompile_version()` to `rbx_decompile_free()`, and avoid FFI return marshalers (such as C# `string` return marshaling) that automatically attempt to free returned pointers.

## Language-Specific Implementations

- [C / C++ Usage](./c_usage.c)
- [Python Usage](./python_usage.py)
- [C# (.NET) Usage](./csharp_usage.cs)
- [Rust Usage](./rust_usage.rs)
- [Node.js Usage](./node_usage.mjs)
- [Go Usage](./go_usage.go)
