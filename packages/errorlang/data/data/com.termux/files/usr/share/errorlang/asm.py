"""A tiny x86-64 assembler, written from scratch.

Errorlang's native backend needs to emit machine code without gcc, clang, as or
ld. This module encodes instructions byte by byte, keeps a label table, and
records fixups that are resolved once the final layout is known.

Only the instructions the backend actually needs are here, which is why it is
readable. Registers are integers 0-15 in encoding order.
"""

RAX, RCX, RDX, RBX, RSP, RBP, RSI, RDI = 0, 1, 2, 3, 4, 5, 6, 7
R8, R9, R10, R11, R12, R13, R14, R15 = 8, 9, 10, 11, 12, 13, 14, 15

REG_NAMES = {
    RAX: "rax", RCX: "rcx", RDX: "rdx", RBX: "rbx",
    RSP: "rsp", RBP: "rbp", RSI: "rsi", RDI: "rdi",
    R8: "r8", R9: "r9", R10: "r10", R11: "r11",
    R12: "r12", R13: "r13", R14: "r14", R15: "r15",
}

# condition codes for setcc / jcc
CC = {
    "e": 0x4, "z": 0x4, "ne": 0x5, "nz": 0x5,
    "l": 0xC, "nge": 0xC, "ge": 0xD, "nl": 0xD,
    "le": 0xE, "ng": 0xE, "g": 0xF, "nle": 0xF,
    "b": 0x2, "ae": 0x3, "be": 0x6, "a": 0x7,
    "s": 0x8, "ns": 0x9,
}


class Asm:
    """Code buffer + labels + fixups. Offsets are relative to the code start."""

    def __init__(self):
        self.code = bytearray()
        self.labels = {}
        self.fixups = []          # (offset, kind, label)
        self.strings = []         # (label, bytes)
        self._next_string = 0
        self._next_label = 0

    # -- infrastructure ----------------------------------------------------
    def here(self):
        return len(self.code)

    def raw(self, *values):
        for value in values:
            self.code.append(value & 0xFF)

    def label(self, name):
        if name in self.labels:
            raise ValueError("duplicate label %s" % name)
        self.labels[name] = len(self.code)

    def new_label(self, hint="L"):
        self._next_label += 1
        return "%s_%d" % (hint, self._next_label)

    def string(self, text):
        """Intern a byte string; returns a label whose address is its start."""
        self._next_string += 1
        name = "str_%d" % self._next_string
        data = text.encode("utf-8") if isinstance(text, str) else text
        self.strings.append((name, data))
        return name

    def value_string(self, text):
        """Emit a length-prefixed string value; returns the label of its header."""
        self._next_string += 1
        name = "s_%d" % self._next_string
        data = text.encode("utf-8") if isinstance(text, str) else text
        blob = len(data).to_bytes(8, "little") + data + b"\x00"
        self.strings.append((name, blob))
        return name

    def fixup(self, kind, name):
        self.fixups.append((len(self.code), kind, name))
        if kind in ("rel32", "rel32_lea"):
            self.raw(0, 0, 0, 0)
        elif kind == "abs64":
            self.raw(*([0] * 8))
        else:
            raise ValueError(kind)

    # -- encodings ---------------------------------------------------------
    def rex(self, w=0, r=0, x=0, b=0, force=False):
        value = 0x40 | (w << 3) | (r << 2) | (x << 1) | b
        if value != 0x40 or force:
            self.raw(value)

    def modrm(self, mod, reg, rm):
        self.raw(((mod & 3) << 6) | ((reg & 7) << 3) | (rm & 7))

    def mov_imm64(self, reg, value):
        """mov reg, imm64"""
        self.rex(w=1, b=reg >> 3)
        self.raw(0xB8 + (reg & 7))
        self.raw(*[(value >> (8 * i)) & 0xFF for i in range(8)])

    def mov_imm32(self, reg, value):
        """mov reg, imm32 (sign-extended)"""
        self.rex(w=1, b=reg >> 3)
        self.raw(0xC7)
        self.modrm(3, 0, reg)
        self.raw(*[(value >> (8 * i)) & 0xFF for i in range(4)])

    def mov_reg(self, dst, src):
        """mov dst, src"""
        self.rex(w=1, r=src >> 3, b=dst >> 3)
        self.raw(0x89)
        self.modrm(3, src, dst)

    def load_local(self, dst, offset):
        """mov dst, [rbp - offset]  (offset must fit in one byte, 1..128)"""
        if not 0 <= offset <= 128:
            raise ValueError("local offset out of range: %d" % offset)
        self.rex(w=1, r=dst >> 3)
        self.raw(0x8B)
        self.modrm(1, dst, RBP)
        self.raw(256 - offset if offset else 0)

    def store_local(self, src, offset):
        """mov [rbp - offset], src"""
        if not 0 <= offset <= 128:
            raise ValueError("local offset out of range: %d" % offset)
        self.rex(w=1, r=src >> 3)
        self.raw(0x89)
        self.modrm(1, src, RBP)
        self.raw(256 - offset if offset else 0)

    def add_reg(self, dst, src):
        self.rex(w=1, r=src >> 3, b=dst >> 3)
        self.raw(0x01)
        self.modrm(3, src, dst)

    def sub_reg(self, dst, src):
        self.rex(w=1, r=src >> 3, b=dst >> 3)
        self.raw(0x29)
        self.modrm(3, src, dst)

    def imul_reg(self, dst, src):
        self.rex(w=1, r=dst >> 3, b=src >> 3)
        self.raw(0x0F, 0xAF)
        self.modrm(3, dst, src)

    def cqo(self):
        self.raw(0x48, 0x99)

    def idiv_reg(self, reg):
        """idiv reg — quotient in rax, remainder in rdx. Call cqo() first."""
        self.rex(w=1, b=reg >> 3)
        self.raw(0xF7)
        self.modrm(3, 7, reg)

    def neg_reg(self, reg):
        self.rex(w=1, b=reg >> 3)
        self.raw(0xF7)
        self.modrm(3, 3, reg)

    def cmp_reg(self, left, right):
        """cmp left, right  (sets flags for left ? right)"""
        self.rex(w=1, r=right >> 3, b=left >> 3)
        self.raw(0x39)
        self.modrm(3, right, left)

    def test_reg(self, reg):
        self.rex(w=1, r=reg >> 3, b=reg >> 3)
        self.raw(0x85)
        self.modrm(3, reg, reg)

    def setcc(self, cc, reg):
        """setcc reg8 — needs a REX prefix for spl/bpl/sil/dil."""
        code = CC[cc]
        force = reg >= 4 and reg <= 7
        self.rex(r=reg >> 3, b=0, force=force or reg >= 8)
        self.raw(0x0F, 0x90 + code)
        self.modrm(3, 0, reg)

    def movzx8(self, dst, src):
        """movzx dst, src8"""
        force = src >= 4 and src <= 7
        self.rex(w=1, r=dst >> 3, b=src >> 3, force=force or src >= 8)
        self.raw(0x0F, 0xB6)
        self.modrm(3, dst, src)

    def push(self, reg):
        if reg >= 8:
            self.raw(0x41)
        self.raw(0x50 + (reg & 7))

    def pop(self, reg):
        if reg >= 8:
            self.raw(0x41)
        self.raw(0x58 + (reg & 7))

    def lea_rip(self, dst, label):
        """lea dst, [rip + disp32] — the label's address"""
        self.rex(w=1, r=dst >> 3)
        self.raw(0x8D)
        self.modrm(0, dst, 5)
        self.fixup("rel32_lea", label)

    def jmp(self, label):
        self.raw(0xE9)
        self.fixup("rel32", label)

    def jcc(self, cc, label):
        self.raw(0x0F, 0x80 + CC[cc])
        self.fixup("rel32", label)

    def call(self, label):
        self.raw(0xE8)
        self.fixup("rel32", label)

    def call_reg(self, reg):
        self.rex(w=0, b=reg >> 3)
        self.raw(0xFF)
        self.modrm(3, 2, reg)

    def ret(self):
        self.raw(0xC3)

    def syscall(self):
        self.raw(0x0F, 0x05)

    def movsx_local(self, dst, offset):
        """Load a local (same as load_local; kept for readability)."""
        self.load_local(dst, offset)

    # -- memory through a register (never use rsp/r12/rbp/r13 as the pointer) --
    def load_byte(self, dst, ptr):
        """movzx dst, byte [ptr]"""
        self.rex(w=1, r=dst >> 3, b=ptr >> 3)
        self.raw(0x0F, 0xB6)
        self.modrm(0, dst, ptr)

    def load_byte_rbp(self, dst, offset):
        """movzx dst, byte [rbp+offset]"""
        self.rex(w=1, r=dst >> 3)
        self.raw(0x0F, 0xB6)
        if -128 <= offset <= 127:
            self.modrm(1, dst, RBP)
            self.raw(offset & 0xFF)
        else:
            self.modrm(2, dst, RBP)
            self.raw(*[(offset >> (8 * i)) & 0xFF for i in range(4)])

    def load_indirect(self, dst, ptr):
        """mov dst, [ptr]"""
        self.rex(w=1, r=dst >> 3, b=ptr >> 3)
        self.raw(0x8B)
        self.modrm(0, dst, ptr)

    def store_indirect(self, src, ptr):
        """mov [ptr], src"""
        self.rex(w=1, r=src >> 3, b=ptr >> 3)
        self.raw(0x89)
        self.modrm(0, src, ptr)

    def store_byte(self, src8, ptr):
        """mov [ptr], src8"""
        self.rex(r=src8 >> 3, b=ptr >> 3, force=src8 >= 4)
        self.raw(0x88)
        self.modrm(0, src8, ptr)

    def store_byte_imm(self, ptr, value):
        """mov byte [ptr], imm8"""
        self.rex(b=ptr >> 3)
        self.raw(0xC6)
        self.modrm(0, 0, ptr)
        self.raw(value & 0xFF)

    def add_imm8_to_r8(self, reg8, value):
        """add reg8, imm8 (reg8 must be al/cl/dl/bl)"""
        self.rex(force=reg8 >= 4)
        self.raw(0x80)
        self.modrm(3, 0, reg8)
        self.raw(value & 0xFF)

    def sub_imm8(self, reg, value):
        """sub reg, imm8"""
        self.rex(w=1, b=reg >> 3)
        self.raw(0x83)
        self.modrm(3, 5, reg)
        self.raw(value & 0xFF)

    def add_imm8(self, reg, value):
        """add reg, imm8"""
        self.rex(w=1, b=reg >> 3)
        self.raw(0x83)
        self.modrm(3, 0, reg)
        self.raw(value & 0xFF)

    def and_imm8(self, reg, value):
        """and reg, imm8"""
        self.rex(w=1, b=reg >> 3)
        self.raw(0x83)
        self.modrm(3, 4, reg)
        self.raw(value & 0xFF)

    def xor_reg(self, dst, src):
        self.rex(w=1, r=src >> 3, b=dst >> 3)
        self.raw(0x31)
        self.modrm(3, src, dst)

    def div_reg(self, reg):
        """div reg — unsigned; quotient rax, remainder rdx. Zero rdx first."""
        self.rex(w=1, b=reg >> 3)
        self.raw(0xF7)
        self.modrm(3, 6, reg)

    def inc_reg(self, reg):
        self.rex(w=1, b=reg >> 3)
        self.raw(0xFF)
        self.modrm(3, 0, reg)

    def dec_reg(self, reg):
        self.rex(w=1, b=reg >> 3)
        self.raw(0xFF)
        self.modrm(3, 1, reg)

    def sub_rsp(self, amount):
        self.rex(w=1)
        self.raw(0x81)
        self.modrm(3, 5, RSP)
        self.raw(*[(amount >> (8 * i)) & 0xFF for i in range(4)])

    def add_rsp(self, amount):
        self.rex(w=1)
        self.raw(0x81)
        self.modrm(3, 0, RSP)
        self.raw(*[(amount >> (8 * i)) & 0xFF for i in range(4)])

    def mov_reg_mem_rbp(self, dst, offset):
        """mov dst, [rbp + offset] (signed offset, any size)"""
        self._mem_rbp(0x8B, dst, offset)

    def mov_mem_rbp_reg(self, offset, src):
        """mov [rbp + offset], src"""
        self._mem_rbp(0x89, src, offset)

    def _mem_rbp(self, opcode, reg, offset):
        self.rex(w=1, r=reg >> 3)
        self.raw(opcode)
        if -128 <= offset <= 127:
            self.modrm(1, reg, RBP)
            self.raw(offset & 0xFF)
        else:
            self.modrm(2, reg, RBP)
            self.raw(*[(offset >> (8 * i)) & 0xFF for i in range(4)])

    # -- layout ------------------------------------------------------------
    def layout(self, base, code_offset):
        """Resolve labels to absolute virtual addresses."""
        code_len = len(self.code)
        addresses = {}
        for name, offset in self.labels.items():
            addresses[name] = base + code_offset + offset

        data_offset = code_len
        data = bytearray()
        for name, blob in self.strings:
            addresses[name] = base + code_offset + data_offset + len(data)
            data.extend(blob)

        # the heap starts right after the file image
        addresses["HEAP_START"] = base + code_offset + code_len + len(data)
        addresses["HEAP_END"] = addresses["HEAP_START"] + getattr(self, "heap_size", 0)

        for offset, kind, name in self.fixups:
            if name not in addresses:
                raise KeyError("unresolved label %s" % name)
            target = addresses[name]
            if kind == "rel32":
                # the four bytes start at `offset`; instruction ends after them
                value = target - (base + code_offset + offset + 4)
            elif kind == "rel32_lea":
                # disp32 is relative to the END of the lea instruction
                value = target - (base + code_offset + offset + 4)
            elif kind == "abs64":
                value = target
            else:
                raise ValueError(kind)

            if kind == "abs64":
                for i in range(8):
                    self.code[offset + i] = (value >> (8 * i)) & 0xFF
            else:
                if not -2 ** 31 <= value < 2 ** 31:
                    raise ValueError("jump out of range for %s" % name)
                for i in range(4):
                    self.code[offset + i] = (value >> (8 * i)) & 0xFF

        return bytes(self.code), bytes(data), addresses


def disassemble_hint(code_bytes):
    """Not used at runtime — tests use objdump to check encodings."""
    return " ".join("%02x" % b for b in code_bytes)
