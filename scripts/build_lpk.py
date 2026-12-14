#!/usr/bin/env python3
"""Build the atvloadly LPK (zip format: manifest.yml + icon.png + content.tar).

The manifest template carries __VERSION__ / __IMAGE__ / __UPSTREAM__
placeholders. Version format: <upstream>-lzc.<revision> (e.g. 0.8.9-lzc.1).
"""
import argparse
import os
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.join(os.path.dirname(HERE), "packaging")


def build(version, image, upstream, out_dir):
    tpl = open(os.path.join(PKG, "manifest.yml"), encoding="utf-8").read()
    man = tpl.replace("__VERSION__", version).replace("__IMAGE__", image).replace("__UPSTREAM__", upstream)
    for ph in ("__VERSION__", "__IMAGE__", "__UPSTREAM__"):
        assert ph not in man, f"unreplaced placeholder {ph}"
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, f"cloud.lazycat.app.atvloadly-v{version}.lpk")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.yml", man)
        z.write(os.path.join(PKG, "icon.png"), "icon.png")
        z.write(os.path.join(PKG, "content.tar"), "content.tar")
    # sanity: icon < 200 KiB (store hard limit)
    assert os.path.getsize(os.path.join(PKG, "icon.png")) < 204800, "icon.png must be < 200 KiB"
    print(out)
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--version", required=True)
    p.add_argument("--image", required=True)
    p.add_argument("--upstream", required=True)
    p.add_argument("--out", default="dist")
    a = p.parse_args()
    build(a.version, a.image, a.upstream, a.out)