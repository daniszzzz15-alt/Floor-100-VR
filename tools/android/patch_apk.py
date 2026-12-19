#!/usr/bin/env python3
"""Делает из обычного APK Godot (экспорт без Gradle) APK для Meta Quest.

Что добавляется:
  * lib/arm64-v8a/libopenxr_loader.so (загрузчик OpenXR);
  * в AndroidManifest.xml: headtracking, разрешения OpenXR, <queries> для рантайма,
    supportedDevices и категории VR/IMMERSIVE_HMD у лаунчера.
Потом APK выравнивается (zipalign) и подписывается (apksigner).

Использование:
  python3 tools/android/patch_apk.py releases/Floor100-unpatched.apk releases/Floor100.apk
"""
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

import pyaxml
from lxml import etree

HERE = os.path.dirname(os.path.abspath(__file__))
LOADER = os.path.join(HERE, "lib", "arm64-v8a", "libopenxr_loader.so")
KEYSTORE = os.path.join(HERE, "debug.keystore")
ANDROID = "http://schemas.android.com/apk/res/android"


def a(name):
    return "{%s}%s" % (ANDROID, name)


def el(parent, tag, **attrs):
    e = etree.SubElement(parent, tag)
    for k, v in attrs.items():
        e.set(a(k.replace("__", "_")) if k != "text" else k, v)
    return e


def patch_manifest(data: bytes) -> bytes:
    axml = pyaxml.AXML.from_axml(data)
    root = etree.fromstring(etree.tostring(axml.to_xml()))
    app = root.find("application")

    # --- uses-feature / permissions / queries -----------------------------
    gl = root.find("uses-feature")
    idx = list(root).index(gl) + 1

    def insert(e):
        nonlocal idx
        root.remove(e)
        root.insert(idx, e)
        idx += 1

    f = etree.SubElement(root, "uses-feature")
    f.set(a("name"), "android.hardware.vr.headtracking")
    f.set(a("required"), "true")
    f.set(a("version"), "1")
    insert(f)
    for perm in ("org.khronos.openxr.permission.OPENXR",
                 "org.khronos.openxr.permission.OPENXR_SYSTEM"):
        p = etree.SubElement(root, "uses-permission")
        p.set(a("name"), perm)
        insert(p)

    q = etree.SubElement(root, "queries")
    prov = etree.SubElement(q, "provider")
    prov.set(a("authorities"),
             "org.khronos.openxr.runtime_broker;org.khronos.openxr.system_runtime_broker")
    for act in ("org.khronos.openxr.OpenXRRuntimeService",
                "org.khronos.openxr.OpenXRApiLayerService"):
        i = etree.SubElement(q, "intent")
        ac = etree.SubElement(i, "action")
        ac.set(a("name"), act)
    insert(q)

    # --- application meta-data ------------------------------------------
    md = etree.SubElement(app, "meta-data")
    md.set(a("name"), "com.oculus.supportedDevices")
    md.set(a("value"), "quest|quest2|questpro|quest3|quest3s")

    # --- launcher categories -----------------------------------------------
    alias = app.find("activity-alias")
    flt = alias.find("intent-filter")
    for cat in ("com.oculus.intent.category.VR",
                "org.khronos.openxr.intent.category.IMMERSIVE_HMD"):
        c = etree.SubElement(flt, "category")
        c.set(a("name"), cat)

    axml.from_xml(etree.tostring(root, encoding="unicode"))
    return axml.pack()


def run(*cmd):
    print("+", " ".join(cmd))
    subprocess.check_call(cmd)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, dst = sys.argv[1], sys.argv[2]
    tmp = tempfile.mkdtemp()
    stage = os.path.join(tmp, "stage.apk")
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(stage, "w") as zout:
        for info in zin.infolist():
            if info.filename.startswith("META-INF/") and info.filename.endswith(
                    (".SF", ".RSA", ".DSA", ".MF")):
                continue
            data = zin.read(info.filename)
            if info.filename == "AndroidManifest.xml":
                data = patch_manifest(data)
            zi = zipfile.ZipInfo(info.filename, info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            zout.writestr(zi, data)
        zi = zipfile.ZipInfo("lib/arm64-v8a/libopenxr_loader.so", (2026, 1, 1, 0, 0, 0))
        zi.compress_type = zipfile.ZIP_DEFLATED
        zout.writestr(zi, open(LOADER, "rb").read())
    aligned = os.path.join(tmp, "aligned.apk")
    run("zipalign", "-p", "-f", "4", stage, aligned)
    if os.path.exists(dst):
        os.remove(dst)
    run("apksigner", "sign", "--ks", KEYSTORE, "--ks-key-alias", "androiddebugkey",
        "--ks-pass", "pass:android", "--key-pass", "pass:android",
        "--out", dst, aligned)
    run("apksigner", "verify", "--verbose", dst)
    shutil.rmtree(tmp, ignore_errors=True)
    print("OK:", dst)


if __name__ == "__main__":
    main()
