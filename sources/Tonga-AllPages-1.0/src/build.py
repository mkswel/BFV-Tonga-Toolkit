"""Build only an unsigned new copy of the supported, user-supplied launcher."""
import ctypes, struct, hashlib, subprocess, sys, os
from pathlib import Path
root=Path(__file__).resolve().parents[1]
src=root/'src'
work=root/'work'
work.mkdir(exist_ok=True)
out=root/'release'
out.mkdir(exist_ok=True)
original=Path(os.environ.get('TONGA_ORIGINAL_LAUNCHER', root/'inputs'/'TongaLauncher.exe'))
expected='09bea5a42bd9fda84d679d144942b05a3ad4a9b33745450daa3c60a9d326232f'
def check(cond,msg):
    if not cond: raise ValueError(msg)
def align(x,a): return (x+a-1)&-a
def get(data,at,f='I'):return struct.unpack_from('<'+f,data,at)[0]
def put(data,at,*numbers):struct.pack_into('<'+'I'*len(numbers),data,at,*numbers)
def sha(data):return hashlib.sha256(data).hexdigest()
def sections(data):
    pe=get(data,60)
    header=pe+24+get(data,pe+20,'H')
    for i in range(get(data,pe+6,'H')):
        n,size,rva,raw,off=struct.unpack_from('<8s4I',data,header+40*i)
        yield n.rstrip(b'\0').decode(),size,rva,raw,off
def checksum(data):
    prev,cur=ctypes.c_ulong(),ctypes.c_ulong()
    check(ctypes.windll.imagehlp.CheckSumMappedFile((ctypes.c_char*len(data)).from_buffer(data),
            len(data),ctypes.byref(prev),ctypes.byref(cur)),'PE checksum')
    return cur.value
def build():
    data=bytearray(original.read_bytes())
    check(sha(data)==expected,'Unsupported source. Expected official BFV beta 1.0.0')
    obj=work/'pages.obj'
    mod=work/'pages.bin'
    subprocess.run(['clang','--target=x86_64-pc-windows-msvc','-std=c11','-Oz','-Wall','-Werror','-ffreestanding','-funwind-tables','-c',src/'pages.c','-o',obj],check=True)
    subprocess.run(['lld-link','/nologo','/nodefaultlib','/machine:x64','/entry:all_pages','/subsystem:console','/out:'+str(mod),'/fixed','/timestamp:0',obj],check=True)
    code=mod.read_bytes()
    pe=get(data,60)
    oh=pe+24
    ch=get(code,60)+24
    check(get(code,ch+16)==0x1000 and get(code,ch+124)==0 and get(code,ch+152)==0,'unexpected module layout')
    check(oh==0x168 and get(data,oh+56)==0x1a62000,'unexpected image layout')
    cut=get(data,oh+144)
    check(cut==27610112 and cut+get(data,oh+148)==len(data),'signature span')
    del data[cut:]
    put(data,oh+144,0,0)
    put(data,oh+64,0)
    delta=0x1a61000
    # Preserve launcher unwind info and append relocated records for the additional functions.
    extra=bytearray()
    pdata=b''
    for name,sz,va,raw,off in sections(code):
        check(name in ('.text','.rdata','.pdata') and raw>=sz,'unsupported section')
        piece=code[off:off+sz]
        if name=='.pdata':
            pdata=b''.join(struct.pack('<III',a+delta,b+delta,c+delta) for a,b,c in struct.iter_unpack('<III',piece))
        check(va>=0x1000+len(extra),'section overlap')
        extra.extend(bytes(va-0x1000-len(extra)))
        extra.extend(piece)
    check(pdata and len(pdata)<=0x30400-0x30384,'unwind record capacity')
    check(get(data,oh+136)==0x1a1c000 and get(data,oh+140)==0x30384,'unexpected exception table')
    tail=0x1a11400+0x30384
    check(not any(data[tail:tail+len(pdata)]),'unwind padding check')
    data[tail:tail+len(pdata)]=pdata
    put(data,oh+140,0x30384+len(pdata))
    hdr=oh+240
    put(data,hdr+40*3+8,0x30384+len(pdata))
    new=hdr+40*7
    check(not any(data[new:new+40]),'section table capacity')
    length=align(len(extra),512)
    struct.pack_into('<8sIIIIIIHHI',data,new,b'.pages',len(extra),0x1a62000,length,cut,0,0,0,0,0x60000020)
    struct.pack_into('<H',data,pe+6,8)
    put(data,oh+4,get(data,oh+4)+length)
    put(data,oh+56,0x1a62000+align(len(extra),4096))
    data.extend(extra.ljust(length,b'\0'))
    def replace(at,old,new):
        check(data[at:at+len(old)]==old and len(new)<=len(old),'wrong site '+hex(at))
        data[at:at+len(old)]=new.ljust(len(old),b'\0')
    replace(0x1dc187,bytes.fromhex('e854ce0000'),b'\xe8'+struct.pack('<i',0x1a62000-0x1dcd8c))
    replace(0xb4c128,b'{"servers":[]}\0',b'{"data":[]}\0')
    replace(0x500514,'服务器浏览器\0'.encode(),'全页服务器\0'.encode())
    replace(0x50516c,b'SERVER BROWSER\0',b'ALL SERVERS\0')
    put(data,oh+64,checksum(data))
    check(checksum(data)==get(data,oh+64),'checksum mismatch')
    dest=out/'TongaLauncher.exe'
    check(dest.resolve()!=original.resolve(),'never replace original')
    if dest.exists() and sha(dest.read_bytes())!=sha(data):
        raise FileExistsError('Different launcher already in release directory')
    if not dest.exists():
        with dest.open('xb') as fw:fw.write(data)
    check(sha(dest.read_bytes())==sha(data) and sha(original.read_bytes())==expected,'integrity')
    print('OK',dest,sha(data),len(pdata)//12,'new unwind records')
if __name__=='__main__':
    if len(sys.argv)>1:original=Path(sys.argv[1])
    build()
