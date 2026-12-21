"""Build the original Longa 0.2.1 C# program and its offline tests."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
ROOT=Path(__file__).resolve().parent
ENGINE="3b05bed4dcbfcaf2cea3de786486d8bcc0354582b104a31db67c3a7c27ff9b2c"
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--engine-dir",required=True,type=Path,help="engine folder from the published Longa 0.2.1 package")
    p.add_argument("--output",type=Path,default=ROOT/"_build")
    p.add_argument("--compiler",type=Path,default=Path(os.environ.get("WINDIR","C:/Windows"))/"Microsoft.NET/Framework64/v4.0.30319/csc.exe")
    args=p.parse_args()
    engine=args.engine_dir.resolve()
    if digest(engine/"sing-box.exe")!=ENGINE:p.error("sing-box.exe differs from the supported binary.")
    for name in ("LICENSE","GPL-3.0.txt","NOTICE.txt","sing-box-src.tar.gz"):
        if not (engine/name).is_file():p.error("The complete upstream notice/source bundle is required: "+name)
    if not args.compiler.is_file():p.error("Install the .NET Framework compiler or use --compiler.")
    output=args.output.resolve()
    if output.exists():p.error("Output already exists. Choose a new directory.")
    release=output/"release"
    release.mkdir(parents=True)
    (output/"work").mkdir()
    shutil.copytree(engine,release/"engine")
    units=[str(ROOT/"src"/name) for name in ("Engine.cs","Room.cs","Match.cs","Service.cs","Guest.cs")]
    common=[str(args.compiler),"/nologo","/platform:x64","/codepage:65001","/optimize+","/warnaserror+",
        "/r:System.Web.Extensions.dll","/r:System.Windows.Forms.dll","/r:System.Drawing.dll"]
    tests=release/"LongaTests.exe"
    subprocess.run(common+["/define:TEST","/out:"+str(tests)]+units+[str(ROOT/"src"/"Tests.cs")],check=True)
    subprocess.run([str(tests)],cwd=release,check=True,timeout=90)
    app=release/"LongaLAN.exe"
    subprocess.run(common+["/target:winexe","/out:"+str(app)]+units+[str(ROOT/"src"/"UI.cs")],check=True)
    subprocess.run([str(app),"--preview"],cwd=release,check=True,timeout=20)
    (output/"build-result.json").write_text(json.dumps({
        "version":"0.2.1","output_sha256":digest(app),"engine_sha256":ENGINE,
        "release_reference_sha256":"e161ce028add0cd0a31d97e72667d0f1106be3b49d944dfbea35c4e922d9b9e4",
        "byte_identical":False,"tests_run":True,
        "note":"The legacy C# compiler generates a fresh timestamp and module identifier."
    },indent=2)+"\n",encoding="utf-8")
    print("PASS Longa 0.2.1 build, tests and UI preview",digest(app))
if __name__=="__main__":main()
