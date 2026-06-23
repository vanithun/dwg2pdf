#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
py2app 打包配置。
用法（在 Mac 上）:  python3 setup.py py2app
产物:  dist/DWG2PDF.app
"""
from setuptools import setup

APP = ["dwg2pdf_gui.py"]
DATA_FILES = []
OPTIONS = {
    "argv_emulation": False,
    "packages": ["ezdxf", "matplotlib", "numpy", "fitz", "tkinterdnd2"],
    "includes": ["dwg2pdf_core"],
    "plist": {
        "CFBundleName": "DWG2PDF",
        "CFBundleDisplayName": "DWG2PDF",
        "CFBundleIdentifier": "com.alex.dwg2pdf",
        "CFBundleVersion": "1.0.0",
        "CFBundleShortVersionString": "1.0.0",
        "NSHighResolutionCapable": True,
        # 允许把文件拖到 Dock 图标上打开
        "CFBundleDocumentTypes": [{
            "CFBundleTypeName": "CAD Drawing",
            "CFBundleTypeExtensions": ["dxf", "dwg"],
            "CFBundleTypeRole": "Viewer",
        }],
    },
}

setup(
    app=APP,
    name="DWG2PDF",
    data_files=DATA_FILES,
    options={"py2app": OPTIONS},
    setup_requires=["py2app"],
)
