"""Atomic non-replacing publication of an audited snapshot."""
import ctypes
import errno
import os
import sys
from pathlib import Path

def publish_directory(staged: Path, destination: Path, error_type):
    """Atomically rename without replacing even an empty competing directory."""
    library = ctypes.CDLL(None, use_errno=True)
    if sys.platform == "darwin":
        rename = library.renamex_np
        rename.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint]
        rename.restype = ctypes.c_int
        result = rename(os.fsencode(staged), os.fsencode(destination), 0x00000004)  # RENAME_EXCL
    elif sys.platform.startswith("linux") and hasattr(library, "renameat2"):
        rename = library.renameat2
        rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
        rename.restype = ctypes.c_int
        result = rename(-100, os.fsencode(staged), -100, os.fsencode(destination), 1)  # RENAME_NOREPLACE
    else:
        raise error_type("Atomic non-replacing directory export requires macOS or Linux with renameat2.")
    if result:
        code = ctypes.get_errno()
        if code in (errno.EEXIST, errno.ENOTEMPTY):
            raise error_type("Output already exists; choose a new directory.")
        raise error_type(f"Atomic publication failed ({code}).")
