"""Run the built image at a different base with BFV's real inventory lookup and setter.
No process attachment. All file I/O is redirected to a fresh workspace directory.
"""
import sys,struct,tempfile,unittest
import build
from build import OUT,PROFILE_CHECKS,PE
sys.path.insert(0,str(OUT.parent/'menu-v5'))
import test_menu as v5
from test_menu import BASE,END,SP,AX,CX,DX,IP,REG,RESOLVE,ENABLE,W
from unicorn import Uc,UC_ARCH_X86,UC_MODE_64,UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_R8 as R8,UC_X86_REG_R9 as R9
from pathlib import Path
v5.OUT=OUT
v5.BINARIES=dict(build.BINARIES,dll=build.original_path())
targets={'profile_change':0x1409e1710,'profile_rebuild':0x140abb970,'profile_talent':0x140abf290}
targets.update(profile_body=0x1409e19e0,profile_set=0x1409e1d40)
class V6Menu(v5.Replay):
    def create(self,kind=W,num=17):
        super().create(kind,num)
        self.registered=[]
        self.u.mem_map(0x1409e1000,4096)
        self.u.mem_map(0x140abb000,4096)
        self.u.mem_map(0x140abf000,4096)
        for a,b in PROFILE_CHECKS:
            off=self.game.offset(a)
            self.u.mem_write(self.game.base+a,self.game.data[off:off+b-a])
    def step(self,u,a,size,arg):
        if a==REG and u.reg_read(CX) in targets.values():
            name=next(k for k,v in targets.items() if v==u.reg_read(CX))
            self.assertEqual(u.reg_read(DX),self.syms[name])
            self.registered.append(name)
            self.ret(0)
        else:
            super().step(u,a,size,arg)
    def test_registration(self):
        for bad in [None]+[a for a,_ in PROFILE_CHECKS]:
            self.create()
            if bad: self.put(0x140000000+bad,0,1)
            self.u.reg_write(SP,0x170008)
            self.put(0x170008,END)
            self.u.emu_start(self.syms['menu_frame'],END,count=350000)
            self.assertEqual(self.u.reg_read(IP),END)
            self.assertEqual(self.registered,[] if bad else list(targets))
            self.assertEqual(self.events,['register','enable'])

M=0x210000
V=M+0x108
P=0x212000
A=0x300000
B=0x400000
KEY=0x220000
HEAP=0x230000
STUB=0x240000
SLOT=b'UISoldierWeaponSlot_Primary'
OPT=b'UISoldierWeaponAppearanceSlot_Optics'
GADGET=b'UISoldierWeaponSlot_GadgetOne'
HEAD=b'UISoldierAppearanceSlot_Helmet'
BANK='LoadoutV6-{}.bin'
def guid(n):return struct.pack('<4I',n,n+10,n+20,n+30)

class Profile(unittest.TestCase):
    get,put,ret=v5.Replay.get,v5.Replay.put,v5.Replay.ret
    @classmethod
    def setUpClass(cls):
        V6Menu.setUpClass.__func__(cls)
    def setUp(self):
        temp=tempfile.TemporaryDirectory(dir=OUT)
        self.addCleanup(temp.cleanup)
        self.home=Path(temp.name)
        self.folder=self.home/'TONGA'/'Profiles'
        self.folder.parent.mkdir()
        self.banks=[self.folder/BANK.format(c) for c in 'AB']
        self.boot()
    def boot(self):
        self.fail=False
        self.u=u=Uc(UC_ARCH_X86,UC_MODE_64)
        u.mem_map(BASE,0xa00000)
        u.mem_map(0x100000,0x800000)
        for name,va,_,raw,size in self.dll.sections:
            if name in ('.tgfix','.tgstate'):
                u.mem_write(BASE+va,self.dll.data[raw:raw+size])
        for a,n in [(0x1409c0000,0x30000),(0x140abb000,0x1000),(0x140abf000,0x1000),
                    (0x143523000,4096),(0x14465c000,4096),(0x144667000,4096)]:
            u.mem_map(a,n)
        for a,b in PROFILE_CHECKS+[(0x9d8b80,0x9d8c29)]:
            i=self.game.offset(a)
            u.mem_write(self.game.base+a,self.game.data[i:i+b-a])
        self.put(0x14465c590,M)
        self.put(0x144667578,P)
        self.put(M,0x143686e40)
        self.put(P+32,M)
        self.put(V,0x143652988)
        self.put(0x1435235d0,STUB)
        self.put(HEAP,2,4)
        self.fns={STUB:'strncpy',RESOLVE:'resolve',0x1409cf580:'enqueue',
                  targets['profile_rebuild']:'build',targets['profile_talent']:'refresh'}
        for k,imp in self.dll.imports.items():
            name=imp.split('!')[-1]
            if name in ('GetEnvironmentVariableW','CreateDirectoryW','GetLastError','_wfopen',
                        '_errno','fread','fclose','fwrite'):
                addr=STUB+len(self.fns)*32
                self.put(BASE+k-self.dll.base,addr)
                self.fns[addr]=name
        for addr in self.fns:
            u.hook_add(UC_HOOK_CODE,self.stub,begin=addr,end=addr)
        self.queued=0
        self.room()
    def room(self,shift=0):
        self.kit=0x1000001+shift
        self.gun=self.kit+1
        self.opt=9+shift
        for off,base,step,keys in [(8,A,64,[self.opt,self.opt+1]),(48,B,1720,[self.kit,self.gun,self.gun+1])]:
            self.put(V+off,base)
            self.put(V+off+8,base+step*len(keys))
            for i,k in enumerate(keys):
                r=base+i*step
                self.u.mem_write(r,bytes(step))
                self.put(r,k,4)
                self.put(r+48,k,4)
                self.u.mem_write(r+16,guid(k-shift))
                self.u.mem_write(r+32,guid(k+123))
        self.weapon=B+1720+8
        self.put(BASE+0x7eb1d8,self.weapon)
        for j in range(4):
            entry=self.weapon+0x448+j*24
            self.put(entry,j+1,4)
            self.put(entry+20,300+150*j,4)
    def wide(self,addr):
        buf=bytes(self.u.mem_read(addr,512))
        return buf[:next(i for i in range(0,512,2) if buf[i:i+2]==b'\0\0')].decode('utf-16le')
    def stub(self,u,a,size,_):
        name=self.fns[a]
        x,y,z,w=(u.reg_read(r) for r in [CX,DX,R8,R9])
        v=0
        if name=='resolve':
            v=next(addr for k,addr in targets.items() if self.syms[k]==x)
        elif name=='enqueue':self.queued+=1
        elif name=='strncpy':
            self.assertEqual(z,48)
            src=bytes(u.mem_read(y,z)).split(b'\0')[0]
            u.mem_write(x,src.ljust(z,b'\0'))
            v=x
        elif name=='GetEnvironmentVariableW':
            self.assertEqual(self.wide(x),'APPDATA')
            data=(str(self.home)+'\0').encode('utf-16le')
            self.assertLess(len(data),2*z)
            u.mem_write(y,data)
            v=len(data)//2-1
        elif name=='CreateDirectoryW':
            self.assertEqual(Path(self.wide(x)),self.folder)
            v=int(not self.folder.exists())
            self.folder.mkdir(exist_ok=True)
        elif name=='GetLastError':v=183
        elif name=='_errno':v=HEAP
        elif name=='_wfopen':
            path=Path(self.wide(x))
            mode=self.wide(y)
            self.assertIn(path,self.banks)
            self.assertIn(mode,('rb','wb'))
            try:
                self.file=path.open(mode)
                v=17
            except FileNotFoundError: pass
        elif name=='fread':
            data=self.file.read(y*z)
            if data:u.mem_write(x,data)
            v=len(data)//y
        elif name=='fwrite':
            data=bytes(u.mem_read(x,y*z))
            v=self.file.write(data[:8] if self.fail else data)//y
        elif name=='fclose':self.file.close()
        elif name in ('build','refresh'):v=123
        else:raise AssertionError(name)
        self.ret(v)
    def run_hook(self,key,*args,end=END):
        u=self.u
        for reg,v in zip([CX,DX,R8,R9],args):u.reg_write(reg,v)
        u.reg_write(SP,0x170008)
        self.put(0x170008,end)
        if len(args)==5:self.put(0x170008+40,args[4])
        u.emu_start(self.syms[key],end,count=100000000)
        self.assertEqual(u.reg_read(IP),end)
        self.assertEqual(u.reg_read(SP),0x170010)
        return u.reg_read(AX)
    def select(self,item,key,pick):
        self.u.mem_write(KEY,key+b'\0')
        self.run_hook('profile_change',V,item,KEY,pick)
    def rebuild(self):
        old=self.queued
        self.assertEqual(self.run_hook('profile_rebuild',P),123)
        self.assertEqual(self.queued,old)
    def slots(self,i=0):
        item=B+1720*i+8
        return {bytes(self.u.mem_read(item+56+j*52,48)).split(b'\0')[0]:
                self.get(item+104+j*52,4) for j in range(self.get(item+680,4))}
    def counts(self):
        return struct.unpack('<14I',self.u.mem_read(self.syms['profile_stats'],56))
    def test_switch_restart(self):
        self.rebuild()
        self.select(self.kit,SLOT,self.gun)
        self.select(self.gun,OPT,self.opt)
        self.select(self.kit,GADGET,self.opt+1)
        self.select(self.gun+1,HEAD,self.opt)
        self.assertEqual(self.counts()[4],4)
        for x in [10,55]:
            if x==55:self.boot()
            self.room(x)
            self.rebuild()
            self.assertEqual(self.slots(),{SLOT:self.gun,GADGET:self.opt+1})
            self.assertEqual(self.slots(1),{OPT:self.opt})
            self.assertEqual(self.slots(2),{HEAD:self.opt})
            self.rebuild()
            self.assertEqual(self.counts()[9],4)
    def test_corrupt_latest(self):
        self.select(self.kit,SLOT,self.gun)
        self.select(self.kit,SLOT,self.gun+1)
        p=self.banks[1]
        data=bytearray(p.read_bytes())
        data[32]^=1
        p.write_bytes(data)
        self.boot()
        self.rebuild()
        self.assertEqual(self.slots(),{SLOT:self.gun})
    def test_short_write(self):
        self.select(self.kit,SLOT,self.gun)
        self.fail=True
        self.select(self.kit,SLOT,self.gun+1)
        self.assertEqual(self.counts()[5],1)
        self.boot()
        self.rebuild()
        self.assertEqual(self.slots(),{SLOT:self.gun})
    def test_skip_invalid(self):
        self.select(self.kit,b'Rank',self.opt)
        self.select(self.kit,GADGET,123456)
        self.assertFalse(self.folder.exists())
        self.select(self.kit,SLOT,self.gun)
        self.room(20)
        self.u.mem_write(B+1720*2+16,guid(0x1000002))
        self.rebuild()
        self.assertFalse(self.slots())
        self.room(21)
        self.u.mem_write(B+1720+16,guid(999))
        self.rebuild()
        self.assertFalse(self.slots())
        self.room()
        self.put(B+688,12,4)
        self.rebuild()
        self.assertEqual(self.get(B+688,4),12)
    def test_talent(self):
        self.u.mem_write(self.weapon+0x44c,guid(123))
        self.assertEqual(self.run_hook('profile_talent',P,0,1),123)
        self.boot()
        self.room(12)
        self.rebuild()
        self.assertEqual(bytes(self.u.mem_read(self.weapon+0x44c,16)),guid(123))
        self.assertEqual(self.get(self.weapon+0x45c,4),300)
        self.room()
        self.put(self.weapon+0x45c,999,4)
        self.rebuild()
        self.assertEqual(self.get(self.weapon+0x44c),0)
    def test_talent_reset(self):
        self.u.mem_write(self.weapon+0x44c,guid(123))
        self.run_hook('profile_talent',P,0,1)
        self.u.mem_write(self.weapon+0x44c,bytes(16))
        self.run_hook('profile_talent',P,0,1,end=BASE+0x2955e2)
        self.boot()
        self.rebuild()
        self.assertEqual(self.get(self.weapon+0x44c),0)
    def test_body_and_appearance(self):
        body=b'UISoldierBodySlot_Body'
        look=b'UISoldierAppearanceSetSlot_Set'
        self.u.mem_write(KEY,body+b'\0')
        self.u.mem_write(KEY+64,guid(287))
        self.run_hook('profile_body',V,self.kit,KEY,self.gun+1,KEY+64)
        self.u.mem_write(KEY,look+b'\0')
        self.u.mem_write(KEY+64,guid(371))
        self.run_hook('profile_set',V,self.gun+1,KEY,KEY+64)
        self.assertEqual(self.counts()[4],2)
        self.boot()
        self.room(44)
        self.rebuild()
        self.assertEqual(self.get(B+8+0x320,4),self.gun+1)
        self.assertEqual(bytes(self.u.mem_read(B+8+0x324,16)),guid(287))
        self.assertEqual(bytes(self.u.mem_read(B+3440+8+0x2dc,16)),guid(371))
    def test_clear(self):
        self.select(self.kit,GADGET,self.opt)
        self.select(self.kit,GADGET,0xffffffff)
        self.boot()
        self.rebuild()
        self.assertFalse(self.slots())
    def test_changed_choice(self):
        self.select(self.kit,SLOT,self.gun)
        self.select(self.kit,SLOT,self.gun+1)
        self.boot()
        self.rebuild()
        self.assertEqual(self.slots(),{SLOT:self.gun+1})
    def test_both_corrupt_preserved(self):
        self.folder.mkdir()
        for file in self.banks:file.write_bytes(b'damaged')
        self.rebuild()
        self.select(self.kit,SLOT,self.gun)
        self.assertTrue(self.counts()[5])
        for file in self.banks:self.assertEqual(file.read_bytes(),b'damaged')
    def test_other_inventory_or_provider(self):
        self.put(0x14465c590,M+64)
        self.select(self.kit,SLOT,self.gun)
        self.assertFalse(self.folder.exists())
        self.put(0x14465c590,M)
        self.select(self.kit,SLOT,self.gun)
        self.room()
        self.put(0x144667578,P+64)
        self.rebuild()
        self.assertFalse(self.slots())
    def test_duplicate_event(self):
        self.select(self.gun,OPT,self.opt)
        self.select(self.gun,OPT,self.opt)
        self.assertEqual(self.counts()[4],1)
    def test_multiple_kits(self):
        self.select(self.kit,GADGET,self.opt)
        self.select(self.gun+1,GADGET,self.opt+1)
        self.boot()
        self.room(100)
        self.rebuild()
        self.assertEqual(self.slots(),{GADGET:self.opt})
        self.assertEqual(self.slots(2),{GADGET:self.opt+1})
    def test_nonempty(self):
        self.select(self.kit,SLOT,self.gun)
        self.room()
        self.put(B+688,1,4)
        self.u.mem_write(B+64,SLOT+b'\0')
        self.put(B+112,self.gun+1,4)
        self.rebuild()
        self.assertEqual(self.slots(),{SLOT:self.gun+1})

if __name__=='__main__': unittest.main(verbosity=2)
