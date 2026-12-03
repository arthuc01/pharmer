"""Run a packaged Windows Pharmer with PATH restricted to the extracted ZIP."""

import math
import os
from pathlib import Path
import shutil
import tempfile

from pharmer import Pharmer


executable = Path(os.environ["PHARMER_EXECUTABLE"]).resolve()
bundle = executable.parent.parent
system_root = Path(os.environ["SystemRoot"])
os.environ["PATH"] = os.pathsep.join((str(executable.parent),
                                      str(system_root / "System32")))
os.environ.pop("BABEL_LIBDIR", None)
os.environ.pop("BABEL_DATADIR", None)
os.environ.pop("PHARMER_EXECUTABLE", None)

engine = Pharmer()
fixture = bundle / "examples" / "phenol.sdf"
with tempfile.TemporaryDirectory(prefix="pharmer isolated ") as temporary:
    work = Path(temporary)
    input_file = work / "phenol Δ source.sdf"
    shutil.copyfile(fixture, input_file)
    query_path = work / "query.json"
    query = engine.generate_pharmacophore(input_file, query_path)
    database = work / "database"
    engine.create_database(input_file, database)
    hits = engine.search(database, query, export=work / "hits.sdf")
    assert len(hits) == 1, hits
    assert hits[0].molecule_id == 0
    assert math.isclose(hits[0].rmsd, 0.00042719606, abs_tol=1e-8)
    assert (work / "hits.sdf").is_file()
print("portable Windows ZIP smoke test passed")
