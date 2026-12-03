# Windows quickstart

The dependency-closed ZIP is assembled by the Windows CI workflow, but that
workflow has not yet run on GitHub Actions and no stable release has been
published. The same ZIP layout passed a local smoke test with Pharmer DLL
lookup restricted to the extracted package and Windows system directory.

Use the ZIP artifact from a successful Windows CI run:

1. Extract it to a writable folder with an ASCII-only path, such as
   `C:\PharmerPortable`. Open Babel 2.4.1 cannot resolve its runtime data
   under a non-ASCII package path.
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
