"""Replay sampled Breakthrough inputs through the two actual PE images offline.
Simulate TLS, two numeric conversions, property storage and output notification.
No attachment, game startup, persistent data or installed-file writes.
"""
from build import *
import unittest
from unicorn import Uc,UC_ARCH_X86,UC_MODE_64,UC_HOOK_CODE
from unicorn.x86_const import *
G=0x140000000
D=0x1a0000000
END=0x110000
E=0x120000
T=0x121000
L=0x122000
A=0x123000
P=0x124000
OUTPUT=0x125000
TABLE=0x126000
STACK=0x1e0008
KEY=0xc560e11a
class Rules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game=PE(BINARIES['game-live'])
        cls.dll=PE(OUT/'Tonga.dll')
        cls.orig=PE(V6/'Tonga.dll')
        cls.meta=json.loads((OUT/'manifest.json').read_bytes())
        cls.stats=D+int(cls.meta['symbols']['rule_counts'],16)
    def test_delta(self):
        self.assertEqual(self.dll.digest,self.meta['output_sha256'])
        self.assertEqual(self.orig.digest,V6_HASH)
        self.assertEqual(self.dll.imports,self.orig.imports)
        self.assertEqual(self.dll.funcs,self.orig.funcs)
        for name,va,_,r,size in self.orig.sections:
            data=bytearray(self.orig.data[r:r+size])
            if va<=SITE<va+size:
                new=self.dll.data[r+SITE-va:r+SITE-va+12]
                self.assertEqual(new[0],0xe8)
                self.assertEqual(SITE+5+struct.unpack_from('<i',new,1)[0],int(self.meta['symbols']['select_rule'],16))
                self.assertEqual(new[5:],bytes.fromhex('4889c690909090'))
                data[SITE-va:SITE-va+12]=new
            self.assertTrue(data==self.dll.data[r:r+size],name)
        self.assertEqual(self.dll.section_flags['.tgrules'],0x60000020)
        self.assertEqual(self.dll.section_flags['.tgstate'],0xc0000040)
    def write(self,a,*items,fmt='Q'):
        self.u.mem_write(a,struct.pack('<'+fmt*len(items),*items))
    def read(self,a,fmt='Q'):
        return struct.unpack('<'+fmt,self.u.mem_read(a,struct.calcsize('<'+fmt)))[0]
    def setup_engine(self,original=False,key=KEY):
        u=self.u=Uc(UC_ARCH_X86,UC_MODE_64)
        u.mem_map(0x100000,0x100000)
        u.mem_map(D,0xa00000)
        for n,v,s,r,z in (self.orig if original else self.dll).sections:
            u.mem_write(D+v,(self.orig if original else self.dll).data[r:r+z])
        for a,size in [(0x1b64000,0xb000),(0x569000,0x6000),(0x4bd9000,0x1000),(0x4bd8000,0x1000)]:
            u.mem_map(G+a,size)
            off=self.game.offset(a)
            u.mem_write(G+a,self.game.data[off:off+size])
        for a in [0x47b0000,0x4391000,0x23e1000]:
            u.mem_map(G+a,4096)
        # Recreate the existing Tonga dispatch and the original reader prologue.
        u.mem_write(G+0x569f30,b'\x48\xb8'+struct.pack('<Q',D+0x25b0e0)+b'\xff\xe0')
        start=self.game.offset(0x569f30)
        u.mem_write(END+0x100,bytes.fromhex('488b114885d2')+self.game.data[start+6:start+61])
        self.write(D+0x7ead90,END+0x100)
        self.write(D+0x7ead98,0,fmt='I')
        self.write(D+0x7f0f18,0,fmt='I')
        u.reg_write(UC_X86_REG_GS_BASE,0x140000)
        self.write(0x140058,0x141000)
        self.write(0x141000,0x142000)
        self.write(E,0x143994c98)
        self.write(E+40,T)
        self.write(T+8,0x144eddbd0)
        self.write(T+24,0x10c67659,fmt='I')
        self.write(E+48,T+40,E,OUTPUT)
        self.write(E+72,L,L+48,L+64)
        self.write(OUTPUT,OUTPUT+0x100)
        self.write(OUTPUT+0x138,OUTPUT+8)
        self.write(OUTPUT+0x148,0x69)
        for i,k in enumerate((key,0x6482519b,0x7971fa4e)):
            link=P+i*0x100
            self.write(L+i*16,k,link)
            self.write(link,link+16)
            self.write(link+16+24,E)
            self.write(link+16+32,k)
            self.write(link+16+56,link+0x80,0x144bd9ae8 if i==1 else 0x144bd9a08,0x69)
        program=[(4,0,0x6482519b,0),(66,0,0x50fecabc,0),(5,1,0x7971fa4e,0),
                 (5,2,key,0),(36,0,0,1),(36,0,0,2),(66,0,0x7c71b5b0,1),(67,0,2,0)]
        self.write(T+40,T+128,A)
        self.write(A-4,len(program),fmt='I')
        for i,row in enumerate(program):self.write(A+16*i,*row,fmt='I')
        self.write(G+0x47b0ac8,TABLE,TABLE+32)
        self.write(TABLE,0x50fecabc,END+16,0x7c71b5b0,END+32)
        self.write(P+0x180,400,fmt='I')
        self.write(P+0x280,1.,fmt='f')
        self.write(P+0x80,1.,fmt='f')
        self.events=[]
        def stub(uc,pc,size,_):
            if pc in (END+16,END+32,G+0x23e18b0,G+0x56e430):
                x,y=uc.reg_read(UC_X86_REG_RCX),uc.reg_read(UC_X86_REG_RDX)
                if pc==END+16:self.write(x+0xd80,float(self.read(x+0xd00,'I')),fmt='f')
                if pc==END+32:self.write(x+0xd00,round(self.read(x+0xd80,'f')),fmt='I')
                if pc==G+0x56e430:
                    self.assertEqual(x,OUTPUT)
                    val=self.read(y,'I')
                    self.events.append(val)
                    self.write(OUTPUT+8,val,fmt='I')
                sp=uc.reg_read(UC_X86_REG_RSP)
                uc.reg_write(UC_X86_REG_RIP,self.read(sp))
                uc.reg_write(UC_X86_REG_RSP,sp+8)
        u.hook_add(UC_HOOK_CODE,stub)
    def run_math(self,scale):
        self.write(D+0x7dd5bc,scale,fmt='f')
        u=self.u
        u.reg_write(UC_X86_REG_RSP,STACK)
        u.reg_write(UC_X86_REG_RCX,E+48)
        self.write(STACK,END)
        u.emu_start(G+0x1b66ca0,END,count=30000)
        self.assertEqual(u.reg_read(UC_X86_REG_RIP),END)
        self.assertEqual(u.reg_read(UC_X86_REG_RSP),STACK+8)
        return self.read(OUTPUT+8,'I')
    def test_baseline_then_replacement(self):
        self.setup_engine(original=True)
        self.assertEqual(self.run_math(3),400)
        self.setup_engine()
        for factor,n in [(1,400),(3,1200),(3,1200),(1.5,600),(.5,200),(1,400)]:
            self.assertEqual(self.run_math(factor),n)
        self.assertEqual(self.read(self.stats,'I'),6)
        self.assertEqual(self.read(self.stats+4,'I'),4)
        self.assertEqual(self.events,[400,1200,600,200,400])
        self.assertEqual(self.read(P+0x80,'f'),1.)
    def test_other_map_inputs(self):
        self.setup_engine()
        self.write(P+0x180,250,fmt='I')
        self.write(P+0x280,.8,fmt='f')
        self.assertEqual(self.run_math(3),600)
        self.write(P+0x80,3.,fmt='f')
        self.assertEqual(self.run_math(3),600)
    def test_invalid_scale(self):
        self.setup_engine()
        for factor in [0,-1,float('nan'),float('inf')]:
            self.assertEqual(self.run_math(factor),400)
        self.assertEqual(self.read(self.stats+4,'I'),0)
    def test_guards(self):
        self.setup_engine(key=KEY+1)
        self.assertEqual(self.run_math(3),400)
        for a in [E,T+8,T+24]:
            self.setup_engine()
            self.write(a,0)
            self.assertEqual(self.run_math(3),400)
            self.assertEqual(self.read(self.stats,'I'),0)
    def test_timer_and_null_branch(self):
        self.setup_engine()
        for field in (0x24572507,0,0x101c0683,None):
            self.u.reg_write(UC_X86_REG_RSP,STACK-8)
            self.u.reg_write(UC_X86_REG_RAX,P if field!=None else 0)
            self.u.reg_write(UC_X86_REG_RSI,OUTPUT)
            self.write(P+8,field or 0,fmt='I')
            target=D+(0x25b1a5 if field==0x24572507 else 0x25b187)
            self.u.emu_start(D+SITE,target,count=30)
            self.assertEqual(self.u.reg_read(UC_X86_REG_RIP),target)
            self.assertEqual(self.u.reg_read(UC_X86_REG_RSI),OUTPUT)
    def test_round_clock(self):
        # Reuse Tonga's real cache comparison and timer arithmetic.
        # Substitute a single cache entry, CRT lroundf and the mutex.
        self.setup_engine()
        u=self.u
        self.write(P+24,0x24572507)
        self.write(P+0x80,3600,fmt='I')
        for addr,code in [(D+0x542816,'31c0c3'),(D+0x54281c,'c3'),
                          (D+0x25b630,'b800001700c3'),(END+64,'f30f2dc0c3')]:
            u.mem_write(addr,bytes.fromhex(code))
        self.write(D+0x547b40,END+64)
        for f,n in [(1,3600),(2,7200),(2,7200),(.5,1800),(1,3600)]:
            self.write(D+0x7dd5b8,f,fmt='f')
            self.write(STACK,END)
            u.reg_write(UC_X86_REG_RSP,STACK)
            u.reg_write(UC_X86_REG_RCX,P)
            u.emu_start(D+0x25b0e0,END,count=500)
            self.assertEqual(self.read(P+0x80,'I'),n)
            self.assertEqual(self.read(self.stats,'I'),0)
    def test_native_multiplier_consumers(self):
        # Replay arithmetic only. It cannot establish which values a live
        # server actually retained after loading its own rules.
        self.setup_engine()
        for offset,pc,reg,ends,base,scale in [
                (0xec,0x186fa13,UC_X86_REG_XMM6,[(0x186fa13,0x186fa1b),(0x186fa49,0x186fa4d)],6.,.5),
                (0xe8,0x188c7fe,UC_X86_REG_XMM0,[(0x188c7fe,0x188c806),(0x188c869,0x188c871)],40.,2.),
                (0x28,0xe08bc2,UC_X86_REG_XMM6,[(0xe08bc2,0xe08bc7)],20.,1.5)]:
            self.write(P+offset,scale,fmt='f')
            self.write(L,base,fmt='f')
            self.u.reg_write(UC_X86_REG_XMM6,self.read(L,'I'))
            for start,stop in ends:
                off=self.game.offset(start)
                self.u.mem_map(G+(start&~4095),4096) if start==pc else None
                self.u.mem_write(G+start,self.game.data[off:off+stop-start])
                self.u.reg_write(UC_X86_REG_RAX,P if start==pc else L)
                self.u.emu_start(G+start,G+stop,count=5)
            self.write(A,base*scale,fmt='f')
            self.assertEqual(self.u.reg_read(reg)&0xffffffff,self.read(A,'I'))
if __name__=='__main__':unittest.main(verbosity=2)
