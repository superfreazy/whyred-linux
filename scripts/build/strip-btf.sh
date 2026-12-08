#!/bin/sh
# Strip the .BTF section from every compressed kernel module in a tree.
#
# Why: a kernel built with a *newer/older* pahole than the one that produced
# the modules rejects them at load time with
#     failed to validate module [x]: -22
# Stripping .BTF removes only debug type info; vermagic and behaviour are
# untouched. .BTF_ids (a 16-byte section) must be kept, it is not debug info.
#
# Needs a Linux host with: zstd, llvm-objcopy (or objcopy), readelf.
# The phone itself has none of these -- run this on a PC/VM, then copy back.
#
# Usage:
#   ./strip-btf.sh /path/to/7.0.14-sdm660          # in place
#   ./strip-btf.sh /path/to/7.0.14-sdm660 --check  # report only, no writes
set -eu

root=${1:?usage: $0 <modules-dir> [--check]}
mode=${2:-strip}
ZSTD=${ZSTD:-zstd}
OBJCOPY=${OBJCOPY:-llvm-objcopy}
READELF=${READELF:-llvm-readelf}

command -v "$ZSTD" >/dev/null || { echo "missing $ZSTD"; exit 1; }
command -v "$OBJCOPY" >/dev/null || { echo "missing $OBJCOPY"; exit 1; }

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

total=0
bad=0
for f in $(find "$root" -name '*.ko.zst' | sort); do
	total=$((total + 1))
	"$ZSTD" -dc "$f" > "$tmp/m.ko" 2>/dev/null || { echo "DECOMP-FAIL $f"; continue; }
	names=$("$READELF" -S "$tmp/m.ko" 2>/dev/null | sed -n 's/^ *\[ *[0-9]*\] *\([^ ]*\) .*/\1/p')
	case " $names " in
	*" .BTF "*)
		bad=$((bad + 1))
		if [ "$mode" = "--check" ]; then
			echo "HAS-BTF $f"
			continue
		fi
		"$OBJCOPY" --remove-section=.BTF "$tmp/m.ko"
		"$ZSTD" -q -f -19 -o "$f" "$tmp/m.ko"
		echo "STRIPPED $f"
		;;
	esac
done

echo "---"
echo "modules=$total with_btf=$bad"
[ "$bad" -eq 0 ] || [ "$mode" = "--check" ] || echo "done, re-run with --check to confirm 0"
