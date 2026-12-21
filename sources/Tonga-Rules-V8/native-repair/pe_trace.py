"""Read-only PE inspection. All generated evidence stays beside this script."""
import argparse
import bisect
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import struct
import sys
import os
try:
    from capstone import Cs, CS_ARCH_X86, CS_MODE_64
except ImportError:
    pass  # Only the optional disassembly commands need Capstone.

sys.path.insert(0, str(Path(__file__).parent / "tools"))

ROOT = Path(__file__).parent
INDEX_VERSION = "executable-sections-v2"
BINARIES = {
    "dll": Path(os.environ.get("TONGA_ORIGINAL_DLL", ROOT.parent / "inputs" / "Tonga.dll")),
    "game": ROOT.parent / "inputs" / "bfv.exe",
    "launcher": ROOT.parent / "inputs" / "TongaLauncher.exe",
    "game-live": Path(os.environ.get("TONGA_GAME_SNAPSHOT", ROOT.parent / "inputs" / "bfv-runtime.bin")),
}


class PE:
    def __init__(self, path):
        self.path = Path(path)
        self.data = self.path.read_bytes()
        self.digest = hashlib.sha256(self.data).hexdigest()
        pe = struct.unpack_from("<I", self.data, 0x3c)[0]
        nsec, optlen = struct.unpack_from("<H12xH", self.data, pe + 6)
        opt = pe + 24
        self.base = struct.unpack_from("<Q", self.data, opt + 24)[0]
        self.sections = []
        self.section_flags = {}
        for i in range(nsec):
            at = opt + optlen + i * 40
            name, vsz, va, sz, raw = struct.unpack_from("<8sIIII", self.data, at)
            name = name.rstrip(b"\0").decode()
            self.sections.append((name, va, vsz, raw, sz))
            self.section_flags[name] = struct.unpack_from("<I", self.data, at + 36)[0]
        self.funcs = []
        rva, size = struct.unpack_from("<II", self.data, opt + 112 + 3 * 8)
        if rva:
            off = self.offset(rva)
            for at in range(off, off + size, 12):
                begin, end, unwind = struct.unpack_from("<III", self.data, at)
                if begin and end > begin:
                    self.funcs.append((begin, end, unwind))
        self.funcs.sort()
        self.starts = [f[0] for f in self.funcs]
        # MSVC splits functions into chained RUNTIME_FUNCTION entries.
        # Follow UNW_FLAG_CHAININFO so a dump includes the whole function.
        self.chain_roots = {}
        self.function_groups = {}
        for f in self.funcs:
            root = f
            seen = set()
            while root[2] not in seen:
                seen.add(root[2])
                at = self.offset(root[2])
                version_flags, _, codes = struct.unpack_from('<BBB', self.data, at)
                if not (version_flags >> 3) & 4:
                    break
                at += 4 + ((codes + 1) & ~1) * 2
                root = struct.unpack_from('<III', self.data, at)
            self.chain_roots[f[0]] = root[0]
            prior = self.function_groups.get(root[0], root)
            self.function_groups[root[0]] = (min(prior[0], f[0]), max(prior[1], f[1]), root[2])
        self.imports = {}
        irva, isize = struct.unpack_from("<II", self.data, opt + 112 + 8)
        if irva:
            io = self.offset(irva)
            while True:
                oft, _, _, namerva, ft = struct.unpack_from("<IIIII", self.data, io)
                if not namerva:
                    break
                module = self.cstr(namerva)
                k = 0
                while True:
                    v = struct.unpack_from("<Q", self.data, self.offset(oft or ft) + k * 8)[0]
                    if not v:
                        break
                    name = f"ordinal-{v & 0xffff}" if v >> 63 else self.cstr(v + 2)
                    self.imports[self.base + ft + k * 8] = module + "!" + name
                    k += 1
                io += 20

    def offset(self, rva):
        if rva >= self.base:
            rva -= self.base
        for _, va, vsz, raw, sz in self.sections:
            if va <= rva < va + sz:
                return raw + rva - va
        raise ValueError(f"RVA outside file-backed sections {rva:#x}")

    def rva(self, offset):
        for _, va, vsz, raw, sz in self.sections:
            if raw <= offset < raw + sz:
                return va + offset - raw
        raise ValueError(offset)

    def cstr(self, rva, maximum=256):
        try:
            off = self.offset(rva)
        except ValueError:
            return ""
        b = self.data[off:off + maximum].split(b"\0", 1)[0]
        if b and all(32 <= x < 127 for x in b):
            return b.decode()
        return ""

    def func(self, rva):
        if rva >= self.base:
            rva -= self.base
        i = bisect.bisect_right(self.starts, rva) - 1
        if i >= 0 and self.funcs[i][0] <= rva < self.funcs[i][1]:
            return self.function_groups[self.chain_roots[self.funcs[i][0]]]

    def dump(self, start, end=None):
        if start >= self.base:
            start -= self.base
        f = self.func(start)
        if end is None:
            if not f:
                raise ValueError("No exception-table function found. Specify --end.")
            start, end, _ = f
        if end >= self.base:
            end -= self.base
        print(f"image {self.path.name} base {self.base:#x} sha256 {self.digest}")
        if f:
            print(f"function RVA {f[0]:#x}..{f[1]:#x}, unwind {f[2]:#x}")
        md = Cs(CS_ARCH_X86, CS_MODE_64)
        for address, size, mnemonic, operands in md.disasm_lite(
                self.data[self.offset(start):self.offset(end - 1) + 1], self.base + start):
            comments = []
            for m in re.finditer(r"\[rip ([+-]) (0x[0-9a-f]+)\]", operands):
                target = address + size + int(m[2], 16) * (1 if m[1] == "+" else -1)
                s = self.cstr(target)
                comments.append(hex(target) + (" " + repr(s) if s else "")
                                + (" " + self.imports[target] if target in self.imports else ""))
            print(f"{address:016x}  {mnemonic:9s} {operands}" + ("  # " + " | ".join(comments) if comments else ""))

    def index(self):
        out = ROOT / "evidence" / (self.path.name + ".sqlite")
        out.parent.mkdir(exist_ok=True)
        db = sqlite3.connect(out)
        db.execute("create table if not exists meta (digest text)")
        cache_key = self.digest + ":" + INDEX_VERSION
        if db.execute("select digest from meta").fetchone() == (cache_key,):
            return db
        db.executescript("drop table if exists refs; create table refs(src integer, dst integer, kind text); delete from meta;")
        md = Cs(CS_ARCH_X86, CS_MODE_64)
        md.skipdata = True
        batch = []
        for name, va, vsz, raw, sz in self.sections:
            if not self.section_flags[name] & 0x20000000:
                continue
            for a, size, mn, op in md.disasm_lite(self.data[raw:raw + sz], self.base + va):
                for m in re.finditer(r"\[rip ([+-]) (0x[0-9a-f]+)\]", op):
                    target = a + size + int(m[2], 16) * (1 if m[1] == "+" else -1)
                    batch.append((a, target, mn + " rip"))
                if (mn.startswith("j") or mn == "call" or mn == "movabs") and re.fullmatch(r"(?:[a-z0-9]+, )?0x[0-9a-f]+", op):
                    target = int(op.split("0x")[-1], 16)
                    if target < 0x8000000000000000:
                        batch.append((a, target, mn))
                if len(batch) > 5000:
                    db.executemany("insert into refs values(?,?,?)", batch)
                    batch.clear()
        db.executemany("insert into refs values(?,?,?)", batch)
        db.execute("create index refs_dst on refs(dst)")
        db.execute("insert into meta values(?)", (cache_key,))
        db.commit()
        return db

    def refs(self, target, width=1):
        if target < self.base:
            target += self.base
        db = self.index()
        for a, dst, kind in db.execute("select * from refs where dst>=? and dst<? order by src", (target, target + width)):
            f = self.func(a)
            print(f"RVA {a-self.base:#x} -> {dst-self.base:#x} {kind}; function {hex(f[0]) if f else '?'}")
        needle = struct.pack("<Q", target)
        at = 0
        count = 0
        while True:
            off = self.data.find(needle, at)
            if off < 0:
                break
            try:
                print(f"absolute pointer at RVA {self.rva(off):#x}")
            except ValueError:
                pass
            at = off + 1
            count += 1
            if count > 100:
                print("pointer results truncated")
                break

    def strings(self, pattern):
        rex = re.compile(pattern, re.I)
        for m in re.finditer(rb"[\x20-\x7e]{5,}", self.data):
            s = m[0].decode()
            if rex.search(s):
                print(f"RVA {self.rva(m.start()):#x} {s[:350]}")

    def data_view(self, start, length):
        if start >= self.base:
            start -= self.base
        off = self.offset(start)
        for n in range(0, length, 8):
            chunk = self.data[off + n:off + n + 8]
            v = int.from_bytes(chunk, "little")
            text = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
            target = self.cstr(v) if self.base <= v < self.base + 0x10000000 else ""
            print(f"{self.base+start+n:016x} {chunk.hex(' '):23s} {v:016x} {text} {target}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("image", choices=BINARIES)
    subs = parser.add_subparsers(dest="action", required=True)
    p = subs.add_parser("dump")
    p.add_argument("start", type=lambda x: int(x, 0))
    p.add_argument("--end", type=lambda x: int(x, 0))
    p = subs.add_parser("refs")
    p.add_argument("target", type=lambda x: int(x, 0))
    p.add_argument("--width", type=lambda x: int(x, 0), default=1)
    p = subs.add_parser("strings")
    p.add_argument("pattern")
    p = subs.add_parser("data")
    p.add_argument("start", type=lambda x: int(x, 0))
    p.add_argument("--length", type=lambda x: int(x, 0), default=128)
    subs.add_parser("info")
    args = parser.parse_args()
    pe = PE(BINARIES[args.image])
    if args.action == "info":
        print(json.dumps({"base": hex(pe.base), "sha256": pe.digest, "sections": pe.sections, "functions": len(pe.funcs)}, indent=2))
    elif args.action == "dump":
        pe.dump(args.start, args.end)
    elif args.action == "refs":
        pe.refs(args.target, args.width)
    elif args.action == "data":
        pe.data_view(args.start, args.length)
    else:
        pe.strings(args.pattern)


if __name__ == "__main__":
    main()
