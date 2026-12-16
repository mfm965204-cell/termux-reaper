"""ELF64 writer — Errorlang's executable container.

The kernel's loader wants an ELF header and at least one PT_LOAD program header;
everything after that is ours. This writes a single loadable segment containing
the ELF header, the program header, the code and the constant data, so the file
is one contiguous blob mapped at 0x400000 and entered at `BASE + CODE_OFFSET`.

No linker, no libc, no dynamic loader: the produced file is statically laid out
and self-contained.
"""

import os
import struct

BASE = 0x400000
CODE_OFFSET = 0x78          # 64-byte ELF header + 56-byte program header
PAGE = 0x1000


def build(code, data, entry_offset=CODE_OFFSET, base=BASE, flags=7, heap=0):
    """Return the bytes of a runnable static ELF64 executable.

    `heap` bytes of zero-filled, writable memory are mapped after the file
    image: the kernel zeroes everything between p_filesz and p_memsz, which is
    exactly the heap the runtime bump-allocates from.
    """
    entry = base + entry_offset
    payload = code + data
    file_size = entry_offset + len(payload)
    memory_size = file_size + heap

    ident = b"\x7fELF" + bytes([2, 1, 1, 0]) + bytes(8)   # 64-bit, little, SysV
    header = struct.pack(
        "<16sHHIQQQIHHHHHH",
        ident,
        2,              # e_type = ET_EXEC
        0x3E,           # e_machine = x86-64
        1,              # e_version
        entry,          # e_entry
        64,             # e_phoff
        0,              # e_shoff
        0,              # e_flags
        64,             # e_ehsize
        56,             # e_phentsize
        1,              # e_phnum
        0, 0, 0,        # no section headers
    )
    program_header = struct.pack(
        "<IIQQQQQQ",
        1,              # PT_LOAD
        flags,          # 7 = read, write, execute
        0,              # p_offset
        base,           # p_vaddr
        base,           # p_paddr
        file_size,      # p_filesz
        memory_size,    # p_memsz (file image + zero-filled heap)
        PAGE,           # p_align
    )

    blob = header + program_header + payload
    if len(blob) != file_size:
        raise AssertionError("layout mismatch: %d vs %d" % (len(blob), file_size))
    return blob


def write(path, code, data, entry_offset=CODE_OFFSET, heap=0):
    blob = build(code, data, entry_offset, heap=heap)
    with open(path, "wb") as handle:
        handle.write(blob)
    try:
        os.chmod(path, 0o755)
    except OSError:
        pass                      # some filesystems (shared storage) refuse this
    return len(blob)
