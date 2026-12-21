"""Shared build helpers retained from the original repair workspace."""
import os
import shutil
import struct
from pathlib import Path

DLL_HASH = 'c6bd9a7ea94fb8bfa1c7dfbb52257fb95c7aa5977c4d4a469b6c648e64444164'
LIVE_HASH = 'b4a6df1eded0cf5b4c0aecbabdc69586fc916919c470251c41e08c404593bae8'
CLANG = Path(os.environ.get('TONGA_CLANG') or shutil.which('clang') or 'clang')

def align(n, step):
    return (n + step - 1) & -step

class Coff:
    """AMD64 COFF reader with the relocation types used by these patches."""
    def __init__(self, path):
        self.data = Path(path).read_bytes()
        machine, count, _, symoff, syms, opt, _ = struct.unpack_from('<HHIIIHH', self.data)
        if machine != 0x8664 or opt:
            raise ValueError('Expected an AMD64 COFF object')
        strings = symoff + syms * 18
        self.symbols = {}
        i = 0
        while i < syms:
            at = symoff + i * 18
            raw, value, section, _, _, aux = struct.unpack_from('<8sIhHBB', self.data, at)
            if raw[:4] == b'\0' * 4:
                pos = strings + struct.unpack_from('<I', raw, 4)[0]
                name = self.data[pos:self.data.index(b'\0', pos)].decode()
            else:
                name = raw.rstrip(b'\0').decode()
            self.symbols[i] = (name, value, section)
            i += 1 + aux
        self.sections = {}
        for i in range(count):
            at = 20 + i * 40
            raw, _, _, size, ptr, rel, _, nr, _, _ = struct.unpack_from('<8sIIIIIIHHI', self.data, at)
            name = raw.rstrip(b'\0').decode()
            self.sections[i + 1] = dict(name=name, data=self.data[ptr:ptr + size],
                relocations=[struct.unpack_from('<IIH', self.data, rel + j * 10) for j in range(nr)])

    def link(self, layout, externals):
        result = {}
        for section, row in self.sections.items():
            if section not in layout:
                if row['data'] and row['name'] not in ('.drectve', '.llvm_addrsig'):
                    raise ValueError(f'Unplaced COFF section {row["name"]}')
                continue
            base = layout[section]
            data = bytearray(row['data'])
            for offset, symbol_index, kind in row['relocations']:
                name, value, target_section = self.symbols[symbol_index]
                target = layout[target_section] + value if target_section > 0 else externals[name]
                if kind == 3:
                    value = target + struct.unpack_from('<I', data, offset)[0]
                    struct.pack_into('<I', data, offset, value)
                elif kind == 4:
                    value = target + struct.unpack_from('<i', data, offset)[0] - (base + offset + 4)
                    struct.pack_into('<i', data, offset, value)
                else:
                    raise ValueError(f'Unsupported relocation {kind:#x}')
            result[section] = data
        return result
