"""Collect only the files Hugging Face needs. Usage: python -m release.build FOLDER"""
import pathlib
import shutil
import sys

ROOT = pathlib.Path(__file__).parent.parent


def build(folder):
    out = pathlib.Path(folder)
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f"{out} is not empty. Choose a new folder.")
    (out / "noclue").mkdir(parents=True)
    for file in sorted((ROOT / "noclue").glob("*.py")):
        shutil.copy(file, out / "noclue")
    shutil.copy(ROOT / "app.py", out)
    for name in ("README.md", "requirements.txt"):
        shutil.copy(ROOT / "space" / name, out)
    return sorted(p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file())


if __name__ == "__main__":
    print("\n".join(build(sys.argv[1])))
