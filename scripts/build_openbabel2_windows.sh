#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
deps_dir="${repo_root}/build/deps"
source_dir="${deps_dir}/openbabel-2.4.1-src"
eigen_dir="${deps_dir}/eigen-3.4.0"
install_dir="${deps_dir}/openbabel-2.4.1"

mkdir -p "${deps_dir}"
git init "${source_dir}"
git -C "${source_dir}" remote add origin https://github.com/openbabel/openbabel.git
git -C "${source_dir}" fetch --depth 1 origin 701f6049c483b1349118c2ff736a7f609a84dedd
git -C "${source_dir}" checkout --detach FETCH_HEAD
git init "${eigen_dir}"
git -C "${eigen_dir}" remote add origin https://gitlab.com/libeigen/eigen.git
git -C "${eigen_dir}" fetch --depth 1 origin 3147391d946bb4b6c68edd901f2add6ac1f31f8c
git -C "${eigen_dir}" checkout --detach FETCH_HEAD

# Compatibility-only edits for modern CMake/GCC and MinGW are checked against
# the exact pinned source before being applied.
python "${repo_root}/scripts/patch_openbabel2_windows.py" "${source_dir}"

cmake -S "${source_dir}" -B "${deps_dir}/openbabel-build" -G Ninja \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \
  -DCMAKE_INSTALL_PREFIX="${install_dir}" \
  -DEIGEN3_INCLUDE_DIR="${eigen_dir}" \
  -DBUILD_GUI=OFF -DENABLE_TESTS=OFF -DWITH_INCHI=OFF \
  -DPYTHON_BINDINGS=OFF -DPERL_BINDINGS=OFF -DRUBY_BINDINGS=OFF
cmake --build "${deps_dir}/openbabel-build" --parallel 2
cmake --install "${deps_dir}/openbabel-build"

pkgconfig_dir="$(dirname "$(find "${install_dir}" -name openbabel-2.0.pc -print -quit)")"
if [[ ! -f "${pkgconfig_dir}/openbabel-2.0.pc" ]]; then
  echo "Open Babel 2 pkg-config file was not installed" >&2
  exit 1
fi
printf 'OPENBABEL2_PREFIX=%s\nOPENBABEL2_PKGCONFIG=%s\n' \
  "${install_dir}" "${pkgconfig_dir}"
