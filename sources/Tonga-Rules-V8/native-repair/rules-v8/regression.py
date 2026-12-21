"""Run prior menu and persistence tests against this DLL. Layout checked by test_room."""
import sys,unittest
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'local-v6'))
import test_profile as old
old.OUT=old.v5.OUT=here
if __name__=='__main__':
    loader=unittest.defaultTestLoader
    suite=unittest.TestSuite(loader.loadTestsFromTestCase(old.Profile))
    for name in loader.getTestCaseNames(old.V6Menu):
        if name!='test_original_file_and_layout':suite.addTest(old.V6Menu(name))
    sys.exit(not unittest.TextTestRunner().run(suite).wasSuccessful())
