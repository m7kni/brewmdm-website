#!/usr/bin/env bash
set -euo pipefail

# The ARC workflow asserts this Just version.
version=1.58.0
tools="${XDG_CACHE_HOME:-$HOME/.cache}/cursor-tools/just-$version"
if [[ ! -x "$tools/just" ]]; then
    architecture=$(uname -m)
    case "$architecture" in
        x86_64) checksum=4a5cc2f53e6f0f8c59092a6cc38291eb729d46a7dd95d3ae582008881b84931d ;;
        aarch64) checksum=748237128c4c40cbdabc65e841d05ceba13cc23a91eaba395495894c1d9764df ;;
        *) printf 'Cursor Cloud requires Linux amd64 or arm64\n' >&2; exit 1 ;;
    esac
    (
        mkdir -p "$tools"
        stage=$(mktemp -d "$tools/install.XXXXXXXX")
        trap 'rm -rf -- "$stage"' EXIT
        archive="just-$version-$architecture-unknown-linux-musl.tar.gz"
        curl -qfsSL --retry 2 --proto '=https' --proto-redir '=https' \
            -o "$stage/$archive" "https://github.com/casey/just/releases/download/$version/$archive"
        cd "$stage"
        printf '%s  %s\n' "$checksum" "$archive" | sha256sum --check --strict -
        tar -xzf "$archive" just
        mv -f just "$tools/just"
    )
fi

export PATH="$tools:$PATH"
test "$(just --version)" = "just $version"
exec just "$@"
