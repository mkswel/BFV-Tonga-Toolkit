"""Offline differential replay. Real compiled V5 and original callback, filters
and item predicates in Unicorn. Stub engine property storage, type registry, UI
delivery, registration and memory management. Never attach to a process.
"""
import json
import struct
import unittest
from build_menu import PE, BINARIES, CHECKS, OUT, DLL_HASH
from unicorn import Uc, UC_ARCH_X86, UC_MODE_64, UC_HOOK_CODE, UcError
from unicorn.x86_const import (UC_X86_REG_RCX as CX, UC_X86_REG_RDX as DX,
    UC_X86_REG_RAX as AX, UC_X86_REG_RSP as SP, UC_X86_REG_RIP as IP,
    UC_X86_REG_RBX as BX, UC_X86_REG_RSI as SI, UC_X86_REG_RDI as DI,
    UC_X86_REG_RBP as BP, UC_X86_REG_R12 as R12, UC_X86_REG_R13 as R13,
    UC_X86_REG_R14 as R14, UC_X86_REG_R15 as R15)
BASE=0x1a0000000
E,M,BUS,DATA,REF,WIDGET,IN,OUTOBJ,ROWS,DEST,ITEMS = [
    0x180000+i*0x1000 for i in range(11)]
FAIL=0x144c6c930
SUCCESS=0x144c6c9b0
W,A=0x144d77420,0x144d7c4a0
ORIG=0x140bc80c0
FILTER=0x140bc8860
END=0x190000
REG=BASE+0x2a8e10
ENABLE=BASE+0x2a8d70
RESOLVE=BASE+0x2a8f80


class Replay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game=PE(BINARIES['game-live'])
        cls.dll=PE(OUT/'Tonga.dll')
        cls.manifest=json.loads((OUT/'manifest.json').read_text())
        cls.syms={k:BASE+int(v,16) for k,v in cls.manifest['symbols'].items()}

    def create(self,kind=W,num=17):
        self.kind=kind
        self.events=[]
        u=self.u=Uc(UC_ARCH_X86,UC_MODE_64)
        u.mem_map(BASE,0xa00000)
        u.mem_map(0x100000,0x100000)
        for name,va,_,raw,size in self.dll.sections:
            if name in ('.tgfix','.tgstate'):
                u.mem_write(BASE+va,self.dll.data[raw:raw+size])
        for addr,size in [(0x140bc0000,0x10000),(0x140f3d000,4096),
                          (0x140560000,0x50000),(0x1423e1000,4096),
                          (0x144391000,4096),(0x1446d2000,4096),
                          (0x144c6c000,4096),(0x144d77000,4096),(0x144d7c000,4096)]:
            u.mem_map(addr,size)
        for a,b in CHECKS+[(0xbc8860,0xbc90f9),(0xbcb9d0,0xbcba72),
                     (0xbc2820,0xbc292d),(0xf3da60,0xf3db30),(0xf3dc70,0xf3dd34)]:
            i=self.game.offset(a)
            u.mem_write(0x140000000+a,self.game.data[i:i+b-a])
        for i,x in enumerate((FAIL,SUCCESS,W,A)):
            self.put(x+0x48,((10+i)*0x10001),4)
        for off,val in [(0,0x1436b0ad0),(24,8),(32,BUS),(40,DATA),(56,kind),
                        (64,DATA),(80,kind),(88,1),(128,OUTOBJ),(136,1),(224,REF)]:
            self.put(E+off,val)
        for addr,val in [(M+8,FAIL),(BUS+104,REF),(DATA+8,0x144d7d720),
            (REF,0x1439a0fc8),(REF+16,WIDGET),(WIDGET+8,0x144d65330),
            (WIDGET+24,0xa216add if kind==W else 0xac48675),
            (IN+8,kind),(IN+24,ROWS),(OUTOBJ+8,kind),(OUTOBJ+24,DEST)]:
            self.put(addr,val)
        for x in (M+24,E+140):
            u.mem_write(x,bytes(range(16)))
        self.put(ROWS-4,num,4)
        self.put(DEST-4,num,4)
        self.off=56 if kind==W else 24
        for i in range(num):
            item=ITEMS+128*i
            self.put(ROWS+8*i,item)
            self.put(DEST+8*i,item)
            self.put(item+self.off,i+1)
            self.put(item+self.off+16,i+300)
        self.src=IN
        self.delegate=True
        self.targets={REG,ENABLE,RESOLVE,0x140569f30,0x140bcba80,0x140bce060,
            0x14057f170,0x1423e18b0,0x14056e5a0,0x140592af0,0x140593550,
            0x140570780,0x1405a7490,0x140bc03d0,0x140bc04c0,0x140bc0430,
            0x140bc0460,0x140bc0490,0x140bc0400}
        u.hook_add(UC_HOOK_CODE,self.step)

    def get(self,a,n=8):
        return int.from_bytes(self.u.mem_read(a,n),'little')

    def put(self,a,v,n=8):
        self.u.mem_write(a,int(v).to_bytes(n,'little'))

    def stats(self):
        return struct.unpack('<24I',self.u.mem_read(self.syms['menu_stats'],96))

    def step(self,u,a,size,_):
        if a==FILTER: self.events.append('filter')
        if a==ORIG:
            self.events.append('original')
            if not self.delegate: self.ret(0)
            return
        if a not in self.targets: return
        x,y=u.reg_read(CX),u.reg_read(DX)
        v=0
        if a==RESOLVE:
            self.assertEqual((x,y),(self.syms['roster_receive'],0))
            v=ORIG
        elif a==REG:
            self.assertEqual((x,y),(ORIG,self.syms['roster_receive']))
            self.events.append('register')
        elif a==ENABLE:
            self.events.append('enable')
            v=1
        elif a==0x140569f30:
            self.assertEqual((x,y),(E+64,self.kind))
            v=self.src
        elif a==0x140bcba80:
            self.events.append('unsubscribe')
            self.put(E+136,0,1)
        elif a==0x140bce060:
            self.events.append(('publish',y&255,self.get(DEST-4,4)))
        elif a==0x14056e5a0: v=int(x==y)
        elif a==0x1405a7490:
            self.assertEqual(x,OUTOBJ+24)
            self.put(DEST-4,0,4)
        elif a==0x140592af0: self.put(x,y)
        elif a==0x140570780:
            self.assertEqual(x,OUTOBJ+24)
            n=self.get(DEST-4,4)
            self.put(DEST-4,n+1,4)
            v=DEST+n*8
        elif a in (0x140bc04c0,0x140bc0460):
            if a==(0x140bc04c0 if self.kind==W else 0x140bc0460): v=self.get(x)
        self.ret(v)

    def ret(self,v):
        sp=self.u.reg_read(SP)
        self.u.reg_write(AX,v)
        self.u.reg_write(IP,self.get(sp))
        self.u.reg_write(SP,sp+8)

    def invoke(self,target=None):
        u=self.u
        sp=0x170008
        self.put(sp,END)
        u.reg_write(SP,sp)
        u.reg_write(CX,E)
        u.reg_write(DX,M)
        saved={reg:reg*11 for reg in [BX,SI,DI,BP,R12,R13,R14,R15]}
        for reg,value in saved.items(): u.reg_write(reg,value)
        try: u.emu_start(target or self.syms['roster_receive'],END,count=280000)
        except UcError as ex:
            raise AssertionError((hex(u.reg_read(IP)),str(ex),self.events)) from ex
        self.assertEqual(u.reg_read(IP),END)
        self.assertEqual(u.reg_read(SP),sp+8)
        for reg,value in saved.items(): self.assertEqual(u.reg_read(reg),value)

    def test_same_failure_before_after(self):
        for kind,n in [(W,17),(A,35)]:
            with self.subTest(kind=hex(kind)):
                self.create(kind,n)
                self.invoke(ORIG)
                self.assertEqual(self.events,['original','unsubscribe',('publish',0,0)])
                for before in (0,n):
                    self.create(kind,n)
                    self.put(DEST-4,before,4)
                    self.invoke()
                    self.assertEqual(self.events,['filter','unsubscribe',('publish',1,n)])
                    i=8 if kind==W else 16
                    self.assertEqual(self.stats()[i:i+8],(1,0,0,0,1,n,before,n))
                    self.assertEqual(self.u.mem_read(ROWS,n*8),self.u.mem_read(DEST,n*8))

    def test_invalid_candidates_remain_excluded(self):
        for k in (W,A):
            self.create(k,4)
            self.put(ITEMS+self.off,0)
            self.invoke()
            self.assertEqual(self.events[-1],('publish',1,3))
            self.assertEqual(self.get(DEST),ITEMS+128)

    def test_native_empty_stays_empty(self):
        self.create(A,1)
        self.put(ITEMS+self.off,0)
        self.invoke()
        self.assertEqual(self.events,['filter','original','unsubscribe',('publish',0,0)])

    def test_other_screen_wrong_type_no_input_no_output(self):
        for address,value in [(WIDGET+24,0),(E+56,0),(IN+8,A),(E+224,0),
                              (E+88,0),(BUS+104,REF+1),(ROWS-4,0),(E+64,0)]:
            with self.subTest(field=hex(address)):
                traces=[]
                for target in (ORIG,None):
                    self.create()
                    self.put(address,value,4 if address==ROWS-4 else 8)
                    self.invoke(target)
                    traces.append(self.events)
                self.assertEqual(traces[0],traces[1])
                self.assertEqual(traces[1][0],'original')

    def test_old_request_does_not_reset_new_page(self):
        self.create()
        self.put(M+36,0,4)
        self.invoke()
        self.assertEqual(self.events,['original'])
        self.assertEqual(self.get(DEST-4,4),17)

    def test_success_delegated(self):
        self.create()
        self.delegate=False
        self.put(M+8,SUCCESS)
        self.invoke()
        self.assertEqual(self.events,['original'])
        self.assertEqual(self.stats()[9],1)

    def test_inactive(self):
        self.create()
        self.put(E+24,0,4)
        self.invoke()
        self.assertEqual(self.events,[])

    def test_compiled_entry_and_mismatch(self):
        for address in [None]+[0x140000000+a for a,b in CHECKS]:
            self.create()
            if address: self.put(address,self.get(address,1)^1,1)
            self.u.reg_write(SP,0x170008)
            self.u.reg_write(BX,0)
            self.put(0x170008,END)
            self.u.emu_start(self.syms['menu_frame'],END,count=280000)
            self.assertEqual(self.u.reg_read(IP),END)
            self.assertEqual(self.u.reg_read(SP),0x170010)
            self.assertEqual(self.events,['enable'] if address else ['register','enable'])
            self.assertEqual(self.stats()[2:4],(2 if address else 1,1))

    def test_original_file_and_layout(self):
        old=PE(BINARIES['dll'])
        self.assertEqual(old.digest,DLL_HASH)
        self.assertEqual(self.dll.digest,self.manifest['output_sha256'])
        self.assertEqual(self.dll.imports,old.imports)
        for name,va,_,raw,size in old.sections:
            original=bytearray(old.data[raw:raw+size])
            if va<=0x294277<va+size:
                at=0x294277-va
                self.assertEqual(self.dll.data[raw+at],0xe9)
                diff=struct.unpack_from('<i',self.dll.data,raw+at+1)[0]
                self.assertEqual(BASE+0x294277+5+diff,self.syms['init_body'])
                original[at:at+5]=self.dll.data[raw+at:raw+at+5]
            self.assertEqual(original,self.dll.data[raw:raw+size])
        self.assertEqual(self.dll.section_flags['.tgfix']&0xe0000000,0x60000000)
        self.assertEqual(self.dll.section_flags['.tgstate']&0xe0000000,0xc0000000)
        for name in ('menu_frame','roster_receive','menu_start'):
            self.assertIsNotNone(self.dll.func(self.syms[name]-BASE))


if __name__=='__main__':
    unittest.main(verbosity=2)
