#!/usr/bin/env python3
"""Rewrite the kernel cmdline inside an Android boot image (header v0).

Why this is needed: postmarketOS boot images carry the *filesystem UUIDs of the
machine they were built on*:

    pmos_boot_uuid=<uuid> pmos_root_uuid=<uuid>

Flash such an image on another phone and the initramfs cannot find its root
filesystem. You must replace those two values with your own (see `blkid`).

Usage:
  ./set-cmdline.py boot.img --print
  ./set-cmdline.py boot.img --boot-uuid 1234-ABCD --root-uuid 1111... -o boot-mine.img
  ./set-cmdline.py boot.img --cmdline "quiet splash ..." -o boot-mine.img

Requires: python3 only.
"""
import argparse
import re
import struct
import sys

MAGIC = b"ANDROID!"
CMDLINE_OFF = 64
CMDLINE_LEN = 512


def read_header(data):
    if data[:8] != MAGIC:
        sys.exit("not an Android boot image")
    return data[:struct.unpack("<I", data[36:40])[0]]


def get_cmdline(header):
    return header[CMDLINE_OFF:CMDLINE_OFF + CMDLINE_LEN].split(b"\x00")[0].decode()


def set_kv(cmdline, key, value):
    pat = re.compile(r"(\b%s=)(\S+)" % re.escape(key))
    if pat.search(cmdline):
        return pat.sub(lambda m: m.group(1) + value, cmdline)
    return (cmdline + " " + key + "=" + value).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("--print", action="store_true", help="print the current cmdline and exit")
    ap.add_argument("--cmdline", help="replace the whole cmdline")
    ap.add_argument("--boot-uuid", help="new value for pmos_boot_uuid")
    ap.add_argument("--root-uuid", help="new value for pmos_root_uuid")
    ap.add_argument("-o", "--output")
    args = ap.parse_args()

    data = bytearray(open(args.image, "rb").read())
    header = read_header(bytes(data))
    old = get_cmdline(header)

    if args.print:
        print(old)
        return 0

    if args.cmdline:
        new = args.cmdline
    else:
        if not (args.boot_uuid or args.root_uuid):
            sys.exit("nothing to do: pass --cmdline, --boot-uuid/--root-uuid, or --print")
        new = old
        if args.boot_uuid:
            new = set_kv(new, "pmos_boot_uuid", args.boot_uuid)
        if args.root_uuid:
            new = set_kv(new, "pmos_root_uuid", args.root_uuid)

    raw = new.encode()
    if len(raw) > CMDLINE_LEN - 1:
        sys.exit("cmdline too long (%d > %d bytes)" % (len(raw), CMDLINE_LEN - 1))

    data[CMDLINE_OFF:CMDLINE_OFF + CMDLINE_LEN] = raw.ljust(CMDLINE_LEN, b"\x00")
    out = args.output or args.image
    open(out, "wb").write(bytes(data))
    print("old: %s" % old)
    print("new: %s" % new)
    print("wrote %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
