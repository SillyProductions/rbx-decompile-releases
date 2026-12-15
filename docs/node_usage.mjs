/**
 * Example Node.js FFI wrapper for the rbx-decompile C-ABI shared library.
 *
 * Prerequisite:
 *   npm install koffi
 *
 * Run:
 *   node node_usage.mjs <path-to-bytecode.luauc> [path-to-library]
 */

import fs from "node:fs";
import path from "node:path";
import koffi from "koffi";

export const RBX_DECOMPILE_OK = 0;
export const RBX_DECOMPILE_ERR_ARG = 1;
export const RBX_DECOMPILE_ERR_FAILED = 2;
export const RBX_DECOMPILE_ERR_INTERNAL = 3;

export function defaultLibraryName() {
    if (process.platform === "win32") return "rbx-decompile.dll";
    if (process.platform === "darwin") return "librbx-decompile.dylib";
    return "librbx-decompile.so";
}

export class RbxDecompiler {
    constructor(libraryPath = null) {
        const resolved = libraryPath ?? path.resolve(defaultLibraryName());
        this._lib = koffi.load(resolved);

        this._decompileLuac = this._lib.func(
            "int rbx_decompile_luac(const uint8_t *data, size_t data_len, int roblox_opcodes, const char *script_name, const char *smart_types, int exact_bytecode, _Out_ void **out_source, _Out_ size_t *out_source_len, _Out_ void **out_error)",
        );
        this._isBytecode = this._lib.func(
            "int rbx_decompile_is_bytecode(const uint8_t *data, size_t data_len)",
        );
        this._free = this._lib.func("void rbx_decompile_free(void *ptr)");
        this._clearCache = this._lib.func("void rbx_decompile_clear_cache()");
        this._version = this._lib.func("const char *rbx_decompile_version()");
    }

    version() {
        return this._version();
    }

    isBytecode(data) {
        return this._isBytecode(data, data.length) !== 0;
    }

    clearCache() {
        this._clearCache();
    }

    decompile(
        data,
        {
            robloxOpcodes = false,
            scriptName = null,
            smartTypes = "roblox",
            exactBytecode = false,
        } = {},
    ) {
        const outSource = [null];
        const outSourceLen = [0];
        const outError = [null];

        const status = this._decompileLuac(
            data,
            data.length,
            robloxOpcodes ? 1 : 0,
            scriptName,
            smartTypes,
            exactBytecode ? 1 : 0,
            outSource,
            outSourceLen,
            outError,
        );

        try {
            if (status === RBX_DECOMPILE_OK) {
                if (!outSource[0] || outSourceLen[0] === 0) return "";
                const bytes = koffi.decode(
                    outSource[0],
                    "uint8_t",
                    outSourceLen[0],
                );
                return Buffer.from(bytes).toString("utf8");
            }

            const errorMsg = outError[0]
                ? koffi.decode(outError[0], "str")
                : "unknown error";
            throw new Error(
                `rbx-decompile failed (status ${status}): ${errorMsg}`,
            );
        } finally {
            if (outSource[0]) this._free(outSource[0]);
            if (outError[0]) this._free(outError[0]);
        }
    }
}

function main() {
    const [, scriptPath, bytecodePath, libraryPath] = process.argv;
    if (!bytecodePath) {
        console.error(
            `Usage: node ${path.basename(scriptPath)} <path-to-bytecode.luauc> [path-to-library]`,
        );
        process.exit(1);
    }

    const decompiler = new RbxDecompiler(libraryPath ?? null);
    console.error(`rbx-decompile version: ${decompiler.version()}`);

    const bytecode = fs.readFileSync(bytecodePath);
    if (!decompiler.isBytecode(bytecode)) {
        console.error(
            `Error: ${bytecodePath} does not contain valid Luau bytecode.`,
        );
        process.exit(1);
    }

    const source = decompiler.decompile(bytecode, {
        robloxOpcodes: false,
        scriptName: path.basename(bytecodePath),
        smartTypes: "roblox",
        exactBytecode: false,
    });

    console.log(source);
}

main();
