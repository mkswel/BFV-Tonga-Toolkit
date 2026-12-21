"""Reproducible delta against the exact play-tested V6 binary."""
import hashlib,json,struct,subprocess,sys
from pathlib import Path
OUT=Path(__file__).resolve().parent
V6=OUT.parent/'local-v6'
sys.path.insert(0,str(OUT.parent))
from build_native_candidate import CLANG, LIVE_HASH, Coff, align
from pe_trace import PE,BINARIES

V6_HASH='55831764007e517145c7e94abe2af6cfbdf195643cbbc8c7bb5d5931fe9f3817'
SITE=0x25b197
BEFORE=bytes.fromhex('48 85 c0 74 eb 81 78 08 07 25 57 24')
def build():
    pe=PE(V6/'Tonga.dll')
    meta=json.loads((V6/'manifest.json').read_bytes())
    if pe.digest!=V6_HASH or meta['output_sha256']!=pe.digest:
        raise ValueError('Requires verified V6')
    data=bytearray(pe.data)
    at=pe.offset(SITE)
    if data[at:at+14]!=BEFORE+b'\x75\xe2':
        raise ValueError('Unexpected property reader')
    head=struct.unpack_from('<I',data,60)[0]
    n=len(pe.sections)
    opt=head+24
    tab=opt+struct.unpack_from('<H',data,head+20)[0]
    sa,fa=struct.unpack_from('<II',data,opt+32)
    name,va,sz,raw,rs=pe.sections[-1]
    stats=align(va+sz,16)
    if name!='.tgstate' or stats+16>va+rs or tab+40*(n+1)>pe.sections[0][3]:
        raise ValueError('Incorrect section layout')
    if any(data[raw+stats-va:raw+stats-va+16]):
        raise ValueError('Expected zeroed tail')
    code=align(va+rs,sa)
    obj=OUT/'rules.obj'
    subprocess.run([str(CLANG),'--target=x86_64-pc-windows-msvc','-c',str(OUT/'rules.s'),'-o',str(obj)],check=True)
    coff=Coff(obj)
    sec=next(i for i,v in coff.sections.items() if v['name']=='.text')
    if not any(k=='select_rule' and a==0 and s==sec for k,a,s in coff.symbols.values()):
        raise ValueError('Missing leaf entry')
    payload=bytes(coff.link({sec:code},dict(room_scale=0x7dd5bc,matched=stats,applied=stats+4,
                raw_scale=stats+8,used_scale=stats+12))[sec])
    offset=align(len(data),fa)
    span=align(len(payload),fa)
    data.extend(bytes(offset+span-len(data)))
    data[offset:offset+len(payload)]=payload
    struct.pack_into('<I',data,tab+40*(n-1)+8,stats+16-va)
    struct.pack_into('<8sIIIIIIHHI',data,tab+40*n,b'.tgrules',len(payload),code,span,offset,0,0,0,0,0x60000020)
    struct.pack_into('<H',data,head+6,n+1)
    struct.pack_into('<I',data,opt+4,struct.unpack_from('<I',data,opt+4)[0]+span)
    struct.pack_into('<I',data,opt+56,align(code+len(payload),sa))
    # The MOV and NOPs preserve the flag used by the existing JNE.
    data[at:at+12]=b'\xe8'+struct.pack('<i',code-SITE-5)+bytes.fromhex('48 89 c6 90 90 90 90')
    (OUT/'Tonga.dll').write_bytes(data)
    meta.update(status='V7_BREAKTHROUGH_PENDING_PLAYTEST',parent_sha256=pe.digest,
           output_sha256=hashlib.sha256(data).hexdigest(),rules_site=hex(SITE))
    meta['symbols'].update(select_rule=hex(code),rule_counts=hex(stats))
    (OUT/'manifest.json').write_text(json.dumps(meta,indent=2),encoding='utf8')
    print(meta['output_sha256'],hex(code),hex(stats),len(payload))
if __name__=='__main__':
    build()
