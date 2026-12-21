import sys,unittest
from pathlib import Path
root=Path(__file__).resolve().parent
here=root/'_build'
base=Path(sys.argv[1]).resolve()/'native-repair'
if not (base/'rules-v7/Tonga.dll').is_file():
    raise SystemExit("Pass the V8 build output directory containing native-repair")
sys.path[:0]=[str(base/'rules-v8'),str(base)]
import test_room as room
room.HERE=here
room.v8.CALLS[0x263b49]=('admin_update',0x90c533)
sys.path.insert(0,str(base/'local-v6'))
sys.modules.pop('build',None)
import test_profile as profile
profile.OUT=profile.v5.OUT=here
loader=unittest.defaultTestLoader
suite=unittest.TestSuite()
for case in [room.Room,profile.V6Menu,profile.Profile]:
    for name in loader.getTestCaseNames(case):
        if name not in ('test_original_file_and_layout','test_delta'):suite.addTest(case(name))
sys.exit(not unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful())
