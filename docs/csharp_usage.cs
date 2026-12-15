// Example C# (.NET) P/Invoke wrapper for the rbx-decompile C-ABI shared library.
//
// Place the platform shared library (rbx-decompile.dll, librbx-decompile.so, or
// librbx-decompile.dylib) next to your compiled binary or on the library search path.

using System;
using System.IO;
using System.Runtime.InteropServices;

internal static class RbxDecompile
{
    private const string LibraryName = "rbx-decompile";

    public const int RBX_DECOMPILE_OK = 0;
    public const int RBX_DECOMPILE_ERR_ARG = 1;
    public const int RBX_DECOMPILE_ERR_FAILED = 2;
    public const int RBX_DECOMPILE_ERR_INTERNAL = 3;

    [DllImport(LibraryName, CallingConvention = CallingConvention.Cdecl)]
    private static extern int rbx_decompile_luac(
        byte[] data,
        nuint dataLen,
        int robloxOpcodes,
        [MarshalAs(UnmanagedType.LPUTF8Str)] string? scriptName,
        [MarshalAs(UnmanagedType.LPUTF8Str)] string? smartTypes,
        int exactBytecode,
        out IntPtr outSource,
        out nuint outSourceLen,
        out IntPtr outError
    );

    [DllImport(LibraryName, CallingConvention = CallingConvention.Cdecl)]
    private static extern int rbx_decompile_is_bytecode(byte[] data, nuint dataLen);

    [DllImport(LibraryName, CallingConvention = CallingConvention.Cdecl)]
    private static extern void rbx_decompile_free(IntPtr ptr);

    [DllImport(LibraryName, CallingConvention = CallingConvention.Cdecl)]
    private static extern void rbx_decompile_clear_cache();

    // Return IntPtr instead of string so .NET does not attempt to free the static C string.
    [DllImport(LibraryName, CallingConvention = CallingConvention.Cdecl)]
    private static extern IntPtr rbx_decompile_version();

    public static string Version() =>
        Marshal.PtrToStringUTF8(rbx_decompile_version()) ?? string.Empty;

    public static bool IsBytecode(byte[] data) =>
        rbx_decompile_is_bytecode(data, (nuint)data.Length) != 0;

    public static void ClearCache() =>
        rbx_decompile_clear_cache();

    public static string Decompile(
        byte[] data,
        bool robloxOpcodes = false,
        string? scriptName = null,
        string? smartTypes = "roblox",
        bool exactBytecode = false)
    {
        IntPtr outSource = IntPtr.Zero;
        IntPtr outError = IntPtr.Zero;

        try
        {
            int status = rbx_decompile_luac(
                data,
                (nuint)data.Length,
                robloxOpcodes ? 1 : 0,
                scriptName,
                smartTypes,
                exactBytecode ? 1 : 0,
                out outSource,
                out nuint outSourceLen,
                out outError
            );

            if (status == RBX_DECOMPILE_OK)
            {
                return outSource == IntPtr.Zero
                    ? string.Empty
                    : Marshal.PtrToStringUTF8(outSource, checked((int)outSourceLen));
            }

            string error = outError != IntPtr.Zero
                ? Marshal.PtrToStringUTF8(outError) ?? "unknown error"
                : "unknown error";
            throw new InvalidOperationException($"rbx-decompile failed (status {status}): {error}");
        }
        finally
        {
            if (outSource != IntPtr.Zero) rbx_decompile_free(outSource);
            if (outError != IntPtr.Zero) rbx_decompile_free(outError);
        }
    }
}

internal static class Program
{
    private static int Main(string[] args)
    {
        if (args.Length < 1)
        {
            Console.Error.WriteLine("Usage: csharp_usage <path-to-bytecode.luauc>");
            return 1;
        }

        Console.Error.WriteLine($"rbx-decompile version: {RbxDecompile.Version()}");

        string bytecodePath = args[0];
        byte[] bytecode = File.ReadAllBytes(bytecodePath);

        if (!RbxDecompile.IsBytecode(bytecode))
        {
            Console.Error.WriteLine($"Error: {bytecodePath} does not contain valid Luau bytecode.");
            return 1;
        }

        string source = RbxDecompile.Decompile(
            bytecode,
            robloxOpcodes: false,
            scriptName: Path.GetFileName(bytecodePath),
            smartTypes: "roblox",
            exactBytecode: false
        );

        Console.WriteLine(source);
        return 0;
    }
}
