// Example Go (cgo) wrapper for the rbx-decompile C-ABI shared library.
//
// Place rbx-decompile.h and the platform shared library alongside this file
// (or adjust the #cgo CFLAGS/LDFLAGS below), then run:
//   go run go_usage.go <path-to-bytecode.luauc>

package main

/*
#cgo CFLAGS: -I.
#cgo LDFLAGS: -L. -lrbx-decompile
#include <stdlib.h>
#include "rbx-decompile.h"
*/
import "C"

import (
	"fmt"
	"os"
	"path/filepath"
	"unsafe"
)

func version() string {
	return C.GoString(C.rbx_decompile_version())
}

func isBytecode(data []byte) bool {
	if len(data) == 0 {
		return false
	}
	return C.rbx_decompile_is_bytecode((*C.uint8_t)(unsafe.Pointer(&data[0])), C.size_t(len(data))) != 0
}

func clearCache() {
	C.rbx_decompile_clear_cache()
}

func decompile(data []byte, robloxOpcodes bool, scriptName, smartTypes string, exactBytecode bool) (string, error) {
	if len(data) == 0 {
		return "", fmt.Errorf("bytecode buffer is empty")
	}

	var cScriptName *C.char
	if scriptName != "" {
		cScriptName = C.CString(scriptName)
		defer C.free(unsafe.Pointer(cScriptName))
	}

	var cSmartTypes *C.char
	if smartTypes != "" {
		cSmartTypes = C.CString(smartTypes)
		defer C.free(unsafe.Pointer(cSmartTypes))
	}

	var outSource *C.char
	var outSourceLen C.size_t
	var outError *C.char
	defer func() {
		C.rbx_decompile_free(unsafe.Pointer(outSource))
		C.rbx_decompile_free(unsafe.Pointer(outError))
	}()

	robloxFlag := C.int(0)
	if robloxOpcodes {
		robloxFlag = 1
	}
	exactFlag := C.int(0)
	if exactBytecode {
		exactFlag = 1
	}

	status := C.rbx_decompile_luac(
		(*C.uint8_t)(unsafe.Pointer(&data[0])),
		C.size_t(len(data)),
		robloxFlag,
		cScriptName,
		cSmartTypes,
		exactFlag,
		&outSource,
		&outSourceLen,
		&outError,
	)

	if status != C.RBX_DECOMPILE_OK {
		if outError != nil {
			return "", fmt.Errorf("rbx-decompile failed (status %d): %s", int(status), C.GoString(outError))
		}
		return "", fmt.Errorf("rbx-decompile failed (status %d)", int(status))
	}

	if outSource == nil {
		return "", nil
	}
	return C.GoStringN(outSource, C.int(outSourceLen)), nil
}

func main() {
	if len(os.Args) < 2 {
		fmt.Fprintf(os.Stderr, "Usage: %s <path-to-bytecode.luauc>\n", filepath.Base(os.Args[0]))
		os.Exit(1)
	}

	fmt.Fprintf(os.Stderr, "rbx-decompile version: %s\n", version())

	bytecodePath := os.Args[1]
	data, err := os.ReadFile(bytecodePath)
	if err != nil {
		fmt.Fprintf(os.Stderr, "Error reading %s: %v\n", bytecodePath, err)
		os.Exit(1)
	}

	if !isBytecode(data) {
		fmt.Fprintf(os.Stderr, "Error: %s does not contain valid Luau bytecode.\n", bytecodePath)
		os.Exit(1)
	}

	source, err := decompile(data, false, filepath.Base(bytecodePath), "roblox", false)
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}

	fmt.Println(source)
}
