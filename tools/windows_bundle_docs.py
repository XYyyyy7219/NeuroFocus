"""Add the offline quick guide and the installed runtimes' notices to an onedir build."""
from importlib.metadata import distribution
from pathlib import Path
from shutil import copyfile
import sys


def include_docs(bundle):
    root = Path(__file__).resolve().parents[1]
    if not (bundle/"NeuroFocus.exe").is_file() or not (bundle/"_internal").is_dir():
        raise ValueError("Expected a completed NeuroFocus onedir build")
    notices = bundle/"licenses"
    notices.mkdir(exist_ok=True)
    for name in ("LGPL-3.0.txt","GPL-3.0.txt","运行库说明.md"):
        copyfile(root/"docs/distribution"/name,notices/name)
    copyfile(Path(sys.base_prefix)/"LICENSE.txt",notices/"Python-LICENSE.txt")
    package = distribution("PyInstaller")
    source = next(f for f in package.files if f.as_posix().endswith(".dist-info/licenses/COPYING.txt"))
    copyfile(package.locate_file(source),notices/"PyInstaller-COPYING.txt")
    copyfile(root/"docs/distribution/快速开始.md",bundle/"快速开始.md")


if __name__=="__main__":
    include_docs(Path(sys.argv[1]))
