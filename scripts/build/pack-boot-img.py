#!/usr/bin/env python3
"""Assemble an Android boot image (header v0) for whyred.

Layout produced (this is what aboot on whyred expects):

    [ 1 page header ][ gzip(Image) + appended DTB ][ initramfs ][ padding ]
      page_size        kernel field (page aligned)  ramdisk field

The header is taken from a template image (the stock one), so cmdline,
addresses and page size stay exactly as the device shipped them; only
kernel_size / ramdisk_size are updated. Forgetting to update kernel_size
makes aboot truncate the appended DTB and misplace the ramdisk -- this is
the single most common way to produce an unbootable image.

Usage:
  ./pack-boot-img.py --template stock-boot.img \
                     --image arch/arm64/boot/Image \
                     --dtb qcom/sdm636-xiaomi-whyred.dtb \
                     --initramfs initramfs.cpio.zst \
                     -o boot-new.img

  # kernel only (keep the template's ramdisk, e.g. after a module change)
  ./pack-boot-img.py --template stock-boot.img --image Image --dtb x.dtb \
                     --keep-ramdisk -o boot-new.img

Requires: python3, gzip (for the kernel stream).
"""
import argparse
import struct
import subprocess
import sys
import tempfile

MAGIC = b"ANDROID!"


def align(n, page):
    return (n + page - 1) // page * page


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", required=True, help="existing boot.img to take the header from")
    ap.add_argument("--image", required=True, help="uncompressed arm64 Image")
    ap.add_argument("--dtb", required=True, help="device tree blob to append to the kernel")
    ap.add_argument("--initramfs", help="compressed cpio (gzip/zstd/xz) to use as ramdisk")
    ap.add_argument("--keep-ramdisk", action="store_true",
                    help="reuse the template's ramdisk instead of --initramfs")
    ap.add_argument("-o", "--output", required=True)
    args = ap.parse_args()

    tpl = open(args.template, "rb").read()
    if tpl[:8] != MAGIC:
        sys.exit("template is not an Android boot image")
    page = struct.unpack("<I", tpl[36:40])[0]
    if page not in (2048, 4096, 8192, 16384):
        sys.exit("unexpected page size %d" % page)
    old_kernel_size = struct.unpack("<I", tpl[8:12])[0]
    old_ramdisk_size = struct.unpack("<I", tpl[16:20])[0]

    if args.initramfs:
        ramdisk = open(args.initramfs, "rb").read()
    elif args.keep_ramdisk:
        r_off = page + align(old_kernel_size, page)
        ramdisk = tpl[r_off:r_off + old_ramdisk_size]
    else:
        sys.exit("--initramfs or --keep-ramdisk is required")

    with tempfile.NamedTemporaryFile() as tf:
        img = open(args.image, "rb").read()
        tf.write(img)
        tf.flush()
        # -n: no name/timestamp, -9: max; the whyred stock image uses exactly this
        kstream = subprocess.run(["gzip", "-n", "-9", "-c", tf.name],
                                 capture_output=True, check=True).stdout

    dtb = open(args.dtb, "rb").read()
    if dtb[:4] != b"\xd0\x0d\xfe\xed":
        sys.exit("dtb magic mismatch")
    kernel = kstream + dtb

    header = bytearray(tpl[:page])
    struct.pack_into("<I", header, 8, len(kernel))
    struct.pack_into("<I", header, 16, len(ramdisk))

    out = bytes(header)
    out += kernel + b"\x00" * (align(len(kernel), page) - len(kernel))
    out += ramdisk + b"\x00" * (align(len(ramdisk), page) - len(ramdisk))

    open(args.output, "wb").write(out)
    print("page=%d kernel_field=%d (gzip %d + dtb %d) ramdisk=%d total=%d"
          % (page, len(kernel), len(kstream), len(dtb), len(ramdisk), len(out)))
    print("wrote %s" % args.output)


if __name__ == "__main__":
    main()
