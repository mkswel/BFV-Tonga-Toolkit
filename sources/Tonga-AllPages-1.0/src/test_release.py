"""Run the built launcher's directory call under x64 emulation. No game, account or live launcher needed."""
from build import *
import json, urllib.request
sys.path.insert(0,str(work/'testlib'))
import unicorn as uc
from unicorn.x86_const import *
binary=bytearray((out/'TongaLauncher.exe').read_bytes())
check(get(binary,0x168+64)==checksum(binary),'bad checksum')
base=0x7ff600000000
stack=0x24000000
heap=0x30000000
path0='/v2/games/bfv/servers?page=1&pageSize=100'
def run(pages):
    em=uc.Uc(uc.UC_ARCH_X86,uc.UC_MODE_64)
    em.mem_map(base,0x1a70000)
    for name,n,rva,sz,off in sections(binary):
        if name in ('.text','.pages','.rdata'):em.mem_write(base+rva,bytes(binary[off:off+sz]))
    em.mem_map(stack,0x20000)
    em.mem_map(heap,0x1000000)
    cursor=heap
    def alloc(n):
        nonlocal cursor
        a=cursor
        cursor+=align(n,32)
        assert cursor<heap+0x1000000
        return a
    def word(a,n):em.mem_write(a,struct.pack('<Q',n))
    def read(a):return struct.unpack('<Q',em.mem_read(a,8))[0]
    def string(a,data):
        p=a if len(data)<16 else alloc(len(data)+1)
        if len(data)+1>=4096:
            block=alloc(len(data)+40)
            p=block+32
            word(p-8,block)
        if p!=a:word(a,p)
        word(a+16,len(data));word(a+24,max(15,len(data)))
        em.mem_write(p,data+b'\0')
    def show(a):return bytes(em.mem_read(read(a) if read(a+24)>15 else a,read(a+16)))
    sp=stack+0x1a000
    em.reg_write(UC_X86_REG_RSP,sp)
    args=[UC_X86_REG_RCX,UC_X86_REG_RDX,UC_X86_REG_R8,UC_X86_REG_R9]
    params=[base+0x1a12a40,sp+0x100,sp+0x2b0,sp+0x2d0]
    for reg,v in zip(args,params):em.reg_write(reg,v)
    # Start before the original URL builder. Emulate the BFV launcher's product selection.
    product=alloc(32)
    word(base+0xc9c058,product)
    word(product,product+16);word(product+8,5);em.mem_write(product+16,b'tonga\0')
    em.reg_write(UC_X86_REG_R15,0)
    visited=[];clean=[];inst=[]
    def native(cpu,addr,size,opaque):
        offset=addr-base
        x,y,z,w=[cpu.reg_read(k) for k in args]
        s=cpu.reg_read(UC_X86_REG_RSP)
        assert s%16==8 and s>stack+4096
        ret=cpu.reg_read(UC_X86_REG_RAX)
        if offset==0x1e9be0:
            assert x==params[0] and read(w+56)==0
            page=len(visited)+1
            assert show(z).decode()==path0.replace('page=1&','page=%d&'%page)
            visited.append(page)
            body=pages[page-1]
            reply=alloc(0x1d8) if body!=None else 0
            word(y,reply)
            if reply:
                word(reply+32,200 if body!=b'error' else 503)
                string(reply+0xc8,body)
            inst.append((y,reply))
            ret=y
        elif offset==0x48a724:ret=alloc(x)
        elif offset==0x4ee6b0:
            em.mem_write(x,bytes(em.mem_read(y,z)));ret=x
        elif offset==0x48a2e0:
            pass
        elif offset==0x48a1c0 and (not visited or (x!=inst[-1][1] and y<0x200000)):
            pass
        else:clean.append((offset,x))
        cpu.reg_write(UC_X86_REG_RAX,ret)
        cpu.reg_write(UC_X86_REG_RIP,read(s))
        cpu.reg_write(UC_X86_REG_RSP,s+8)
    for fn in [0x1e9be0,0x48a724,0x48a1c0,0x4ee6b0,0x48a2e0,0x1912b0,0x1bdc90,0x1bea90]:
        em.hook_add(uc.UC_HOOK_CODE,native,None,base+fn,base+fn)
    try:
        em.emu_start(base+0x1dcd02,base+0x1dcd8c,timeout=15000000,count=150000000)
    except Exception:
        print('RVA',hex(em.reg_read(UC_X86_REG_RIP)-base))
        raise
    assert em.reg_read(UC_X86_REG_RIP)==base+0x1dcd8c and em.reg_read(UC_X86_REG_RSP)==sp
    assert em.reg_read(UC_X86_REG_RAX)==params[1] and len(visited)==len(pages)
    for ptr,resp in inst[1:]:
        assert clean.pop(0)==(0x1912b0,ptr+40) and clean.pop(0)==(0x1bdc90,ptr+24)
        if resp:assert clean.pop(0)==(0x1bea90,resp) and clean.pop(0)==(0x48a1c0,resp)
    if read(params[1])==0:return []
    assert len(clean)==1 and clean[0][0]==0x48a1c0
    return json.loads(show(read(params[1])+0xc8))['data']
def payload(n,ids,more):
    return json.dumps(dict(data=[dict(id=i,name='引号" },\\"{, [\n'+str(i),player=[{},False,None,1e-6])for i in ids],pagination=dict(page=n,hasNext=more)),ensure_ascii=False).encode()
def ids(*a):return [r['id'] for r in run(a)]
first=payload(1,[12,13],True)
assert ids(payload(1,[],False))==[]
assert ids(payload(1,[7],False))==[7]
assert ids(first,payload(2,[13,87],True),payload(3,[111],False))==[12,13,87,111]
assert ids(first,payload(2,[78],True),None)==[12,13,78]
for invalid in (b'error',b'{invalid',b'{}',b'[]',None,payload(3,[5],False),payload(2,[8,-1],False)):
    assert ids(first,invalid)==[12,13]
assert ids(None)==[] and ids(b'error')==[]
assert ids(*(payload(n,[n],True)for n in range(1,13)))==list(range(1,13))
print('PASS x64 release: 14 scenarios including duplicates, failed pages, escaping, bounds, and resource cleanup')
if '--live' in sys.argv:
    data=[];expected={}
    for n in range(1,13):
        path=path0.replace('page=1&','page=%d&'%n)
        req=urllib.request.Request('https://api.marne.io'+path,headers={'User-Agent':'TongaRoomHelper/1.0 (Windows)','Accept':'application/json','Cache-Control':'no-cache'})
        with urllib.request.urlopen(req,timeout=10) as r:data.append(r.read())
        d=json.loads(data[-1])
        for row in d['data']:
            expected.setdefault(row['id'],row)
        print('Page',n,len(d['data']),d['pagination']['total'])
        if not d['pagination']['hasNext']:break
    rows=run(data)
    assert rows==list(expected.values())
    print('PASS live API replay: all fields of',len(rows),'unique rooms.')
