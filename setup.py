#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
py2app 打包配置。
用法（在 Mac 上）:  python3 setup.py py2app
产物:  dist/DXF2PDF.app
"""
from setuptools import setup

APP = ["dxf2pdf_gui.py"]
DATA_FILES = []
OPTIONS = {
    "argv_emulation": False,
    "packages": ["ezdxf", "matplotlib", "numpy", "fitz", "tkinterdnd2"],
    "includes": ["dxf2pdf_core"],
    "plist": {
        "CFBundleName": "DXF2PDF",
        "CFBundleDisplayName": "DXF2PDF",
        "CFBundleIdentifier": "com.alex.dxf2pdf",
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
    name="DXF2PDF",
    data_files=DATA_FILES,
    options={"py2app": OPTIONS},
    setup_requires=["py2app"],
)
