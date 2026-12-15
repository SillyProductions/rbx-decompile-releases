//! Example Rust FFI wrapper for the rbx-decompile C-ABI shared library.
//!
//! Build example:
//!   rustc rust_usage.rs -L . -l rbx-decompile
//!
//! Run:
//!   ./rust_usage <path-to-bytecode.luauc>

use std::env;
use std::ffi::{c_char, c_int, c_void, CStr, CString};
use std::fs;
use std::path::Path;
use std::process;
use std::ptr;

pub const RBX_DECOMPILE_OK: c_int = 0;
pub const RBX_DECOMPILE_ERR_ARG: c_int = 1;
pub const RBX_DECOMPILE_ERR_FAILED: c_int = 2;
pub const RBX_DECOMPILE_ERR_INTERNAL: c_int = 3;

#[link(name = "rbx-decompile")]
unsafe extern "C" {
    fn rbx_decompile_luac(
        data: *const u8,
        data_len: usize,
        roblox_opcodes: c_int,
        script_name: *const c_char,
        smart_types: *const c_char,
        exact_bytecode: c_int,
        out_source: *mut *mut c_char,
        out_source_len: *mut usize,
        out_error: *mut *mut c_char,
    ) -> c_int;

    fn rbx_decompile_is_bytecode(data: *const u8, data_len: usize) -> c_int;
    fn rbx_decompile_free(ptr: *mut c_void);
    fn rbx_decompile_clear_cache();
    fn rbx_decompile_version() -> *const c_char;
}

pub fn version() -> String {
    unsafe {
        CStr::from_ptr(rbx_decompile_version())
            .to_string_lossy()
            .into_owned()
    }
}

pub fn is_bytecode(data: &[u8]) -> bool {
    unsafe { rbx_decompile_is_bytecode(data.as_ptr(), data.len()) != 0 }
}

pub fn clear_cache() {
    unsafe { rbx_decompile_clear_cache() };
}

pub fn decompile(
    data: &[u8],
    roblox_opcodes: bool,
    script_name: Option<&str>,
    smart_types: Option<&str>,
    exact_bytecode: bool,
) -> Result<String, String> {
    let c_script_name = script_name
        .map(|s| CString::new(s).map_err(|_| "script_name contains NUL byte".to_string()))
        .transpose()?;
    let c_smart_types = smart_types
        .map(|s| CString::new(s).map_err(|_| "smart_types contains NUL byte".to_string()))
        .transpose()?;

    let mut out_source: *mut c_char = ptr::null_mut();
    let mut out_source_len: usize = 0;
    let mut out_error: *mut c_char = ptr::null_mut();

    let status = unsafe {
        rbx_decompile_luac(
            data.as_ptr(),
            data.len(),
            roblox_opcodes as c_int,
            c_script_name.as_ref().map_or(ptr::null(), |s| s.as_ptr()),
            c_smart_types.as_ref().map_or(ptr::null(), |s| s.as_ptr()),
            exact_bytecode as c_int,
            &mut out_source,
            &mut out_source_len,
            &mut out_error,
        )
    };

    let result = if status == RBX_DECOMPILE_OK {
        if out_source.is_null() {
            Ok(String::new())
        } else {
            let bytes =
                unsafe { std::slice::from_raw_parts(out_source as *const u8, out_source_len) };
            Ok(String::from_utf8_lossy(bytes).into_owned())
        }
    } else if !out_error.is_null() {
        let msg = unsafe { CStr::from_ptr(out_error).to_string_lossy().into_owned() };
        Err(format!("rbx-decompile failed (status {status}): {msg}"))
    } else {
        Err(format!("rbx-decompile failed (status {status})"))
    };

    unsafe {
        if !out_source.is_null() {
            rbx_decompile_free(out_source as *mut c_void);
        }
        if !out_error.is_null() {
            rbx_decompile_free(out_error as *mut c_void);
        }
    }

    result
}

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.len() < 2 {
        eprintln!("Usage: {} <path-to-bytecode.luauc>", args[0]);
        process::exit(1);
    }

    eprintln!("rbx-decompile version: {}", version());

    let path = Path::new(&args[1]);
    let bytecode = fs::read(path).unwrap_or_else(|err| {
        eprintln!("Error reading {}: {err}", path.display());
        process::exit(1);
    });

    if !is_bytecode(&bytecode) {
        eprintln!(
            "Error: {} does not contain valid Luau bytecode.",
            path.display()
        );
        process::exit(1);
    }

    let script_name = path.file_name().and_then(|n| n.to_str());
    match decompile(&bytecode, false, script_name, Some("roblox"), false) {
        Ok(source) => println!("{source}"),
        Err(err) => {
            eprintln!("{err}");
            process::exit(1);
        }
    }
}
