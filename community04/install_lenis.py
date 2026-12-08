"""Install the pinned official Lenis browser bundle before serving Pet Community.
Only public npm distribution assets are read; nothing from application environment
or the database is included in the download or exposed to the client.
"""
import base64
import hashlib
import io
import json
import tarfile
import urllib.request
from pathlib import Path

VERSION = "1.3.15"
BASE = "https://registry.npmjs.org/lenis"
FILES = {"package/dist/lenis.min.js":"lenis.min.js",
         "package/dist/lenis.css":"lenis.css",
         "package/LICENSE":"lenis.LICENSE.txt"}

def fetch(url, maximum):
    req = urllib.request.Request(url, headers={"User-Agent":"PetCommunity-Lenis/0.8.5"})
    with urllib.request.urlopen(req,timeout=12) as res:
        data=res.read(maximum+1)
        if len(data)>maximum:
            raise RuntimeError("Lenis package exceeded size limit")
        return data

def install():
    folder=Path(__file__).resolve().parent/"motion"
    folder.mkdir(exist_ok=True)
    metadata=json.loads(fetch(BASE+"/"+VERSION, 256000))
    if metadata["name"]!="lenis" or metadata["version"]!=VERSION:
        raise RuntimeError("Unexpected Lenis package version")
    tar_url=BASE+"/-/lenis-"+VERSION+".tgz"
    if metadata["dist"]["tarball"]!=tar_url:
        raise RuntimeError("Unexpected Lenis distribution URL")
    package=fetch(tar_url, 8000000)
    actual="sha512-"+base64.b64encode(hashlib.sha512(package).digest()).decode("ascii")
    if actual not in metadata["dist"]["integrity"].split():
        raise RuntimeError("Lenis distribution integrity check failed")
    with tarfile.open(fileobj=io.BytesIO(package),mode="r:gz") as archive:
        files={}
        for name,out in FILES.items():
            entry=archive.getmember(name)
            if not entry.isfile() or entry.size>500000:
                raise RuntimeError("Unexpected Lenis distribution file")
            f=archive.extractfile(entry)
            if f is None:raise RuntimeError("Missing Lenis asset")
            files[out]=f.read()
    if b"Lenis" not in files["lenis.min.js"] or b".lenis" not in files["lenis.css"]:
        raise RuntimeError("Invalid browser bundle")
    for out,body in files.items():
        dest=folder/out
        tmp=dest.with_suffix(dest.suffix+".tmp")
        tmp.write_bytes(body)
        tmp.replace(dest)
    print("LENIS ASSETS OK "+VERSION+"; verified npm SHA-512; local browser files",flush=True)
