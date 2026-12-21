"""Build and optionally replay the AllPages 1.0 launcher patch."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
ROOT=Path(__file__).resolve().parent
EXPECTED="2abc43eeaaeb2f79d20fd73b340d9b269a387bdd719e89f29b964770d8bced21"
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--original-launcher",required=True,type=Path)
    p.add_argument("--output",type=Path,default=ROOT/"_build")
    p.add_argument("--test",action="store_true")
    args=p.parse_args()
    original=args.original_launcher.resolve()
    if hashlib.sha256(original.read_bytes()).hexdigest()!="09bea5a42bd9fda84d679d144942b05a3ad4a9b33745450daa3c60a9d326232f":
        p.error("Unsupported original launcher SHA-256.")
    output=args.output.resolve()
    if output.exists():p.error("Output already exists. Choose a new directory.")
    if not shutil.which("clang") or not shutil.which("lld-link"):p.error("clang and lld-link must be on PATH.")
    shutil.copytree(ROOT/"src",output/"src")
    env=dict(os.environ,TONGA_ORIGINAL_LAUNCHER=str(original))
    subprocess.run([sys.executable,"-B",str(output/"src"/"build.py")],env=env,check=True)
    actual=hashlib.sha256((output/"release"/"TongaLauncher.exe").read_bytes()).hexdigest()
    if actual!=EXPECTED:raise RuntimeError("Published binary mismatch: "+actual)
    if args.test:subprocess.run([sys.executable,"-B",str(output/"src"/"test_release.py")],env=env,check=True)
    (output/"build-result.json").write_text(json.dumps({
        "output_sha256":actual,"byte_identical":True,"offline_replay_run":args.test
    },indent=2)+"\n",encoding="utf-8")
    print("PASS byte-identical AllPages 1.0",actual)
if __name__=="__main__":main()
