"""Build Longa BFV 0.2.4 in a new output directory and run offline tests."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
ENGINE_HASH = "3b05bed4dcbfcaf2cea3de786486d8bcc0354582b104a31db67c3a7c27ff9b2c"
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--engine-dir", type=Path, default=ROOT / "release" / "engine")
    p.add_argument("--output", type=Path, default=ROOT / "_build")
    p.add_argument("--compiler", type=Path,
        default=Path(os.environ.get("WINDIR", "C:/Windows")) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe")
    args = p.parse_args()
    engine = args.engine_dir.resolve()
    if not (engine / "sing-box.exe").is_file() or digest(engine / "sing-box.exe") != ENGINE_HASH:
        p.error("Unsupported sing-box.exe SHA-256.")
    for name in ("LICENSE", "GPL-3.0.txt", "NOTICE.txt", "sing-box-src.tar.gz"):
        if not (engine / name).is_file():
            p.error("Missing upstream distribution file: " + name)
    if not args.compiler.is_file():
        p.error("The .NET Framework compiler was not found.")
    output = args.output.resolve()
    if output.exists():
        p.error("Output already exists. Use --output to select a new directory.")
    release = output / "release"
    release.mkdir(parents=True)
    (output / "work").mkdir()
    shutil.copytree(engine, release / "engine")
    common = [str(args.compiler), "/nologo", "/platform:x64", "/codepage:65001", "/optimize+", "/warnaserror+",
        "/r:System.Web.Extensions.dll", "/r:System.Windows.Forms.dll", "/r:System.Drawing.dll"]
    units = [str(ROOT / "src" / name) for name in
        ("Room.cs", "Match.cs", "Guest.cs", "Service.cs", "Engine.cs", "Diagnostics.cs", "Version.cs", "HostTrace.cs")]
    tests = release / "LongaTests.exe"
    subprocess.run(common + ["/define:TEST", "/out:" + str(tests)] + units +
        [str(ROOT / "src" / "Tests.cs")], check=True)
    report = subprocess.run([str(tests)], capture_output=True, check=True, timeout=90)
    (output / "tests.txt").write_bytes(report.stdout + report.stderr)
    print(report.stdout.decode("utf-8", errors="replace"), end="")
    app = release / "LongaLAN.exe"
    subprocess.run(common + ["/target:winexe", "/out:" + str(app)] + units +
        [str(ROOT / "src" / "UI.cs")], check=True)
    subprocess.run([str(app), "--preview"], check=True, timeout=20)
    result = dict(version="0.2.4", build_utc=datetime.now(timezone.utc).isoformat(),
        program_sha256=digest(app), engine_sha256=ENGINE_HASH,
        tests="offline tests and hidden UI preview passed",
        source_sha256={f.name:digest(f) for f in sorted((ROOT / "src").glob("*.cs"))})
    (output / "build-result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print("PASS Longa 0.2.4 build, tests and UI preview", digest(app))
if __name__ == "__main__":
    main()
