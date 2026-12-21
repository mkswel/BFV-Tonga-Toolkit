"""Append a build-specific host rule handler to the verified V7 image."""
import hashlib,json,struct,subprocess,sys
from pathlib import Path
OUT=Path(__file__).resolve().parent
PREV=OUT.parent/'rules-v7'
sys.path.insert(0,str(OUT.parent))
from build_native_candidate import CLANG,LIVE_HASH,Coff,align
from pe_trace import PE,BINARIES
V7_HASH='e4419a0cbd65025903438519caaa72288d568eed70ed374f07d1d4937efb846c'
CALLS={0x26f319:('room_load',0x2865f0),0x273974:('room_load',0x2865f0),
       0x262caa:('room_start',0x232f10),0x263b49:('room_update',0x2cd360)}
SETTERS=(0x286a1f,0x28be5a)
def build():
    pe=PE(PREV/'Tonga.dll')
    meta=json.loads((PREV/'manifest.json').read_bytes())
    if pe.digest!=V7_HASH or meta['output_sha256']!=V7_HASH:
        raise ValueError('V7 mismatch')
    obj=OUT/'room.obj'
    subprocess.run([str(CLANG),'--target=x86_64-pc-windows-msvc','-Oz','-std=c11',
        '-fno-strict-aliasing','-fno-stack-protector','-ffreestanding','-funwind-tables',
        '-fno-vectorize','-fno-slp-vectorize','-fno-jump-tables','-fno-addrsig','-Werror','-Wall',
        '-c',str(OUT/'room.c'),'-o',str(obj)],check=True)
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
    if cursors['.pdata']>vf+fz or cursors['.data']>vs+sz:raise ValueError('V7 tail too small')
    linked=coff.link(layout,dict(timer_scale=0x7dd5b8,ticket_scale=0x7dd5bc,local_server=0x7eadc8,
           load_settings=0x2865f0,server_init=0x232f10,server_step=0x2cd360))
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
    struct.pack_into('<8sIIIIIIHHI',data,table+n*40,b'.tgroom',code-start,start,length,raw,0,0,0,0,0x60000020)
    struct.pack_into('<H',data,h+6,n+1)
    struct.pack_into('<I',data,opt+4,struct.unpack_from('<I',data,opt+4)[0]+length)
    struct.pack_into('<I',data,opt+56,align(code,sa))
    symbols={k:layout[i]+v for k,v,i in coff.symbols.values() if i in layout and k in
            ('room','room_command','room_load','room_start','room_update','apply')}
    def edit(at,old,new):
        p=pe.offset(at)
        if data[p:p+len(old)]!=old or len(new)!=len(old):raise ValueError(hex(at))
        data[p:p+len(old)]=new
    for at,(name,old) in CALLS.items():
        edit(at,b'\xe8'+struct.pack('<i',old-at-5),b'\xe8'+struct.pack('<i',symbols[name]-at-5))
    for at in SETTERS:
        edit(at,b'\x48\xb8'+struct.pack('<Q',0x14058e910),
             b'\x48\x8d\x05'+struct.pack('<i',symbols['room_command']-at-7)+b'\x90'*3)
    dest=OUT/'Tonga.dll'
    dest.write_bytes(data)
    patched=PE(dest)
    records=list(struct.iter_unpack('<III',data[pe.offset(pd):pe.offset(pd)+cursors['.pdata']-pd]))
    if records!=sorted(records) or any(a[1]>b[0] for a,b in zip(records,records[1:])):
        raise ValueError('Unordered unwind table')
    if patched.imports!=pe.imports:raise ValueError('Import table changed')
    meta.update(status='V8_HOST_RULES_PENDING_PLAYTEST',parent_sha256=V7_HASH,
                output_sha256=patched.digest,image_size=align(code,sa),
                room_edits=[hex(x) for x in [*CALLS,*SETTERS]],unwind_records=len(records)-len(pe.funcs))
    meta['symbols'].update({k:hex(v) for k,v in symbols.items()})
    (OUT/'manifest.json').write_text(json.dumps(meta,indent=2),encoding='utf8')
    print(patched.digest,symbols,meta['unwind_records'])
if __name__=='__main__':build()
