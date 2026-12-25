#!/usr/bin/env python3
"""Pengaturan per user. Input kosong = tidak melakukan apa-apa.
  user_build.py project <folder>  : package name & versi (sebelum build)
  user_build.py sign <folder>     : tanda tangan ulang APK/AAB dengan keystore user
"""
import base64, glob, json, os, re, subprocess, sys, tempfile
from pathlib import Path

def env(k): return os.environ.get(k, "").strip()

def project(root):
    pkg, name, code = env("PACKAGE_NAME_USER"), env("VERSION_NAME_USER"), env("VERSION_CODE_USER")
    if not (pkg or name or code): return
    if pkg and not re.fullmatch(r"[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+", pkg): sys.exit("package_name tidak valid")
    if name and not re.fullmatch(r"[0-9A-Za-z._-]{1,30}", name): sys.exit("version_name tidak valid")
    if code and not re.fullmatch(r"[1-9][0-9]{0,8}", code): sys.exit("version_code tidak valid")
    lines = ([f'applicationId = "{pkg}"'] if pkg else []) + ([f'versionName = "{name}"'] if name else []) + ([f"versionCode = {code}"] if code else [])
    block = "\nandroid {\n    defaultConfig {\n" + "".join(f"        {l}\n" for l in lines) + "    }\n}\n"
    done = 0
    for f in Path(root).rglob("build.gradle*"):
        text = f.read_text(encoding="utf-8", errors="ignore")
        # hanya module aplikasi (punya applicationId), bukan build.gradle root/library
        if re.search(r"\bapplicationId\b", text):
            f.write_text(text + block, encoding="utf-8"); done += 1; print("Diatur:", f)
    if not done: sys.exit("build.gradle module aplikasi tidak ditemukan")

def sign(out):
    blob = env("USER_SIGNING")
    if not blob: return
    if not env("BOT_KS_SECRET"): sys.exit("Secret BOT_KS_SECRET belum diisi")
    r = subprocess.run("openssl enc -d -aes-256-cbc -pbkdf2 -iter 100000 -md sha256 -a -A -pass env:BOT_KS_SECRET".split(),
                       input=blob.encode(), capture_output=True)
    if r.returncode: sys.exit("user_signing gagal dibuka (BOT_KS_SECRET beda?)")
    cfg = json.loads(r.stdout)
    os.environ["KSP"] = cfg["pass"]
    print(f"::add-mask::{cfg['pass']}")
    files = glob.glob(f"{out}/*.apk") + glob.glob(f"{out}/*.aab")
    if not files: sys.exit("Tidak ada APK/AAB untuk ditandatangani")
    with tempfile.TemporaryDirectory() as tmp:
        ks = f"{tmp}/user.p12"
        Path(ks).write_bytes(base64.b64decode(cfg["ks"]))
        for f in files:
            if f.endswith(".apk"):
                sdk = env("ANDROID_HOME") or env("ANDROID_SDK_ROOT")
                tool = sorted(glob.glob(f"{sdk}/build-tools/*/apksigner"))[-1]
                subprocess.run([tool, "sign", "--ks", ks, "--ks-key-alias", cfg["alias"], "--ks-pass", "env:KSP", "--key-pass", "env:KSP", f], check=True)
                subprocess.run([tool, "verify", f], check=True)
                Path(f + ".idsig").unlink(missing_ok=True)
            else:
                subprocess.run(["zip", "-q", "-d", f, "META-INF/*.SF", "META-INF/*.RSA", "META-INF/*.EC"], check=False)
                subprocess.run(["jarsigner", "-keystore", ks, "-storepass:env", "KSP", "-keypass:env", "KSP", f, cfg["alias"]], check=True)
                subprocess.run(["jarsigner", "-verify", f], check=True)
            print("Ditandatangani dengan keystore user:", f)

if __name__ == "__main__":
    {"project": project, "sign": sign}[sys.argv[1]](sys.argv[2])
