# rbx-decompile CLI

In each rbx-decompile release, you will find a CLI binary inside. With this CLI, you can directly decompile both Luau bytecode & entire RBXM/RBXLs.

# Usage

The CLI both accepts bulk decompilation via the `input` folder in your working directory, directly passing in a single input file, or passing in an input folder.
After decompilation, these files are immediately passed into the `output` folder in your working directory. If no folder exists, it will automatically create one.

To view the full CLI help menu, you may run `rbx-decompile --help`

## Standard Decompilation
Standard decompiler (automatic smart-typing, standard encoding)

- - Decompile entire `input` folder `rbx-decompile`
- - Decompile specific target file `rbx-decompile ./path/to/file.luauc`
- - Decompile target folder `rbx-decompile ./path/to/folder`

## Fast Decompilation
Same as standard decompilation, except does not apply smart typing.

- - Decompile entire `input` folder `rbx-decompile --smart-types none`
- - Decompile specific target file `rbx-decompile --smart-types none ./path/to/file.luauc`
- - Decompile target folder `rbx-decompile --smart-types none ./path/to/folder`

## Exact Decompilation
Decompiles the input file with zero cosmetic rewrites, and preserves all lineinfo. Intended to ensure input bytecode hash will match 1:1 with recompiled bytecode.

- - Decompile entire `input` folder `rbx-decompile --exact-bytecode`
- - Decompile specific target file `rbx-decompile --exact-bytecode ./path/to/file.luauc`
- - Decompile target folder `rbx-decompile --exact-bytecode ./path/to/folder`

## Specialized Encoding
Some platforms such as ROBLOX have specialized opcode encoding, of which needs to be correctly handled. In order to decompile these, you will need to pass in an opcode encoding format.

- - ROBLOX Encoding: `rbx-decompile --opcode-encoding roblox`

All previous decompiler flags are supported on specialized encoding.