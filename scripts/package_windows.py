"""Assemble a portable Windows directory and ZIP from a validated build."""

import argparse
from pathlib import Path
import re
import shutil
import subprocess
import zipfile


SYSTEM_DLL = re.compile(
    r"^(?:api-ms-win-|ext-ms-win-|kernel32\.dll$|user32\.dll$|gdi32\.dll$|"
    r"advapi32\.dll$|shell32\.dll$|ole32\.dll$|oleaut32\.dll$|ws2_32\.dll$|"
    r"comdlg32\.dll$|comctl32\.dll$|shlwapi\.dll$|secur32\.dll$|bcrypt\.dll$|"
    r"crypt32\.dll$|ntdll\.dll$|rpcrt4\.dll$|msvcrt\.dll$|imm32\.dll$|"
    r"version\.dll$|winmm\.dll$|setupapi\.dll$|userenv\.dll$|dwmapi\.dll$|"
    r"uxtheme\.dll$|mswsock\.dll$|powrprof\.dll$|iphlpapi\.dll$|psapi\.dll$|"
    r"dbghelp\.dll$|bcryptprimitives\.dll$)", re.IGNORECASE)

REQUIRED_LICENSE_FILES = (
    "OpenBabel/COPYING",
    "boost/LICENSE",
    "boost-libs/LICENSE",
    "Eigen/COPYING.MPL2",
    "Eigen-MSYS2/COPYING.MPL2",
    "jsoncpp/LICENSE",
    "zlib/LICENSE",
    "gcc/COPYING3",
    "gcc/COPYING.RUNTIME",
    "libgcc/COPYING3",
    "libgcc/COPYING.RUNTIME",
    "libwinpthread/COPYING",
    "winpthreads/COPYING",
)
REQUIRED_PACKAGE_DOCUMENTS = (
    "README.md",
    "LICENSE",
    "CITATION.cff",
    "CHANGELOG.md",
    "THIRD_PARTY_NOTICES.md",
)


def missing_license_files(license_root: Path) -> list[str]:
    return [relative for relative in REQUIRED_LICENSE_FILES
            if not (license_root / relative).is_file()]


def missing_package_documents(source: Path) -> list[str]:
    return [relative for relative in REQUIRED_PACKAGE_DOCUMENTS
            if not (source / relative).is_file()]


def imports(binary: Path, objdump: str) -> list[str]:
    result = subprocess.run([objdump, "-p", str(binary)], check=True,
                            capture_output=True, text=True, encoding="utf-8",
                            errors="replace")
    return [match.group(1).strip() for match in
            re.finditer(r"^\s*DLL Name:\s*(\S+)\s*$", result.stdout, re.MULTILINE)]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--executable", type=Path, required=True)
    parser.add_argument("--openbabel-prefix", type=Path, required=True)
    parser.add_argument("--openbabel-source", type=Path, required=True)
    parser.add_argument("--eigen-source", type=Path, required=True)
    parser.add_argument("--compiler-bin", type=Path, required=True)
    parser.add_argument("--objdump", default="objdump")
    parser.add_argument("--pacman", default="pacman")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--zip", type=Path, required=True)
    args = parser.parse_args()

    source = args.source.resolve()
    prefix = args.openbabel_prefix.resolve()
    output = args.output.resolve()
    archive = args.zip.resolve()
    executable = args.executable.resolve()
    if output.exists() or archive.exists():
        raise SystemExit("Refusing to overwrite an existing package directory or ZIP")
    if not executable.is_file():
        raise SystemExit(f"Pharmer executable is missing: {executable}")
    missing_documents = missing_package_documents(source)
    if missing_documents:
        raise SystemExit(
            "Required package documents are missing: " + ", ".join(missing_documents))

    (output / "bin").mkdir(parents=True)
    (output / "python" / "pharmer").mkdir(parents=True)
    (output / "lib" / "openbabel" / "2.4.1").mkdir(parents=True)
    (output / "share" / "openbabel" / "2.4.1").mkdir(parents=True)
    licenses = output / "licenses"
    licenses.mkdir()
    shutil.copy2(executable, output / "bin" / "pharmer.exe")
    shutil.copytree(prefix / "lib" / "openbabel" / "2.4.1",
                    output / "lib" / "openbabel" / "2.4.1", dirs_exist_ok=True)
    shutil.copytree(prefix / "share" / "openbabel" / "2.4.1",
                    output / "share" / "openbabel" / "2.4.1", dirs_exist_ok=True)
    shutil.copytree(source / "pharmer", output / "python" / "pharmer",
                    dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))

    for file in REQUIRED_PACKAGE_DOCUMENTS:
        shutil.copy2(source / file, output / file)
    shutil.copytree(source / "docs", output / "docs",
                    ignore=shutil.ignore_patterns("development_plan.md"))
    shutil.copytree(source / "tests" / "fixtures", output / "examples")

    openbabel_license = args.openbabel_source / "COPYING"
    if not openbabel_license.is_file():
        raise SystemExit(f"Open Babel licence is missing: {openbabel_license}")
    (licenses / "OpenBabel").mkdir()
    shutil.copy2(openbabel_license, licenses / "OpenBabel" / "COPYING")
    source_copy = output / "sources" / "openbabel-2.4.1"
    shutil.copytree(args.openbabel_source, source_copy,
                    ignore=shutil.ignore_patterns(".git", "build", "_build",
                                                   "*.o", "*.obj", "*.dll", "*.a", "*.exe"))
    shutil.copytree(args.eigen_source, output / "sources" / "eigen-3.4.0",
                    ignore=shutil.ignore_patterns(".git", "build", "*.o", "*.obj"))
    shutil.copy2(source / "scripts" / "patch_openbabel2_windows.py",
                 output / "sources" / "patch_openbabel2_windows.py")
    shutil.copytree(source, output / "sources" / "pharmerportable",
                    ignore=shutil.ignore_patterns(".git", "build", "build-win",
                                                   "__pycache__", "*.pyc"))
    eigen_licenses = list(args.eigen_source.glob("COPYING*"))
    if not eigen_licenses:
        raise SystemExit("Eigen licence files are missing")
    (licenses / "Eigen").mkdir()
    for file in eigen_licenses:
        if file.is_file():
            shutil.copy2(file, licenses / "Eigen" / file.name)

    msys_prefix = args.compiler_bin.resolve().parent
    license_root = msys_prefix / "share" / "licenses"
    for name in ("boost", "boost-libs", "eigen", "jsoncpp", "zlib", "gcc",
                 "libgcc", "libwinpthread", "winpthreads"):
        package_licenses = license_root / name
        if package_licenses.is_dir():
            target_name = "Eigen-MSYS2" if name == "eigen" else name
            shutil.copytree(package_licenses, licenses / target_name)
    missing_licenses = missing_license_files(licenses)
    if missing_licenses:
        raise SystemExit(
            "Required third-party license files are missing from the package: "
            + ", ".join(missing_licenses))
    pacman = shutil.which(args.pacman) or args.pacman
    if not Path(pacman).is_file() and not shutil.which(pacman):
        raise SystemExit("pacman is required to record bundled dependency versions")
    installed = subprocess.run([pacman, "-Q"], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", check=True)
    package_lines = [line for line in installed.stdout.splitlines()
                     if line.startswith("mingw-w64-ucrt-x86_64-")]
    if not package_lines:
        raise SystemExit("Could not record installed MSYS2 UCRT64 package versions")
    (output / "BUILD_DEPENDENCIES.txt").write_text(
        "MSYS2 UCRT64 package versions used by this build:\n" +
        "\n".join(package_lines) + "\n", encoding="utf-8")

    launcher = output / "pharmer.cmd"
    launcher.write_text(
        '@echo off\r\n'
        'set "ROOT=%~dp0"\r\n'
        'set "PATH=%ROOT%bin;%ROOT%lib\\openbabel\\2.4.1;%PATH%"\r\n'
        'set "BABEL_LIBDIR=%ROOT%lib\\openbabel\\2.4.1"\r\n'
        'set "BABEL_DATADIR=%ROOT%share\\openbabel\\2.4.1"\r\n'
        '"%ROOT%bin\\pharmer.exe" %*\r\n', encoding="utf-8")

    # Bundle Pharmer/Open Babel and recursively resolved MinGW/UCRT/Boost DLLs.
    search_roots = [args.compiler_bin.resolve(), (prefix / "bin").resolve()]
    available: dict[str, Path] = {}
    for root in search_roots:
        for dll in root.rglob("*.dll"):
            available.setdefault(dll.name.lower(), dll)
    queue = [output / "bin" / "pharmer.exe"]
    for dll in (prefix / "bin").glob("*.dll"):
        target = output / "bin" / dll.name
        if not target.exists():
            shutil.copy2(dll, target)
        queue.append(target)
    copied: set[str] = set()
    while queue:
        binary = queue.pop()
        for name in imports(binary, args.objdump):
            key = name.lower()
            if SYSTEM_DLL.match(key) or key in copied:
                continue
            dependency = available.get(key)
            if dependency is None:
                raise SystemExit(f"Could not resolve non-system DLL {name}, imported by {binary}")
            copied.add(key)
            target = output / "bin" / dependency.name
            if not target.exists():
                shutil.copy2(dependency, target)
            queue.append(target)

    archive.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED,
                         compresslevel=8) as bundle:
        for file in output.rglob("*"):
            if file.is_file():
                bundle.write(file, file.relative_to(output).as_posix())
    print(f"Package directory: {output}")
    print(f"Portable ZIP: {archive} ({archive.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
