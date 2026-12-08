# Windows quickstart

Download the [Windows x86-64 portable ZIP from the development
prerelease](https://github.com/arthuc01/pharmer/releases/download/v0.1.0-preview.1/pharmerportable-windows-x86_64.zip).
The package was built and tested by [Windows CI run
108](https://github.com/arthuc01/pharmer/actions/runs/48064133991), including
an extracted-package smoke test on a clean Windows runner with Pharmer DLL
lookup restricted to the package and Windows system directory. The ZIP is
20,470,039 bytes; SHA-256:
`78d0094633336a7282f7d0a28072fbbdc7ee63ceda38b35646522fbaebbfd2cc`.
This is a development prerelease, not a stable release.

Use the downloaded release ZIP:

1. Extract it to a writable folder, such as `C:\PharmerPortable`. The Python
   API supports package folders with spaces and non-ASCII characters by using
   a temporary ASCII drive alias for Open Babel's runtime data. The native
   `pharmer.cmd` launcher still requires an ASCII-only package path.
2. Install ordinary Python 3.9 or later if it is not already present; no
   Python packages are required.
3. Put the input SDF in a writable working folder. Add the ZIP's `python`
   folder to `PYTHONPATH`, or add it in your script with `sys.path`. Input
   file names may contain spaces and non-ASCII characters.
4. Create a database and search with:

```python
import sys
sys.path.insert(0, r"C:\PharmerPortable\python")
from pharmer import Pharmer

engine = Pharmer()  # discovers bin\pharmer.exe beside python\pharmer
engine.create_database(r"C:\data\library.sdf", r"C:\data\library_db", threads=4)
query = engine.generate_pharmacophore(
    r"C:\data\known_ligand.sdf", r"C:\data\query.json")
hits = engine.search(r"C:\data\library_db", query,
                     threads=4, export=r"C:\data\hits.sdf")
print(len(hits), hits[:3])
```

Database creation can take time and uses the original Pharmer feature
perception/indexing path. Keep each database with the platform and Pharmer
build that created it. The ZIP contains Open Babel 2.4.1 runtime data and DLLs;
users do not need Conda, Docker, WSL, or a compiler.
