"""Build local host administration fixes over verified V8."""
import hashlib,json,struct,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'_build'
PREV=ROOT/'inputs'
sys.path.insert(0,str(ROOT.parent/'Tonga-Rules-V8'/'native-repair'))
from build_native_candidate import CLANG,LIVE_HASH,Coff,align
from pe_trace import PE,BINARIES
V8_HASH='157c2f2796cd4b0fa95f446dd26fbd7fb63e05385ebd88802d497cb7f5503eea'
CALLS={0x11519:('admin_request',0x274580),0x263b49:('admin_update',0x90c533),
       0x25fa71:('admin_team',0x2675a0)}
def build():
    pe=PE(PREV/'Tonga.dll')
    meta={'symbols':{
        "menu_frame": "0x88f000",
        "init_body": "0x88f006",
        "menu_start": "0x88fce9",
        "roster_receive": "0x88f018",
        "menu_stats": "0x8d2000",
        "profile_change": "0x88f36c",
        "profile_stats": "0x8d2060",
        "profile_body": "0x88f5a8",
        "profile_set": "0x88f642",
        "profile_talent": "0x88f7d0",
        "profile_rebuild": "0x88f9b5",
        "select_rule": "0x90b000",
        "rule_counts": "0x90a4d0",
        "room_command": "0x90c000",
        "room": "0x90a4e0",
        "room_load": "0x90c27a",
        "room_start": "0x90c316",
        "apply": "0x90c338",
        "room_update": "0x90c533"
}}
    if pe.digest!=V8_HASH or (BINARIES['game-live'].exists() and PE(BINARIES['game-live']).digest!=LIVE_HASH):
        raise ValueError('V8 or game snapshot mismatch')
    OUT.mkdir(exist_ok=False)
    obj=OUT/'admin.obj'
    subprocess.run([str(CLANG),'--target=x86_64-pc-windows-msvc','-Oz','-std=c11',
        '-fno-strict-aliasing','-fno-stack-protector','-ffreestanding','-funwind-tables',
        '-fno-vectorize','-fno-slp-vectorize','-fno-jump-tables','-fno-addrsig','-Werror','-Wall',
        '-c',str(ROOT/'admin.c'),'-o',str(obj)],check=True)
    coff=Coff(obj)
    data=bytearray(pe.data)
    h=struct.unpack_from('<I',data,60)[0]
    opt=h+24
    n=len(pe.sections)
    table=opt+struct.unpack_from('<H',data,h+20)[0]
    sa,fa=struct.unpack_from('<II',data,opt+32)
    if table+40*(n+1)>pe.sections[0][3]:raise ValueError('No room for section')
    end=pe.sections[-1]
    start=align(end[1]+max(end[2],end[4]),sa)
    code=start
    sections={name:(i,v,size,r,s) for i,(name,v,size,r,s) in enumerate(pe.sections)}
    si,vs,ss,rs,sz=sections['.tgstate']
    fi,vf,fs,rf,fz=sections['.tgfix']
    exc=opt+112+24
    pd,ps=struct.unpack_from('<II',data,exc)
    if pd+ps!=vf+fs:raise ValueError('Old exception table has moved')
    cursors={'.pdata':pd+ps,'.data':align(vs+ss,16)}
    layout={}
    for i,row in coff.sections.items():
        k=row['name']
        if k in cursors:
            layout[i]=cursors[k]
            cursors[k]+=len(row['data'])
        elif k in ('.text','.rdata','.xdata'):
            code=align(code,16)
            layout[i]=code
            code+=len(row['data'])
    if cursors['.pdata']>vf+fz or cursors['.data']>vs+sz:raise ValueError('V8 tail too small')
    linked=coff.link(layout,dict(local_server=0x7eadc8,root=0x7e9670,bot_first=0x7eb990,
        bot_end=0x7eb998,bot_manager=0x7eb9e0,v8_update=0x90c533,enqueue=0x274580,
        drain=0x25f920,set_team=0x2675a0,squad=0x2964f0))
    raw=align(len(data),fa)
    length=align(code-start,fa)
    data.extend(bytes(raw+length-len(data)))
    for i,chunk in linked.items():
        va=layout[i]
        off=raw+va-start if va>=start else pe.offset(va)
        if any(data[off:off+len(chunk)]):raise ValueError('Expected zero padding')
        data[off:off+len(chunk)]=chunk
    struct.pack_into('<I',data,table+fi*40+8,cursors['.pdata']-vf)
    struct.pack_into('<I',data,table+si*40+8,cursors['.data']-vs)
    struct.pack_into('<I',data,exc+4,cursors['.pdata']-pd)
    struct.pack_into('<8sIIIIIIHHI',data,table+n*40,b'.tgadmin',code-start,start,length,raw,0,0,0,0,0x60000020)
    struct.pack_into('<H',data,h+6,n+1)
    struct.pack_into('<I',data,opt+4,struct.unpack_from('<I',data,opt+4)[0]+length)
    struct.pack_into('<I',data,opt+56,align(code,sa))
    symbols={k:layout[i]+v for k,v,i in coff.symbols.values() if i in layout and k in
            ('admin','admin_request','admin_team','connection','admin_update')}
    def edit(at,old,new):
        p=pe.offset(at)
        if data[p:p+len(old)]!=old or len(new)!=len(old):raise ValueError(hex(at))
        data[p:p+len(old)]=new
    for at,(name,old) in CALLS.items():
        edit(at,b'\xe8'+struct.pack('<i',old-at-5),b'\xe8'+struct.pack('<i',symbols[name]-at-5))
    site=0x28ea2b
    # Existing no-match branch jumps to native string cleanup.
    if pe.data[pe.offset(0x28e9fb):pe.offset(0x28e9fb)+5]!=b'\xe9'+struct.pack('<i',0x28efd4-0x28ea00):raise ValueError('cleanup changed')
    edit(site,bytes.fromhex('48b810998b41010000004889f94889daffd0'),
         bytes.fromhex('4889f94889dae8')+struct.pack('<i',symbols['connection']-site-11)
         +bytes.fromhex('4885c074')+struct.pack('b',0x28e9fb-site-16)+b'\x90\x90')
    dest=OUT/'Tonga.dll'
    dest.write_bytes(data)
    patched=PE(dest)
    records=list(struct.iter_unpack('<III',data[pe.offset(pd):pe.offset(pd)+cursors['.pdata']-pd]))
    if records!=sorted(records) or any(a[1]>b[0] for a,b in zip(records,records[1:])):
        raise ValueError('Unordered unwind table')
    if patched.imports!=pe.imports:raise ValueError('Import table changed')
    meta.update(status='V9_ADMIN_PENDING_PLAYTEST',parent_sha256=V8_HASH,
                output_sha256=patched.digest,image_size=align(code,sa),
                admin_edits=[hex(x) for x in [*CALLS,site]],admin_unwind_records=len(records)-len(pe.funcs))
    meta['symbols'].update({k:hex(v) for k,v in symbols.items()})
    (OUT/'manifest.json').write_text(json.dumps(meta,indent=2),encoding='utf8')
    if patched.digest!='b0b155e1554cab009686973aea4d479a4bf5e4b1a21aabb69d99aa421f935dc8':
        raise ValueError('V9 hash mismatch')
    print(patched.digest)
if __name__=='__main__':build()
