"""Build the published V8 patch from a verified user-supplied original DLL."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
EXPECTED = {
    "local-v6": "55831764007e517145c7e94abe2af6cfbdf195643cbbc8c7bb5d5931fe9f3817",
    "rules-v7": "e4419a0cbd65025903438519caaa72288d568eed70ed374f07d1d4937efb846c",
    "rules-v8": "157c2f2796cd4b0fa95f446dd26fbd7fb63e05385ebd88802d497cb7f5503eea",
}
ORIGINAL = "c6bd9a7ea94fb8bfa1c7dfbb52257fb95c7aa5977c4d4a469b6c648e64444164"
SNAPSHOT = "b4a6df1eded0cf5b4c0aecbabdc69586fc916919c470251c41e08c404593bae8"
def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--original-dll", required=True, type=Path)
    p.add_argument("--output", type=Path, default=ROOT / "_build")
    p.add_argument("--clang", default=shutil.which("clang"))
    p.add_argument("--test-snapshot", type=Path, help="Optional verified BFV runtime snapshot, never uploaded")
    args = p.parse_args()
    original = args.original_dll.resolve()
    if digest(original) != ORIGINAL:
        p.error("The original Tonga.dll SHA-256 does not match the supported version.")
    if not args.clang:
        p.error("clang is required. Use LLVM/Clang 18.1.8 for byte-identical output.")
    if args.test_snapshot and digest(args.test_snapshot) != SNAPSHOT:
        p.error("The optional runtime snapshot differs from the verified test input.")
    output = args.output.resolve()
    if output.exists():
        p.error("Output already exists. Choose a new directory to preserve earlier builds.")
    env = dict(os.environ, TONGA_ORIGINAL_DLL=str(original), TONGA_CLANG=str(Path(args.clang).resolve()))
    if args.test_snapshot:
        env["TONGA_GAME_SNAPSHOT"] = str(args.test_snapshot.resolve())
    work = output / "native-repair"
    shutil.copytree(ROOT / "native-repair", work,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.obj", "Tonga.dll", "manifest.json", "combined.c"))
    for stage, expected in EXPECTED.items():
        subprocess.run([sys.executable, "-B", str(work / stage / "build.py")], env=env, check=True)
        actual = digest(work / stage / "Tonga.dll")
        if actual != expected:
            raise RuntimeError(f"{stage} does not reproduce the published binary: {actual}")
        print("PASS byte-identical", stage, actual, flush=True)
    if args.test_snapshot:
        for test in ("test_room.py", "regression.py"):
            subprocess.run([sys.executable, "-B", str(work / "rules-v8" / test)], env=env, check=True)
        subprocess.run([sys.executable, "-B", str(work / "local-v6" / "test_storage.py")], env=env, check=True)
    release = output / "release"
    release.mkdir()
    shutil.copy2(work / "rules-v8" / "Tonga.dll", release / "Tonga.dll")
    shutil.copy2(work / "rules-v8" / "manifest.json", release / "manifest.json")
    (output / "build-result.json").write_text(json.dumps({
        "original_sha256": ORIGINAL, "output_sha256": EXPECTED["rules-v8"],
        "intermediate_sha256": EXPECTED, "offline_replay_run": bool(args.test_snapshot),
        "game_version_checks": "unchanged checked-in fingerprints.h",
    }, indent=2) + "\n", encoding="utf-8")
    print("Output", release)
if __name__ == "__main__":
    main()
