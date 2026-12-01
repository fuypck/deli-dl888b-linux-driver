# Deli DL-888B(NEW) Linux CUPS driver

[中文完整文档 / Chinese troubleshooting and setup guide](README.zh-CN.md)

A small, unofficial PDF-to-TSPL CUPS filter for the Deli (得力) DL-888B(NEW) thermal label printer. Tested on Kali Linux with a Windows shared printer, firmware Boot 2.10 / Soft 3.50, 60 × 40 mm labels, 3 mm gap and 203.2 dpi (8 dots/mm).

## Why native TSPL?

The printer accepts some ZPL commands, but its `^GB` implementation distorted single-pixel lines and merged checkerboard cells. Intermediate raster images were correct. Inspection of a vendor-driver PRN revealed native TSPL BITMAP commands. A full-page bitmap test reproduced the preview, and actual Chinese labels, including Song-style fonts, printed clearly.

Pipeline: application → CUPS PDF → Ghostscript → Pillow 1-bit bitmap → TSPL → raw transport → printer. The graphical queue is filtered; only the resulting device data is sent raw.

## Setup

```sh
sudo apt install cups ghostscript python3-pil smbclient
sudo install -o root -g root -m 755 filters/deli-raster-to-tspl /usr/lib/cups/filter/deli-raster-to-tspl
```

Use a matching traditional CUPS PPD with a 60 × 40 mm page and the following filter association:

```text
*cupsFilter2: "application/pdf application/vnd.deli-tspl 0 deli-raster-to-tspl"
```

The original complete PPD and a portable backend are not included. See the Chinese guide for the tested SMB1 transport arrangement and queue registration. Use an existing working raw transport; keep SMB1 isolated to the legacy device. Do not send PDF or SVG directly to a raw queue. Traditional PPD and raw queues are deprecated in CUPS.

## Test

```sh
python3 tests/bitmap-test.py
lp -d Deli888B -o raw /tmp/deli-tspl-test.prn
```

Only run the print command against the intended raw queue. The script generates a preview PNG in /tmp. The bitmap payload is 60 bytes per row × 320 rows = 19,200 bytes, MSB-first, 0 black and 1 white. Commands use CRLF, and binary data immediately follows the final BITMAP comma.

## Scope

The filter uses fixed media dimensions and gap. Multi-page, multiple copies, other firmware and other distributions have not been physically verified. Inkscape printing with the TSPL conversion was verified; the final naming migration was not separately confirmed. This is an independent community contribution, not a vendor-supported driver. No proprietary PRN, credentials or business label data are distributed.

MIT license.
