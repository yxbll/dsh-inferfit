"""Assemble the public, source-only Linux helper in memory, on demand."""
import io
from functools import lru_cache
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent

@lru_cache(maxsize=1)
def program_bytes():
    buf=io.BytesIO()
    vendor=ROOT/"vendor"
    with ZipFile(buf,"w",compression=ZIP_DEFLATED) as out:
        for source in sorted((vendor/"inferfit").glob("*.py")):
            out.write(source,"inferfit/"+source.name)
        for name in ("LICENSE","inferfit/memory_kernel.c"):
            out.write(vendor/name,name)
        out.write(ROOT/"multistep.py","multistep.py")
        out.writestr("__main__.py", (vendor/"__main__.py").read_bytes())
    return buf.getvalue()
