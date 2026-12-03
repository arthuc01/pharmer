"""Standard-library interface to the Pharmer command-line engine."""

from __future__ import annotations

import csv
import ctypes
import json
import math
import os
from pathlib import Path
import shutil
import string
import subprocess
import tempfile
from dataclasses import dataclass
from typing import Any, Iterable, Optional, Union
import weakref

__version__ = "0.1.0-dev"


class PharmerError(RuntimeError):
    """A Pharmer command failed; stdout and stderr are retained on the error."""

    def __init__(self, message: str, *, stdout: str = "", stderr: str = ""):
        super().__init__(message)
        self.stdout = stdout
        self.stderr = stderr


class PharmerTimeoutError(PharmerError):
    """A Pharmer command exceeded its configured timeout."""


@dataclass(frozen=True)
class SearchHit:
    rank: int
    rmsd: float
    molecular_weight: float
    rotatable_bonds: int
    molecule_name: str
    molecule_id: int
    conformer_location: int

class Pharmacophore:
    """Pharmer JSON query. Coordinates use the same units as the input ligand."""

    def __init__(self, points: Optional[Iterable[dict[str, Any]]] = None):
        self.points = [dict(point) for point in (points or [])]

    def add_feature(
        self,
        name: str,
        *,
        x: float,
        y: float,
        z: float,
        radius: float = 0.1,
        size: int = 1,
        vector: Optional[Union[dict[str, float], Iterable[dict[str, float]]]] = None,
    ) -> None:
        if not isinstance(name, str) or not name.strip():
            raise ValueError("feature name must be a non-empty string")
        point = {"name": name, "x": x, "y": y, "z": z, "radius": radius, "size": size}
        self.points.append(point)
        if vector is not None:
            vectors = [vector] if isinstance(vector, dict) else list(vector)
            point["vector"] = vectors
            point["vector_on"] = True

    def validate(self) -> None:
        if len(self.points) < 3:
            raise ValueError("Pharmer requires at least three pharmacophore points")
        usable_points = 0
        for i, point in enumerate(self.points):
            if not isinstance(point, dict):
                raise ValueError(f"point {i} must be an object")
            if not isinstance(point.get("name"), str) or not point["name"].strip():
                raise ValueError(f"point {i} requires a non-empty name")
            for axis in ("x", "y", "z"):
                value = point.get(axis)
                if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                    raise ValueError(f"point {i} requires a finite numeric {axis} coordinate")
            radius = point.get("radius", 0.1)
            if isinstance(radius, bool) or not isinstance(radius, (int, float)) or not math.isfinite(radius) or radius <= 0:
                raise ValueError(f"point {i} radius must be finite and greater than zero")
            if "size" in point and (isinstance(point["size"], bool)
                                     or not isinstance(point["size"], int)
                                     or point["size"] < 0):
                raise ValueError(f"point {i} size must be a non-negative integer")
            for bound in ("minsize", "maxsize"):
                if bound in point and (isinstance(point[bound], bool)
                                       or not isinstance(point[bound], int)
                                       or point[bound] < 0):
                    raise ValueError(f"point {i} {bound} must be a non-negative integer")
            if ("minsize" in point and "maxsize" in point
                    and point["minsize"] > point["maxsize"]):
                raise ValueError(f"point {i} minsize cannot exceed maxsize")
            for boolean_field in ("enabled", "vector_on"):
                if boolean_field in point and not isinstance(point[boolean_field], bool):
                    raise ValueError(f"point {i} {boolean_field} must be a boolean")
            requirement = point.get("requirement", "required")
            if requirement != "required":
                raise ValueError(
                    "this wrapper supports required points only; the native JSON reader "
                    "does not reliably restore optional/not-present requirements")
            if (point.get("enabled", True)
                    and point["name"] != "ExclusionSphere"):
                usable_points += 1
            for key in ("vector", "svector"):
                if key not in point:
                    continue
                vectors = point[key]
                if key == "vector":
                    if not isinstance(vectors, list):
                        raise ValueError(f"point {i} vector must be an array")
                else:
                    vectors = [vectors]
                for vector_index, vector in enumerate(vectors):
                    if not isinstance(vector, dict):
                        raise ValueError(f"point {i} {key}[{vector_index}] must be an object")
                    for axis in ("x", "y", "z"):
                        value = vector.get(axis)
                        if (isinstance(value, bool) or not isinstance(value, (int, float))
                                or not math.isfinite(value)):
                            raise ValueError(
                                f"point {i} {key}[{vector_index}] requires finite numeric {axis}")
        if usable_points < 3:
            raise ValueError("Pharmer requires at least three enabled feature points")

    @classmethod
    def load(cls, path: Union[str, os.PathLike[str]]) -> "Pharmacophore":
        with open(path, "r", encoding="utf-8") as stream:
            data = json.load(stream)
        if not isinstance(data, dict) or not isinstance(data.get("points"), list):
            raise ValueError("Pharmer JSON must contain a top-level points array")
        query = cls(data["points"])
        query.validate()
        return query

    def save(self, path: Union[str, os.PathLike[str]]) -> Path:
        self.validate()
        destination = Path(path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("w", encoding="utf-8", newline="\n") as stream:
            json.dump({"points": self.points}, stream, indent=2, allow_nan=False)
            stream.write("\n")
        return destination


class Pharmer:
    """Run the Pharmer executable without third-party Python dependencies."""

    def __init__(self, executable: Optional[Union[str, os.PathLike[str]]] = None,
                 timeout: Optional[float] = None):
        candidate = executable or os.environ.get("PHARMER_EXECUTABLE")
        if candidate is None:
            package_root = Path(__file__).resolve().parent.parent
            distribution_root = package_root.parent if package_root.name == "python" else package_root
            for name in ("pharmer.exe", "pharmer"):
                bundled = distribution_root / "bin" / name
                if bundled.is_file():
                    candidate = bundled
                    break
        if candidate is None:
            candidate = shutil.which("pharmer") or shutil.which("pharmer.exe")
        if candidate is None:
            raise FileNotFoundError("Could not find Pharmer; pass executable= or set PHARMER_EXECUTABLE")
        self.executable = str(candidate)
        self._bundle_root = None
        self._package_root = None
        self._bundle_alias = None
        executable_path = Path(self.executable).resolve()
        if executable_path.parent.name.lower() == "bin":
            self._package_root = executable_path.parent.parent
            self._bundle_root = self._package_root
            if os.name == "nt" and not str(self._package_root).isascii():
                self._bundle_root, device, target = _windows_ascii_alias(self._package_root)
                self._bundle_alias = weakref.finalize(
                    self, _remove_windows_alias, device, target)
                self.executable = str(self._bundle_root / "bin" / executable_path.name)
        self.timeout = timeout

    def _environment(self) -> dict[str, str]:
        environment = os.environ.copy()
        if self._bundle_root is None:
            return environment
        binary_dir = self._bundle_root / "bin"
        plugin_dir = self._bundle_root / "lib" / "openbabel" / "2.4.1"
        data_dir = self._bundle_root / "share" / "openbabel" / "2.4.1"
        environment["PATH"] = os.pathsep.join(
            [str(binary_dir), str(plugin_dir), environment.get("PATH", "")])
        if plugin_dir.is_dir():
            # Open Babel 2 reads these variables through narrow CRT calls.
            environment["BABEL_LIBDIR"] = str(plugin_dir)
        if data_dir.is_dir():
            environment["BABEL_DATADIR"] = str(data_dir)
        return environment

    def _path_arg(self, path: Union[str, os.PathLike[str]]) -> Union[str, os.PathLike[str]]:
        if self._bundle_root is not None:
            resolved = Path(path).resolve()
            if self._package_root is not None:
                try:
                    relative = resolved.relative_to(self._package_root)
                except ValueError:
                    pass
                else:
                    return self._bundle_root / relative
            return resolved
        return path

    def close(self) -> None:
        """Release a temporary Windows drive alias, if this package needs one."""
        if self._bundle_alias is not None and self._bundle_alias.alive:
            self._bundle_alias()

    def _run(self, args: Iterable[Union[str, os.PathLike[str]]], timeout: Optional[float] = None) -> subprocess.CompletedProcess[str]:
        working_directory = self._bundle_root
        try:
            result = subprocess.run(
                [self.executable, *map(os.fspath, args)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=self._environment(),
                cwd=working_directory,
                timeout=self.timeout if timeout is None else timeout,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise PharmerTimeoutError(
                f"Pharmer exceeded timeout {exc.timeout} seconds",
                stdout=_decode(exc.stdout), stderr=_decode(exc.stderr),
            ) from exc
        except FileNotFoundError as exc:
            raise PharmerError(
                f"Could not launch Pharmer executable {self.executable!r} "
                f"from working directory {str(working_directory)!r}: {exc}"
            ) from exc
        if result.returncode:
            detail = result.stderr.strip() or result.stdout.strip() or f"exit code {result.returncode}"
            raise PharmerError(f"Pharmer failed: {detail}", stdout=result.stdout, stderr=result.stderr)
        return result

    def capabilities(self) -> dict[str, Any]:
        """Return commands and options advertised by this executable's help."""
        try:
            help_text = self._run(["--help"]).stdout
        except PharmerError as exc:
            # This bundled 2015 command-line parser prints help to stderr and
            # returns a non-zero status, so accept that observed help response.
            help_text = exc.stdout + "\n" + exc.stderr
            if "USAGE:" not in help_text:
                raise
        commands = tuple(command for command in ("pharma", "dbcreate", "dbsearch") if command in help_text)
        options = tuple(line.strip().split("=")[0].split()[0] for line in help_text.splitlines()
                        if line.strip().startswith(("-", "--")))
        return {"commands": commands, "options": options,
                "wrapper_version": __version__, "native_version": None}

    def generate_pharmacophore(self, input_file: Union[str, os.PathLike[str]],
                               output: Union[str, os.PathLike[str]], timeout: Optional[float] = None) -> Pharmacophore:
        self._run(["pharma", "-in", self._path_arg(input_file),
                   "-out", self._path_arg(output)], timeout)
        return Pharmacophore.load(output)

    def create_database(self, input_file: Union[str, os.PathLike[str]],
                        database: Union[str, os.PathLike[str]], *, threads: int = 1,
                        timeout: Optional[float] = None) -> str:
        _positive_int(threads, "threads")
        result = self._run(["dbcreate", "-dbdir", self._path_arg(database),
                            "-in", self._path_arg(input_file),
                            "-nthreads", str(threads)], timeout)
        return result.stdout

    def search(self, database: Union[str, os.PathLike[str]],
               query: Union[Pharmacophore, str, os.PathLike[str]], *, threads: int = 1,
               max_rmsd: Optional[float] = None, sort_by_rmsd: bool = True,
               export: Optional[Union[str, os.PathLike[str]]] = None,
               timeout: Optional[float] = None) -> list[SearchHit]:
        _positive_int(threads, "threads")
        if max_rmsd is not None and (not math.isfinite(max_rmsd) or max_rmsd < 0):
            raise ValueError("max_rmsd must be finite and non-negative")
        with tempfile.TemporaryDirectory(prefix="pharmer-query-") as temp_dir:
            if isinstance(query, Pharmacophore):
                query_path = query.save(Path(temp_dir) / "query.json")
            else:
                query_path = self._path_arg(query)
            args: list[Union[str, os.PathLike[str]]] = ["dbsearch", "-dbdir",
                self._path_arg(database), "-in", query_path, "-nthreads", str(threads)]
            if sort_by_rmsd:
                args.append("-sort-rmsd")
            if max_rmsd is not None:
                args.extend(["-max-rmsd", str(max_rmsd)])
            export_path = Path(export) if export is not None else None
            if export_path is not None and export_path.suffix.lower() not in (".csv", ".sdf", ".txt", ".gz"):
                raise ValueError("export must use .csv, .sdf, .txt, or .gz")
            if export_path is not None and export_path.suffix.lower() != ".csv":
                args.extend(["-out", self._path_arg(export_path)])
            output = self._run(args, timeout).stdout
        hits = _parse_hits(output)
        if export_path is not None and export_path.suffix.lower() == ".csv":
            export_path.parent.mkdir(parents=True, exist_ok=True)
            with export_path.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(("rank", "rmsd", "molecular_weight", "rotatable_bonds",
                                 "molecule_name", "molecule_id", "conformer_location"))
                for hit in hits:
                    writer.writerow((hit.rank, hit.rmsd, hit.molecular_weight,
                                     hit.rotatable_bonds, hit.molecule_name,
                                     hit.molecule_id, hit.conformer_location))
        return hits


def _positive_int(value: int, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be a positive integer")


def _parse_hits(output: str) -> list[SearchHit]:
    hits = []
    for row in csv.reader(output.splitlines()):
        if len(row) < 7:
            continue
        try:
            rank = int(row[0])
            hits.append(SearchHit(rank, float(row[1]), float(row[2]), int(row[3]),
                                  ",".join(row[4:-2]), int(row[-2]), int(row[-1])))
        except ValueError:
            continue
    return hits


def _decode(value: Any) -> str:
    if value is None:
        return ""
    return value.decode("utf-8", errors="replace") if isinstance(value, bytes) else str(value)


def _remove_windows_alias(device: str, target: str) -> None:
    """Release a temporary ASCII drive alias for a Unicode package path."""
    try:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        define = kernel32.DefineDosDeviceW
        define.argtypes = [ctypes.c_ulong, ctypes.c_wchar_p, ctypes.c_wchar_p]
        define.restype = ctypes.c_int
        define(0x1 | 0x2 | 0x4 | 0x8, device, target)
    except (AttributeError, OSError):
        pass


def _windows_ascii_alias(path: Path) -> tuple[Path, str, str]:
    """Expose a Unicode package directory through a temporary drive letter."""
    if not path.drive or path.drive.startswith("\\\\"):
        raise OSError("Unicode Pharmer package paths must be on a local drive")
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.GetLogicalDrives.restype = ctypes.c_ulong
    define = kernel32.DefineDosDeviceW
    define.argtypes = [ctypes.c_ulong, ctypes.c_wchar_p, ctypes.c_wchar_p]
    define.restype = ctypes.c_int

    # DefineDosDeviceW receives an NT path when DDD_RAW_TARGET_PATH is set;
    # normalize separators because MSYS2's UCRT Python can preserve forward
    # slashes in otherwise valid Windows paths.
    target = "\\??\\" + str(path).replace("/", "\\")
    occupied = kernel32.GetLogicalDrives()
    flags = 0x1 | 0x8  # DDD_RAW_TARGET_PATH | DDD_NO_BROADCAST_SYSTEM
    for letter in reversed(string.ascii_uppercase):
        if occupied & (1 << (ord(letter) - ord("A"))):
            continue
        device = f"{letter}:"
        if define(flags, device, target):
            return Path(f"{letter}:\\"), device, target
    raise OSError("Could not create a temporary drive alias for the Pharmer package")


__all__ = ["Pharmer", "Pharmacophore", "SearchHit", "PharmerError", "PharmerTimeoutError"]
