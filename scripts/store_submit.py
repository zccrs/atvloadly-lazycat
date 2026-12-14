#!/usr/bin/env python3
"""Submit a freshly released atvloadly LPK to the LazyCat store for review.

Steps (all via the developer API; no lzc-cli dependency):
  1. copy-image: ask the store backend to pull the GHCR image into
     registry.lazycat.cloud (poll progress until finished).
  2. rebuild the LPK with the official registry image reference.
  3. POST /app/lpk/upload (multipart) -> receipt (url/sha256/lpkSize/iconPath).
  4. POST /app/<package>/review/create with store/infos.json + changelogs.
  5. GET /review/<id> read-back; record review id/status.

Token comes ONLY from env LAZYCAT_TOKEN (Actions secret). It is never printed.
Missing token or any failure exits non-zero AFTER the GitHub Release already
succeeded; state.last_successful_submission is not advanced, so the next
scheduled run retries and the health monitor raises an issue.
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import automation as A
import build_lpk

BASE = "https://appstore.api.lazycat.cloud/api/v3/developer"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def token():
    t = os.environ.get("LAZYCAT_TOKEN", "").strip()
    if not t:
        raise SystemExit("ERROR: LAZYCAT_TOKEN secret missing; cannot submit to store")
    return t


def req(method, path, data=None, headers=None, timeout=120, raw=False):
    url = path if path.startswith("http") else BASE + path
    h = {"X-User-Token": token(), "User-Agent": "atvloadly-lazycat-ci"}
    if headers:
        h.update(headers)
    r = urllib.request.Request(url, data=data, method=method, headers=h)
    with urllib.request.urlopen(r, timeout=timeout) as resp:
        body = resp.read().decode()
        if raw:
            return body
        return json.loads(body) if body.strip() else None


def copy_image(ghcr_image, platform="amd64"):
    q = urllib.parse.urlencode({"image": ghcr_image, "platform": platform})
    # the copy endpoint answers with a non-JSON ack; only the HTTP status matters
    ack = req("GET", f"/app/docker/image/push/v3/copy?{q}", raw=True)
    print("copy ack:", ack.strip()[:200])
    deadline = time.time() + 20 * 60
    while time.time() < deadline:
        pgs = req("GET", f"/app/docker/image/push/v3/progress?{q}") or {}
        if pgs.get("finished"):
            if pgs.get("errmsg"):
                raise RuntimeError(f"copy-image failed: {pgs['errmsg']}")
            img = pgs.get("lzc_image")
            if not img or not img.startswith("registry.lazycat.cloud/"):
                raise RuntimeError(f"copy-image returned unexpected image: {img!r}")
            print("official image:", img)
            return img
        time.sleep(5)
    raise RuntimeError("copy-image timed out after 20 minutes")


def upload_lpk(lpk_path):
    boundary = uuid.uuid4().hex
    fname = os.path.basename(lpk_path)
    blob = open(lpk_path, "rb").read()
    body = (
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{fname}\"\r\n"
        f"Content-Type: application/octet-stream\r\n\r\n"
    ).encode() + blob + f"\r\n--{boundary}--\r\n".encode()
    receipt = req(
        "POST", "/app/lpk/upload", data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        timeout=300,
    )
    for k in ("url", "sha256", "lpkSize", "iconPath"):
        if not receipt.get(k):
            raise RuntimeError(f"upload receipt missing {k}: {receipt}")
    print("uploaded:", fname, "sha256:", receipt["sha256"], "size:", receipt["lpkSize"])
    return receipt


def changelogs(version, upstream):
    out = {}
    for lang in ("zh", "en"):
        p = os.path.join(ROOT, "store", f"changelog.{lang}.md")
        txt = open(p, encoding="utf-8").read()
        out[lang] = txt.replace("__VERSION__", version).replace("__UPSTREAM__", upstream)
    return out


def create_review(version, upstream, receipt, image_size):
    infos = json.load(open(os.path.join(ROOT, "store", "infos.json"), encoding="utf-8"))
    meta = json.load(open(os.path.join(ROOT, "store", "version_meta.json"), encoding="utf-8"))
    payload = {
        "infos": infos,
        "version": {
            "package": meta["package"],
            "name": version,
            "pkg_path": receipt["url"],
            "pkg_hash": receipt["sha256"],
            "lpk_size": receipt["lpkSize"],
            "icon_path": receipt["iconPath"],
            "min_os_version": meta["min_os_version"],
            "image_size": receipt.get("imageSize") or image_size or 0,
            "unsupported_platforms": meta.get("unsupported_platforms", []),
            "changelogs": changelogs(version, upstream),
        },
    }
    res = req("POST", f"/app/{meta['package']}/review/create",
              data=json.dumps(payload).encode(),
              headers={"Content-Type": "application/json"})
    rid = res.get("review_id") or res.get("id")
    if not rid:
        raise RuntimeError(f"review/create returned no id: {res}")
    return rid


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--version", required=True)      # e.g. 0.8.9-lzc.1
    p.add_argument("--upstream", required=True)     # e.g. v0.8.9
    p.add_argument("--ghcr-image", required=True)   # full ghcr ref incl. tag
    p.add_argument("--image-size", type=int, default=0)
    p.add_argument("--out", default="dist-store")
    a = p.parse_args()

    official = copy_image(a.ghcr_image)
    lpk = build_lpk.build(a.version, official, a.upstream, a.out)
    receipt = upload_lpk(lpk)
    rid = create_review(a.version, a.upstream, receipt, a.image_size)
    back = req("GET", f"/review/{rid}")
    status = back.get("status")
    print(f"REVIEW_ID={rid} STATUS={status} (0=pending review; submission != published)")
    state_path = os.path.join(ROOT, "state.json")
    s = A.load_state(state_path)
    A.apply_submission_result(s, True, a.upstream, rid, A.now_iso())
    s["last_submission_status"] = status
    A.save_state(state_path, s)
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a") as f:
            f.write(f"review_id={rid}\nreview_status={status}\n")


if __name__ == "__main__":
    try:
        main()
    except urllib.error.HTTPError as e:
        print(f"ERROR: store API HTTP {e.code}: {e.read().decode()[:800]}", file=sys.stderr)
        sys.exit(1)