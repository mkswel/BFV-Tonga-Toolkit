import unittest,sys,struct,json
from pathlib import Path
from build_admin import PE,OUT,PREV,V8_HASH,CALLS
from unicorn import Uc,UC_ARCH_X86,UC_MODE_64,UC_HOOK_CODE
from unicorn.x86_const import *
D=0x1a0000000
P=0x170000
M=0x180000
W=0x190000
R=0x144769960
T=0x14422cb00
S=0x1f0008
END=0x111000
NET=0x1418b9910
NAME=0x155000
SLOT=0x154000
OWNER=0x130000
RECORD=0x120000
class Admin(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pe=PE(OUT/'Tonga.dll')
        cls.meta=json.loads((OUT/'manifest.json').read_bytes())
        cls.sym={k:D+int(v,16) for k,v in cls.meta['symbols'].items()}
    def put(self,a,v,n=8):self.u.mem_write(a,v.to_bytes(n,'little'))
    def get(self,a,n=8):return int.from_bytes(self.u.mem_read(a,n),'little')
    def setUp(self):
        u=self.u=Uc(UC_ARCH_X86,UC_MODE_64)
        u.mem_map(D,0xa00000)
        for name,va,vs,raw,size in self.pe.sections:
            u.mem_write(D+va,self.pe.data[raw:raw+size])
        # Restore the absolute jump-table entries used by the original command parser.
        for a,b in [(0x6c7c10,0x6c7dc0),(0x6c6dd0,0x6c6e30),(0x690330+0x9c4*8,0x690330+0x9d8*8),(0x690330+0xfb8*8,0x690330+0xfb9*8)]:
            for va in range(a,b,8):
                value=self.get(D+va)
                if self.pe.base<=value<self.pe.base+0x540000:self.put(D+va,value-self.pe.base+D)
        u.mem_map(0x100000,0x100000)
        for a in [R,T,NET,0x14184ddf0]:u.mem_map(a&~4095,4096)
        self.put(R,W);self.put(W+0x60,M);self.put(W+0x68,0x192000)
        self.put(D+0x7eadc8,W);self.put(D+0x7eb9e0,M)
        self.put(D+0x7eb990,RECORD);self.put(D+0x7eb998,RECORD+40)
        self.put(RECORD,P);self.put(P+0x1d60,17,4)
        self.put(P+0x1c48,1,4);self.put(T,0x100,4)
        self.put(M+0x2b0,SLOT);self.put(M+0x2b8,SLOT+8);self.put(SLOT,P)
        self.put(D+0x7e9670,0x160000);self.put(0x160058,OWNER)
        self.put(OWNER+0x2e0,0x131000);self.put(0x131000,OWNER+0x2e0)
        self.put(OWNER+0x2e8,0x132000);self.put(OWNER+0x2f0,8)
        self.put(P+24,NAME);u.mem_write(NAME,b'TestPlayer\0')
        self.put(S+0x18,0xf)
        self.log=[];self.conn=0;self.heap=0x140000;self.fail=False
        self.stats=self.sym['admin']
        self.put(W+0x28,0x191000);self.put(0x191000,73,4)
        u.hook_add(UC_HOOK_CODE,self.hook)
    def hook(self,u,pc,size,arg):
        def reg(r):return u.reg_read(r)
        cx,dx,sp=map(reg,(UC_X86_REG_RCX,UC_X86_REG_RDX,UC_X86_REG_RSP))
        result=0
        if pc==NET:result=self.conn
        elif pc==D+0x90c533:result=0x1234
        elif pc==D+0x2cd850:result=M
        elif pc==D+0x2ce270:
            self.assertEqual((cx,dx),(M,RECORD))
            self.put(D+0x7eb998,RECORD)
        elif pc==D+0x541a10:
            result=self.heap;self.heap+=0x100
        elif pc in (D+0x542816,D+0x54281c,D+0x5419a0,D+0x290a80,0x14184ddf0):pass
        elif pc==D+0x1b9a0:
            self.put(cx,1,1);self.put(cx+8,0x110100);result=cx
        elif pc==D+0x9c4e0:result=0x110200
        elif pc==D+0xfba50:result=0x110300
        elif pc==D+0x368a0:
            u.mem_write(dx,b'switchteam\0');self.put(dx+16,10);self.put(dx+24,15)
        elif pc in (D+0x56770,D+0xfb990,D+0x12ae0):pass
        elif pc==D+0xaba0:
            self.assertEqual(bytes(u.mem_read(reg(UC_X86_REG_R8),9)),b'm_Player\0')
            u.mem_write(dx,b'TestPlayer\0');self.put(dx+16,10);self.put(dx+24,15)
        elif pc==D+0xad40:
            text=bytes(u.mem_read(dx,16)).split(b'\0')[0]
            self.u.mem_write(cx,text+b'\0');self.put(cx+16,len(text));self.put(cx+24,15);result=cx
        elif pc==D+0x543eff:result=10
        elif pc==D+0x543eab:result=int(bytes(u.mem_read(cx,10))!=bytes(u.mem_read(dx,10)))
        elif pc==D+0x543f05:result=int(bytes(u.mem_read(cx,11))!=bytes(u.mem_read(dx,11)))
        elif pc==D+0x2675a0:
            self.assertEqual(cx,P)
            if not self.fail:self.put(P+0x1c48,dx,4)
        elif pc==D+0x2964f0:self.assertEqual(cx,P)
        else:return
        self.log.append(pc)
        u.reg_write(UC_X86_REG_RAX,result)
        u.reg_write(UC_X86_REG_RIP,self.get(sp));u.reg_write(UC_X86_REG_RSP,sp+8)
    def run_at(self,start,end,sp=S,cx=0,dx=0):
        u=self.u
        self.put(sp,END)
        for reg,value in [(UC_X86_REG_RSP,sp),(UC_X86_REG_RCX,cx),(UC_X86_REG_RDX,dx),(UC_X86_REG_R8,0x110000)]:
            u.reg_write(reg,value)
        self.put(0x110018,15)
        u.emu_start(start,end,count=30000)
        self.assertEqual(u.reg_read(UC_X86_REG_RIP),end)
    def kick(self,stop=END):self.run_at(D+0x28e970,stop,S,0,NAME)
    def tick(self):
        self.run_at(D+0x263b49,D+0x263b4e,S-8)
        self.assertEqual(self.u.reg_read(UC_X86_REG_RAX),0x1234)
    def submit(self):
        self.run_at(D+0x11519,D+0x1151e,S-8,OWNER,NAME)
    def test_null_bot(self):
        self.kick();self.assertEqual(self.get(RECORD+36,1),0)
        self.tick();self.assertEqual(self.get(RECORD+36,1),1)
        self.run_at(D+0x2cd360,END)
        self.assertEqual(self.log.count(D+0x2ce270),1)
    def test_real(self):
        self.conn=0x171000;self.kick(D+0x28ea40)
        self.assertEqual(self.u.reg_read(UC_X86_REG_RBX),self.conn)
        self.tick();self.assertEqual(self.get(RECORD+36,1),0)
    def test_nonbot_null(self):
        self.put(RECORD,P+8);self.kick();self.tick();self.assertEqual(self.get(RECORD+36,1),0)
    def test_stale(self):
        self.kick();self.put(P+0x1d60,18,4);self.tick();self.assertEqual(self.get(RECORD+36,1),0)
    def test_host_change(self):
        self.kick();self.put(W+0x60,M+8);self.tick();self.assertEqual(self.get(RECORD+36,1),0)
    def test_overflow(self):
        for _ in range(6):self.kick()
        self.assertEqual(self.get(self.stats+32,4),2);self.tick();self.assertEqual(self.get(RECORD+36,1),1)
    def test_queue(self):
        self.submit();self.tick();self.tick()
        self.assertEqual(self.get(P+0x1c48,4),2)
        self.assertEqual(self.log.count(D+0x2675a0),1)
        self.assertEqual(self.log.count(D+0x2964f0),1)
    def test_switchteam_dispatch(self):
        self.run_at(D+0x1ad80,D+0x1b516)
        self.assertEqual(self.get(OWNER+0x300),1)
        self.tick()
        self.assertEqual(self.get(P+0x1c48,4),2)
    def test_without_target(self):
        self.submit();self.put(SLOT,0);self.tick()
        self.assertNotIn(D+0x2675a0,self.log)
    def test_invalid_bot_registry(self):
        self.kick();self.put(D+0x7eb998,RECORD+41);self.tick()
        self.assertEqual(self.get(RECORD+36,1),0)
    def test_null_cleanup(self):
        self.kick()
        self.assertEqual(self.get(0x110018),15)
        self.assertEqual(self.get(0x110010),0)
        self.assertEqual(self.u.reg_read(UC_X86_REG_RSP),S+8)
    def test_native_tick_first(self):
        self.put(P+0x1c48,2,4);self.submit()
        self.put(0x11500c,0x44892c23,4)
        self.run_at(D+0x25d840,END,S,0x115000)
        self.tick();self.assertEqual(self.get(P+0x1c48,4),1)
        self.assertEqual(self.log.count(D+0x2675a0),1)
    def test_no_host(self):
        self.put(D+0x7eadc8,0);self.kick();self.submit();self.tick()
        self.assertEqual(self.get(RECORD+36,1),0)
        self.assertNotIn(D+0x2675a0,self.log)
    def test_engine_refusal(self):
        self.fail=True;self.submit();self.tick()
        self.assertNotIn(D+0x2964f0,self.log)
        self.assertEqual(self.get(self.stats+16,4),1)
    def test_layout(self):
        old=PE(PREV/'Tonga.dll');self.assertEqual(old.digest,V8_HASH)
        self.assertEqual(self.pe.funcs[:len(old.funcs)],old.funcs)
        self.assertEqual(self.pe.imports,old.imports)
        self.assertEqual(self.pe.section_flags['.tgadmin']&0xe0000000,0x60000000)
        for name,va,vs,raw,size in old.sections:
            a=bytearray(old.data[raw:raw+vs]);b=self.pe.data[raw:raw+vs]
            for pos,n in [(s,5) for s in CALLS]+[(0x28ea2b,18)]:
                if va<=pos<va+vs:a[pos-va:pos-va+n]=b[pos-va:pos-va+n]
            self.assertEqual(a,b,name)
if __name__=='__main__':unittest.main(verbosity=2)
