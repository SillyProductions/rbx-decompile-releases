/*
 * Example C usage for the rbx-decompile C-ABI shared library.
 *
 * Build examples:
 *   Windows (MSVC): cl c_usage.c rbx-decompile.lib
 *   Linux:          cc c_usage.c -I. -L. -lrbx-decompile -Wl,-rpath,. -o c_usage
 *   macOS:          cc c_usage.c -I. -L. -lrbx-decompile -Wl,-rpath,. -o c_usage
 *
 * Run:
 *   ./c_usage <path-to-bytecode.luauc>
 */

#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include "rbx-decompile.h"

static uint8_t *read_file(const char *path, size_t *out_len)
{
    FILE *file = fopen(path, "rb");
    if (!file)
    {
        return NULL;
    }

    if (fseek(file, 0, SEEK_END) != 0)
    {
        fclose(file);
        return NULL;
    }

    long size = ftell(file);
    if (size < 0)
    {
        fclose(file);
        return NULL;
    }
    rewind(file);

    uint8_t *buf = (uint8_t *)malloc((size_t)size);
    if (!buf)
    {
        fclose(file);
        return NULL;
    }

    size_t read_len = fread(buf, 1, (size_t)size, file);
    fclose(file);
    if (read_len != (size_t)size)
    {
        free(buf);
        return NULL;
    }

    *out_len = (size_t)size;
    return buf;
}

int main(int argc, char **argv)
{
    if (argc < 2)
    {
        fprintf(stderr, "Usage: %s <path-to-bytecode.luauc>\n", argv[0]);
        return 1;
    }

    fprintf(stderr, "rbx-decompile version: %s\n", rbx_decompile_version());

    size_t data_len = 0;
    uint8_t *data = read_file(argv[1], &data_len);
    if (!data)
    {
        fprintf(stderr, "Error: failed to read file '%s'.\n", argv[1]);
        return 1;
    }

    if (!rbx_decompile_is_bytecode(data, data_len))
    {
        fprintf(stderr, "Error: '%s' does not contain valid Luau bytecode.\n", argv[1]);
        free(data);
        return 1;
    }

    char *source = NULL;
    size_t source_len = 0;
    char *error = NULL;

    int status = rbx_decompile_luac(
        data,
        data_len,
        0,        /* roblox_opcodes (0 = standard, non-zero = Roblox) */
        argv[1],  /* script_name (optional) */
        "roblox", /* smart_types ("roblox" or "none") */
        0,        /* exact_bytecode (0 = standard, non-zero = exact) */
        &source,
        &source_len,
        &error);

    if (status == RBX_DECOMPILE_OK)
    {
        if (source && source_len > 0)
        {
            fwrite(source, 1, source_len, stdout);
            putchar('\n');
        }
    }
    else
    {
        fprintf(
            stderr,
            "Decompilation failed (status %d): %s\n",
            status,
            error ? error : "unknown error");
    }

    rbx_decompile_free(source);
    rbx_decompile_free(error);
    free(data);
    return status == RBX_DECOMPILE_OK ? 0 : 1;
}
