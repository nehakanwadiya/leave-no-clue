"""Run the exact online version on this laptop, with a tiny fake AI that talks nonsense. It checks the plumbing, not the answers.

Usage: python -m release.preview, then open http://127.0.0.1:7861. Needs the packages in space/requirements.txt and "spaces".
"""
import os
import pathlib
import runpy
import sys
import tempfile

from release.build import ROOT, build

if __name__ == "__main__":
    tiny = ROOT / ".cache" / "tiny"
    os.environ.setdefault("HF_HOME", str(ROOT / ".cache" / "hf"))
    if not (tiny / "model.safetensors").exists():
        from tests.tiny_model import make
        make(tiny)
    folder = pathlib.Path(tempfile.mkdtemp(prefix="leave-no-clue-"))
    print(len(build(folder)), "files in", folder)
    os.environ.update(SPACE_ID="test/leave-no-clue", NOCLUE_HOSTED_MODEL=str(tiny), GRADIO_SERVER_NAME="127.0.0.1", GRADIO_SERVER_PORT="7861")
    os.chdir(folder)
    sys.path[:] = [str(folder)] + [p for p in sys.path if pathlib.Path(p or ".").resolve() != ROOT]  # use only the built files
    for name in [n for n in sys.modules if n.split(".")[0] == "noclue"]:
        del sys.modules[name]
    runpy.run_path("app.py", run_name="__main__")
