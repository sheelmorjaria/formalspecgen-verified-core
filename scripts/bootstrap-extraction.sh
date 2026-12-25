#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
python=${PYTHON_BIN:-python3}
pin() { "$python" -c 'import json,sys; print(json.load(open(sys.argv[1]))[sys.argv[2]])' verification/toolchain-pins.json "$1"; }
verify() { "$python" -c 'import hashlib,sys; assert hashlib.file_digest(open(sys.argv[1], "rb"), "sha256").hexdigest()==sys.argv[2], "download digest mismatch"' "$1" "$2"; }
mkdir -p tools artifacts
export OPAMROOT="$root/tools/opam-root"
export PATH="$HOME/.cargo/bin:$PATH"
export RUSTUP_NO_UPDATE_CHECK=1
jobs=${FSG_BUILD_JOBS:-8}

if [[ ! -x tools/opam ]]; then
  curl -fL --retry 3 "https://github.com/ocaml/opam/releases/download/$(pin opam)/opam-$(pin opam)-x86_64-linux" -o tools/opam
  chmod +x tools/opam
fi
verify tools/opam "$(pin opam_sha256)"
if [[ ! -e $OPAMROOT/config ]]; then
  tools/opam init --bare --no-setup --yes
fi
if [[ ! -x $OPAMROOT/claims-extraction/bin/ocaml ]]; then
  tools/opam switch create claims-extraction "ocaml-base-compiler.$(pin ocaml)" --jobs="$jobs" --yes
fi
mapfile -t ocaml_packages < <("$python" -c 'import json; print("\n".join(k+"."+v for k,v in json.load(open("verification/ocaml-dependencies.json")).items()))')
tools/opam install --switch claims-extraction --yes --jobs="$jobs" "${ocaml_packages[@]}"

checkout() {
  local destination=$1 url=$2 revision=$3
  if [[ ! -d $destination/.git ]]; then
    git clone --no-checkout "$url" "$destination"
    git -C "$destination" checkout --detach "$revision"
  fi
  [[ $(git -C "$destination" rev-parse HEAD) == "$revision" ]]
  git -C "$destination" diff --exit-code HEAD
}
checkout tools/aeneas https://github.com/AeneasVerif/aeneas.git "$(pin aeneas)"
checkout tools/aeneas/charon https://github.com/AeneasVerif/charon.git "$(pin charon)"
git -C tools/aeneas/charon submodule update --init --recursive

RUSTUP_HOME="$root/tools/rustup" rustup set auto-self-update disable
RUSTUP_HOME="$root/tools/rustup" rustup toolchain install "$(pin charon_rust)" \
  --profile minimal --component rustc-dev,rust-src,llvm-tools
RUSTUP_HOME="$root/tools/rustup" RUSTUP_TOOLCHAIN="$(pin charon_rust)" \
  CARGO_HOME="$root/tools/cargo-home" CARGO_BUILD_JOBS="$jobs" \
  cargo build --locked --release --manifest-path tools/aeneas/charon/charon/Cargo.toml --bin charon --bin charon-driver
make -C tools/aeneas/charon charon-ml/src/CharonVersion.ml
(cd tools/aeneas/src && "$root/tools/opam" exec --switch claims-extraction -- dune build -j "$jobs" main.exe)

lean_version=$(pin lean)
lean_dir="$root/tools/lean-${lean_version#v}-linux"
if [[ ! -x $lean_dir/bin/lean ]]; then
  archive="$root/tools/lean-$lean_version-linux.tar.zst"
  curl -fL --retry 3 "https://github.com/leanprover/lean4/releases/download/$lean_version/lean-${lean_version#v}-linux.tar.zst" -o "$archive"
  verify "$archive" "$(pin lean_archive_sha256)"
  tar --zstd -xf "$archive" -C tools
fi
export PATH="$lean_dir/bin:$PATH"
(cd tools/aeneas/backends/lean && lake exe cache get && lake build Aeneas)
# Share the pinned backend dependencies rather than fetching duplicate worktrees.
mkdir -p verification/extracted/.lake
if [[ ! -e verification/extracted/.lake/packages ]]; then
  ln -s ../../../tools/aeneas/backends/lean/.lake/packages verification/extracted/.lake/packages
fi
(cd verification/extracted && lake env lean --version)
echo 'Pinned extraction tools are ready.'
