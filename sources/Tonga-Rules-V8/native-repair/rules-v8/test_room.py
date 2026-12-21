"""Execute the built DLL in Unicorn with synthetic host objects and delegates."""
import sys,struct,unittest,json,hashlib,importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('room_build',HERE/'build.py')
v8=importlib.util.module_from_spec(spec)
spec.loader.exec_module(v8)
sys.path.insert(0,str(v8.PREV))
from test_rules import *
from unicorn.x86_const import *
MODULE=D
MGR=0x1443d90f8
K,V=0x178000,0x179000
SET=0x14058e910
FIND=0x14058db10
TYPES=[0x144e88d60,0x144e65150,0x144d290a0]
VT=[0x14393b270,0x14391eb78,0x14376ab28]
OBJS=[0x175000,0x176000,0x177000]
FIELDS=[OBJS[0]+0xe8,OBJS[2]+0x24,OBJS[1]+0x28,OBJS[2]+0x20,OBJS[0]+0xec]
KEYS=['Server.VehicleRespawnTimeScale','SyncedBFSettings.RoundTimeLimit',
      'SyncedGame.BulletDamageModifier','SyncedBFSettings.TicketCountScale','Server.SoldierRespawnTimeScale']
VALUES=[.5,200.,1.5,3.,.5]
DEFAULTS=[1.,100.,1.,1.,1.]
def digest(a):return hashlib.sha256(a).digest()
class Room(Rules):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.dll=PE(HERE/'Tonga.dll')
        cls.meta=json.loads((HERE/'manifest.json').read_bytes())
        cls.base=D+int(cls.meta['symbols']['room'],16)
    def test_delta(self):
        old=PE(v8.PREV/'Tonga.dll')
        self.assertEqual(old.digest,v8.V7_HASH)
        self.assertEqual(self.dll.digest,self.meta['output_sha256'])
        self.assertEqual(self.dll.imports,old.imports)
        self.assertEqual(self.dll.funcs[:len(old.funcs)],old.funcs)
        self.assertEqual(self.dll.section_flags['.tgroom']&0xe0000000,0x60000000)
        self.assertEqual(self.dll.section_flags['.tgstate']&0xe0000000,0xc0000000)
        self.assertEqual(self.dll.funcs,sorted(self.dll.funcs))
        for name in ['room_load','room_start','room_update','room_command','apply']:
            rva=int(self.meta['symbols'][name],16)
            self.assertEqual(self.dll.func(rva)[0],rva)
        for n,a,s,r,z in old.sections:
            data=bytearray(old.data[r:r+s])
            if n=='.text':
                for site,(sym,prev) in v8.CALLS.items():
                    new=self.dll.data[r+site-a:r+site-a+5]
                    self.assertEqual(site+5+struct.unpack_from('<i',new,1)[0],int(self.meta['symbols'][sym],16))
                    self.assertEqual(new[0],0xe8)
                    data[site-a:site-a+5]=new
                for site in v8.SETTERS:
                    new=self.dll.data[r+site-a:r+site-a+10]
                    self.assertEqual(new[:3],bytes.fromhex('488d05'))
                    self.assertEqual(new[7:],b'\x90'*3)
                    self.assertEqual(site+7+struct.unpack_from('<i',new,3)[0],int(self.meta['symbols']['room_command'],16))
                    data[site-a:site-a+10]=new
            self.assertEqual(digest(data),digest(self.dll.data[r:r+s]),n)
    def host(self):
        self.setup_engine()
        self.u.mem_map(MGR&~4095,4096)
        self.u.mem_map(FIND&~4095,0x2000)
        self.write(MGR,0x171000)
        self.write(0x1710a8,0x174000,1)
        self.write(D+0x7eadc8,0x172000)
        for obj,tab in zip(OBJS,VT):self.write(obj,tab)
        self.reset()
        self.calls=[]
        self.ok=1
        self.missing=0
        def intercept(u,pc,size,_):
            if pc==FIND and getattr(self,'use_lookup',False):return
            one={D+0x2865f0,D+0x232f10,D+0x2cd360,SET,FIND}
            if pc not in one:return
            self.calls.append(pc)
            rc,rd,r8,r9=[u.reg_read(i) for i in (UC_X86_REG_RCX,UC_X86_REG_RDX,UC_X86_REG_R8,UC_X86_REG_R9)]
            result=0x122323
            if pc==SET:
                self.assertEqual((rc,rd,r8,r9),(0x171000,K,V,0))
                result=self.ok
            elif pc==FIND:
                self.assertEqual(rc,0x171000)
                result=0 if rd==self.missing else OBJS[TYPES.index(rd)]
            elif pc==D+0x2865f0:self.assertEqual(rc,0x170000)
            sp=u.reg_read(UC_X86_REG_RSP)
            self.assertEqual(sp%16,8)
            u.reg_write(UC_X86_REG_RAX,result)
            u.reg_write(UC_X86_REG_RIP,self.read(sp))
            u.reg_write(UC_X86_REG_RSP,sp+8)
        self.u.hook_add(UC_HOOK_CODE,intercept)
        self.dispatch(0x26f319)
    def reset(self):
        for p,num in zip(FIELDS,DEFAULTS):self.write(p,num,fmt='f')
        for p in (D+0x7dd5b8,D+0x7dd5bc):self.write(p,1.,fmt='f')
    def dispatch(self,site):
        u=self.u
        u.reg_write(UC_X86_REG_RSP,STACK-8)
        u.reg_write(UC_X86_REG_RCX,0x170000 if site in v8.CALLS else 0x171000)
        u.reg_write(UC_X86_REG_RDX,K)
        u.reg_write(UC_X86_REG_RDI,K)
        u.reg_write(UC_X86_REG_R8,V)
        u.reg_write(UC_X86_REG_R9,0)
        end=D+site+{0x286a1f:12,0x28be5a:18}.get(site,5)
        u.emu_start(D+site,end,count=30000)
        self.assertEqual(u.reg_read(UC_X86_REG_RIP),end)
        self.assertEqual(u.reg_read(UC_X86_REG_RSP),STACK-8)
        self.assertEqual(u.reg_read(UC_X86_REG_RAX)&255,self.ok if site in v8.SETTERS else 0x23)
    def command(self,key,val,which=0):
        self.u.mem_write(K,key.encode()+b'\0')
        self.u.mem_write(V,str(val).encode()+b'\0')
        self.dispatch(v8.SETTERS[which])
    def commands(self,values=VALUES,which=0):
        for k,val in zip(KEYS,values):self.command(k,'%.6f'%val,which)
    def tick(self):self.dispatch(0x263b49)
    def check(self,want):
        for p,w in zip(FIELDS+[D+0x7dd5b8,D+0x7dd5bc],want+[want[1]/100,want[3]]):
            self.assertAlmostEqual(self.read(p,'f'),w,places=5,msg=hex(p))
    def test_real_host_sites_and_map_reset(self):
        self.host()
        self.commands()
        self.dispatch(0x262caa)
        self.check(VALUES)
        self.assertEqual(self.calls.count(SET),5)
        self.assertEqual(self.calls.count(D+0x232f10),1)
        self.assertEqual(self.run_math(self.read(D+0x7dd5bc,'f')),1200)
        before=bytes(self.u.mem_read(self.base+72,20))
        for _ in range(6):self.tick()
        self.assertEqual(bytes(self.u.mem_read(self.base+72,20)),before)
        self.reset()
        self.tick()
        self.check(VALUES)
        self.assertEqual(self.calls.count(D+0x2cd360),7)
        self.commands(DEFAULTS,1)
        self.tick()
        self.check(DEFAULTS)
        self.assertEqual(self.run_math(self.read(D+0x7dd5bc,'f')),400)
    def test_no_client_writes(self):
        self.host()
        self.write(D+0x7eadc8,0)
        self.commands()
        self.tick()
        self.check(DEFAULTS)
        self.assertNotIn(FIND,self.calls)
    def test_native_reject(self):
        self.host()
        self.ok=0
        self.commands()
        self.tick()
        self.check(VALUES)
        self.assertEqual(self.calls.count(SET),5)
        self.assertEqual(list(struct.unpack('<5I',self.u.mem_read(self.base+112,20))),[1]*5)
    def test_new_room_without_slider_keys(self):
        self.host()
        self.commands()
        self.tick()
        self.dispatch(0x273974)
        self.tick()
        self.check(DEFAULTS)
        self.assertEqual(self.calls.count(D+0x2865f0),2)
    def test_missing_wrong_type_retry(self):
        self.host()
        self.commands()
        self.write(0x1710b0,0)
        self.tick()
        self.assertNotIn(FIND,self.calls)
        self.write(0x1710b0,1)
        self.missing=TYPES[0]
        self.write(OBJS[1],VT[2])
        self.tick()
        self.check([1.,200.,1.,3.,1.])
        self.missing=0
        self.write(OBJS[1],VT[1])
        self.tick()
        self.check(VALUES)
    def test_no_unrequested_fields(self):
        self.host()
        self.write(FIELDS[2],1.75,fmt='f')
        self.command(KEYS[0],'0.750000\r')
        self.command(KEYS[3]+'X','2.0')
        self.tick()
        self.check([.75,100.,1.75,1.,1.])
    def test_bad_values_and_zero(self):
        self.host()
        self.commands()
        for v in ('nan','inf','-1','10','3.000001','1.2345678','1x','','0.0x','1.0.0','99999999999'):
            self.command(KEYS[2],v)
        self.command(KEYS[1],'301')
        self.tick()
        self.check(VALUES)
        self.commands([0,100,0,1,0],1)
        self.tick()
        self.check([0.,100.,0.,1.,0.])
    def test_distinct_values(self):
        self.host()
        for i,k in enumerate(KEYS):self.command(k,['2.75','150','0.65','2.25','1.125'][i])
        self.tick()
        self.check([2.75,150.,.65,2.25,1.125])
    def test_empty_then_live(self):
        self.host()
        self.tick()
        self.assertNotIn(FIND,self.calls)
        self.write(self.base+4,0,fmt='I')
        self.commands(VALUES,1)
        self.tick()
        self.check(VALUES)
    def test_settings_lookup_to_game_arithmetic(self):
        self.host()
        self.use_lookup=True
        # Replay BFV's settings lookup using a small table with collisions.
        # Restore the recorded routine's overwritten stack prologue and stub
        # its enter/leave-lock calls for this single-threaded replay.
        u=self.u
        off=self.game.offset(FIND-G)
        u.mem_write(FIND,bytes.fromhex('40574883ec30')+self.game.data[off+6:off+0xad])
        u.mem_map(0x1405bc000,0x3000)
        for pc in (0x1405bcc50,0x1405be4a0):u.mem_write(pc,b'\xc3')
        self.write(0x174000,0x174080,0)
        for i,(tag,obj) in enumerate(zip(TYPES,OBJS)):
            self.write(0x174080+i*32,tag,obj,0x174080+(i+1)*32 if i<2 else 0)
        self.commands()
        self.tick()
        self.check(VALUES)
        # Run actual instruction fragments at the three use sites.
        def execute(start,end):
            off=self.game.offset(start)
            u.mem_write(G+start,self.game.data[off:off+end-start])
            u.emu_start(G+start,G+end,count=8)
            self.assertEqual(u.reg_read(UC_X86_REG_RIP),G+end)
        def bits(v):return struct.unpack('<I',struct.pack('<f',v))[0]
        for offset in [0x186f000,0x188c000,0xe08000]:u.mem_map(G+offset,4096)
        u.reg_write(UC_X86_REG_RAX,OBJS[0])
        execute(0x186fa13,0x186fa1b)
        self.write(V,6.,fmt='f')
        u.reg_write(UC_X86_REG_RAX,V)
        execute(0x186fa49,0x186fa4d)
        self.assertEqual(u.reg_read(UC_X86_REG_XMM6)&0xffffffff,bits(3))
        u.reg_write(UC_X86_REG_RAX,OBJS[0])
        execute(0x188c7fe,0x188c806)
        self.write(V,40.,fmt='f')
        u.reg_write(UC_X86_REG_RAX,V)
        execute(0x188c869,0x188c871)
        self.assertEqual(u.reg_read(UC_X86_REG_XMM0)&0xffffffff,bits(20))
        u.reg_write(UC_X86_REG_RAX,OBJS[1])
        u.reg_write(UC_X86_REG_XMM6,bits(20))
        execute(0xe08bc2,0xe08bc7)
        self.assertEqual(u.reg_read(UC_X86_REG_XMM6)&0xffffffff,bits(30))
        self.assertEqual(self.run_math(self.read(D+0x7dd5bc,'f')),1200)
if __name__=='__main__':
    unittest.main(defaultTest='Room',verbosity=2)
