"""Lifecycle and binding regression tests with a synthetic UI object tree."""
import json
import struct
import unittest
from menu_watch import Widgets, WIDGETS, stats, verify, PLAY, HOME
from roster_watch import TYPES, WEAPONS, PARTS, classify

BASE=0x11000
X,H,REF,BP,DATA,P,SRC,ARR,OFFER,OD,LINK,LINK2,V1,V2,DST,ARR2,NEST=(
    BASE+i*0x1000 for i in range(17))


class Memory:
    def __init__(self):
        self.data=bytearray(0x23000)
    def put(self,a,x,n=8):
        self.data[a:a+n]=x.to_bytes(n,'little')
    def read(self,a,n):
        if a<0x10000 or a+n>len(self.data): raise OSError()
        return bytes(self.data[a:a+n])


class WidgetTest(unittest.TestCase):
    def setup_page(self,vt,slot,n):
        mem=self.mem=Memory()
        listener,dtype,provider,lo,size,kind=TYPES[vt]
        widget,typ=next((w,v) for w,(k,v) in WIDGETS.items() if k==kind)
        for addr,val in (
            (X,vt),(X+8,NEST+8),(X+16,OFFER+8),(X+24,8),(X+32,H),(X+40,DATA),
            (X+48,listener),(X+provider,P),(X+lo,SRC),(X+(144 if vt==WEAPONS else 240),slot),
            (DATA+8,dtype),(H+104,REF),(REF,0x1439a0fc8),(REF+16,BP),
            (BP+8,0x144d65330),(BP+24,widget),(SRC+8,typ),(SRC+24,ARR),
            (NEST+8,OFFER+8),(NEST+32,H+8),(OFFER,0x1436b0ad0),(OFFER+8,X+8),
            (OFFER+16,NEST+8),(OFFER+24,8),(OFFER+32,H),(OFFER+40,OD),
            (OD+8,0x144d7d720),(OFFER+56,typ),(OFFER+64,LINK),(OFFER+80,typ),
            (OFFER+96,ARR),(OFFER+104,ARR+16*n),(OFFER+128,DST),(OFFER+224,LINK2),
            (LINK+56,V1),(LINK+64,typ),(LINK+72,0x68),(V1,SRC),(LINK2+56,V2),
            (LINK2+64,typ),(LINK2+72,0x68),(V2,DST),(DST+8,typ),(DST+24,ARR2)):
            mem.put(addr,val)
        mem.put(ARR-4,n,4)
        self.read=lambda:Widgets(mem).inspect(X,vt,P)

    def test_realistic_counts_and_nested_prefab(self):
        for vt,n in [(WEAPONS,17),(PARTS,35)]:
            self.setup_page(vt,0,n)
            page=self.read()
            self.assertEqual(page['source'],n)
            self.assertEqual(len(page['offers']),1)
            f=page['offers'][0]
            self.assertEqual((f['input'],f['lookup_ids'],f['output']),(n,n,0))
            self.mem.put(ARR2-4,n,4)
            self.assertEqual(self.read()['offers'][0]['output'],n)

    def test_empty_unbound_and_absent(self):
        self.setup_page(PARTS,0,0)
        self.assertEqual(self.read()['source'],0)
        self.mem.put(LINK2+72,0x28)
        self.assertIsNone(self.read()['offers'][0]['output'])
        self.mem.put(H+104,BP+1)
        self.assertIsNone(self.read())
        self.assertEqual(classify('UI/Armory/Logic/PF_ArmoryBattlepackItemWeaponObject','weapons'),'armory')

    def test_slot_limits(self):
        for vt,max_slot in [(WEAPONS,5),(PARTS,9)]:
            for s in (0,max_slot,max_slot+1):
                self.setup_page(vt,s,0)
                self.assertEqual(self.read()['slot_valid'],s<=max_slot)

    def test_destroyed_or_changed(self):
        self.setup_page(WEAPONS,0,17)
        self.mem.put(DATA+8,0)
        with self.assertRaises(ValueError): self.read()
        self.setup_page(PARTS,0,35)
        previous=self.mem.read
        def moving(a,n):
            if a==LINK2: self.mem.put(H+104,0)
            return previous(a,n)
        self.mem.read=moving
        with self.assertRaises(ValueError): self.read()

    def test_reject_mismatched_widgets_and_preview(self):
        self.setup_page(PARTS,1,3)
        self.mem.put(BP+24,0xa216add)
        self.assertIsNone(self.read())
        self.mem.put(BP+8,0x144ecfc70)
        self.assertIsNone(self.read())

    def test_aggregate_fields(self):
        row=stats(struct.pack('<24I',0x35524642,5,*range(2,24)))
        self.assertEqual(row['weapons']['failed'],8)
        self.assertEqual(row['weapons']['published'],12)
        self.assertEqual(row['appearances']['last_out'],23)
        self.assertEqual(stats(bytes(96)),{'version':'unrecognized'})

    def test_staged_launcher(self):
        self.assertTrue(verify()>0)
        manifest=json.loads((PLAY/'manifest.json').read_text())
        self.assertEqual(str(PLAY/'AppData'),manifest['appdata'])
        self.assertTrue(PLAY.resolve().is_relative_to(HOME.resolve()))


if __name__=='__main__':
    unittest.main()
