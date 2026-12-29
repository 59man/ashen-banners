#!/usr/bin/env bash
# Builds the Rust core (rust/) for Linux and Windows into bin/, where bin/ashen.gdextension finds it. Both files are committed, so that
# playing needs no Rust. Needs: rustup with the target x86_64-pc-windows-gnu, and mingw-w64-gcc.
#   tools/build_rust.sh [linux|windows]    default: both
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$HOME/.cargo/bin:$PATH"
OLDEST_GLIBC=2.35 # Linux Mint 21, Ubuntu 22.04: a library that asks for a newer C library does not load there
what=${1:-both}
if [ "$what" != windows ]; then
	cargo build --release --locked --manifest-path rust/Cargo.toml --target x86_64-unknown-linux-gnu
	so=rust/target/x86_64-unknown-linux-gnu/release/libashen.so
	need=$(objdump -T "$so" | grep -oE 'GLIBC_[0-9.]+' | sed 's/GLIBC_//' | sort -Vu | tail -1)
	if [ "$(printf '%s\n' "$need" "$OLDEST_GLIBC" | sort -V | tail -1)" != "$OLDEST_GLIBC" ]; then
		echo "build_rust: libashen.so needs glibc $need, newer than $OLDEST_GLIBC: it would not load on an older Linux" >&2
		exit 1
	fi
	cp "$so" bin/.libashen.new && mv bin/.libashen.new bin/libashen.so # a new file: a running game keeps the old one
	echo "bin/libashen.so: $(stat -c %s bin/libashen.so) bytes, needs glibc $need"
fi
if [ "$what" != linux ]; then
	cargo build --release --locked --manifest-path rust/Cargo.toml --target x86_64-pc-windows-gnu
	cp rust/target/x86_64-pc-windows-gnu/release/ashen.dll bin/.ashen.new && mv bin/.ashen.new bin/ashen.dll
	echo "bin/ashen.dll: $(stat -c %s bin/ashen.dll) bytes"
fi
if [ "$what" = both ]; then # tools/selfcheck.sh compares it with the sources: nobody forgets to build both
	cat rust/Cargo.toml rust/Cargo.lock rust/src/*.rs | sha256sum | cut -d' ' -f1 >bin/built_from.txt
fi
