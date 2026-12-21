"""Build the local-profile variant, derived from menu-v5/build_menu.py."""
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys

OUT = Path(__file__).resolve().parent
sys.path.insert(0,str(OUT.parent))
from build_native_candidate import CLANG, DLL_HASH, LIVE_HASH, Coff, align
from pe_trace import PE, BINARIES

# The Tonga property getter already has its own redirection at the entry.
# Only compare the stable bytes after the existing prologue for this getter.
CHECKS = [(0xbc80c0,0xbc825a), (0xbc8860,0xbc90cf), (0xbcba80,0xbcbb3b),
          (0xbce060,0xbce0b7), (0x569f3e,0x569f6d), (0xbcb9d0,0xbcba72)]


def signature(data):
    h=2166136261
    for c in data:
        h=((h^c)*16777619)&0xffffffff
    return h


PROFILE_CHECKS=[(0x9e1710,0x9e1789),(0x9e1620,0x9e1708),(0xabb970,0xabbcb5),(0xabf290,0xabf768),
                (0x9e19e0,0x9e1a6c),(0x9e18e0,0x9e19dd),(0x9e1d40,0x9e1dc3),(0x9e1c40,0x9e1d33)]
def original_path():
    dll = BINARIES['dll']
    for path in (OUT/'original.dll', dll, dll.with_suffix('.dll.bk'), dll.with_suffix('.bk')):
        if path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest()==DLL_HASH:
            return path
    raise ValueError("Missing matching original Tonga.dll or backup")

def build():
    pe = PE(original_path())
    if pe.digest != DLL_HASH:
        raise ValueError('Source version differs from the analyzed build')
    old_site = pe.offset(0x294277)
    expected = bytes.fromhex('90 48 83 c4 28 5b 5e e9 ed 4a 01 00')
    if pe.data[old_site:old_site + len(expected)] != expected:
        raise ValueError('Unexpected hook registration epilogue')
    # The checked-in fingerprints.h is the exact header generated for released V6.
    # Keep its runtime version checks without requiring a private full memory dump.
    roster=(OUT.parent/'menu-v5'/'roster.c').read_text()
    assert roster.count('menu_stats.init=1;')==1
    roster=roster.replace('#include "fingerprints.h"', '#include "fingerprints.h"\n#include "profile.c"')
    roster=roster.replace('menu_stats.init=1;', 'menu_stats.init=1;\n        profile_start();')
    (OUT/'combined.c').write_text(roster,encoding='utf-8')
    obj=OUT/'roster.obj'
    subprocess.run([str(CLANG),'--target=x86_64-pc-windows-msvc','-Oz','-std=c11',
        '-fno-strict-aliasing','-fno-stack-protector','-ffreestanding','-funwind-tables',
        '-fno-vectorize','-fno-slp-vectorize','-fno-addrsig','-Werror','-Wall','-c',str(OUT/'combined.c'),
        '-o',str(obj)],check=True)
    coff=Coff(obj)
    data = bytearray(pe.data)
    header = struct.unpack_from('<I', data, 0x3c)[0]
    opt = header + 24
    nsec = struct.unpack_from('<H', data, header + 6)[0]
    optlen = struct.unpack_from('<H', data, header + 20)[0]
    sectab = opt + optlen
    first_raw = min(s[3] for s in pe.sections)
    if sectab + (nsec + 2) * 40 > first_raw:
        raise ValueError('Insufficient PE header space')
    section_align, file_align = struct.unpack_from('<II', data, opt + 32)
    code_rva = align(max(va + max(vsz, sz) for _, va, vsz, _, sz in pe.sections), section_align)
    layout, cursor = {}, code_rva
    for number, row in coff.sections.items():
        if row['name'] in ('.text', '.rdata', '.xdata', '.pdata'):
            cursor = align(cursor, 16)
            layout[number] = cursor
            cursor += len(row['data'])
    old_pdata, old_pdata_size = struct.unpack_from('<II', data, opt + 112 + 3 * 8)
    merged_rva = align(cursor, 16)
    code_size = merged_rva + old_pdata_size + sum(len(row['data']) for row in coff.sections.values() if row['name'] == '.pdata') - code_rva
    state_rva = align(code_rva + code_size, section_align)
    for number, row in coff.sections.items():
        if row['name'] == '.data':
            layout[number] = state_rva
    imports={'__imp_'+v.split('!')[-1]:a-pe.base for a,v in pe.imports.items()}
    linked = coff.link(layout, {**imports,'current_talent_item':0x7eb1d8,'reset_return':0x2955e2,
        'register_hook':0x2a8e10, 'enable_hooks':0x2a8d70, 'resolve_original':0x2a8f80})
    code, state = bytearray(code_size), b''
    new_pdata = b''
    for number, chunk in linked.items():
        if coff.sections[number]['name'] == '.data':
            state = bytes(chunk)
        else:
            at = layout[number] - code_rva
            code[at:at+len(chunk)] = chunk
            if coff.sections[number]['name'] == '.pdata':
                new_pdata = bytes(chunk)
    if not new_pdata or len(new_pdata) % 12:
        raise ValueError('Missing menu unwind information')
    table = pe.data[pe.offset(old_pdata):pe.offset(old_pdata) + old_pdata_size] + new_pdata
    records = sorted(struct.iter_unpack('<III', table))
    if any(a[1] > b[0] for a, b in zip(records, records[1:])):
        raise ValueError('Overlapping unwind entries')
    table = b''.join(struct.pack('<III', *r) for r in records)
    code[merged_rva-code_rva:merged_rva-code_rva+len(table)] = table
    symbols = {name: layout[section] + value for name, value, section in coff.symbols.values() if section in layout}
    jump = b'\xe9' + struct.pack('<i', symbols['init_body'] - (0x294277 + 5))
    data[old_site:old_site+5] = jump

    for i, (name, rva, payload, flags) in enumerate([
        (b'.tgfix', code_rva, code, 0x60000020),
        (b'.tgstate', state_rva, state, 0xc0000040),
    ]):
        raw = align(len(data), file_align)
        rawsize = align(len(payload), file_align)
        data.extend(b'\0' * (raw + rawsize - len(data)))
        data[raw:raw+len(payload)] = payload
        struct.pack_into('<8sIIIIIIHHI', data, sectab+(nsec+i)*40,
            name, len(payload), rva, rawsize, raw, 0, 0, 0, 0, flags)
    struct.pack_into('<H', data, header+6, nsec+2)
    struct.pack_into('<I', data, opt+4, struct.unpack_from('<I', data, opt+4)[0] + align(len(code), file_align))
    struct.pack_into('<I', data, opt+8, struct.unpack_from('<I', data, opt+8)[0] + align(len(state), file_align))
    struct.pack_into('<I', data, opt+56, align(state_rva+len(state), section_align))
    struct.pack_into('<I', data, opt+64, 0)  # PE checksum is not required for this user DLL.
    struct.pack_into('<II', data, opt+112+3*8, merged_rva, len(table))
    # Modifying the binary invalidates its old Authenticode signature.
    # The original certificate bytes remain inert in the overlay.
    struct.pack_into('<II', data, opt+112+4*8, 0, 0)
    destination = OUT/'Tonga.dll'
    destination.write_bytes(data)
    manifest=dict(status='LOCAL_PROFILE_V6_IN_GAME_CHECK_REQUIRED',
        output_sha256=hashlib.sha256(data).hexdigest(),source_sha256=pe.digest,
        runtime_evidence_sha256=LIVE_HASH, patch_site_rva=hex(0x294277),
        code_rva=hex(code_rva), state_rva=hex(state_rva),
        symbols={k:hex(v) for k,v in symbols.items() if k in
                 ('init_body','roster_receive','menu_start','menu_stats','menu_frame','profile_stats','profile_change','profile_rebuild','profile_talent','profile_body','profile_set')},
        native_callbacks=['ClientBFUIOfferFilterEntity.ReceiveOffers','Inventory field update','Roster rebuild','Specialization refresh','Character selection','Appearance set'],
        profile_ranges=PROFILE_CHECKS,signature_ranges=CHECKS,unwind_records=len(new_pdata)//12)
    (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print(manifest['output_sha256'],manifest['symbols'],manifest['unwind_records'])


if __name__=='__main__':
    build()
