#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dxf2pdf_core —— 渲染核心,供 GUI 与命令行共用。

对外只暴露一个函数 convert_to_pdf(...),返回 (output_path, info_dict)。
所有经验性处理(最小边界框 / color-7 白线隐形 / CJK 字体 / 发丝线 / 零白边 / DWG 转换)都在这里。
"""
import os
import shutil
import subprocess
import tempfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np

import ezdxf
from ezdxf import bbox
from ezdxf.addons.drawing import RenderContext, Frontend
from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
from ezdxf.addons.drawing.config import Configuration, ColorPolicy


CJK_FONT_CANDIDATES = [
    "/System/Library/Fonts/PingFang.ttc",          # macOS 默认中文
    "/System/Library/Fonts/STHeiti Light.ttc",
    "/Library/Fonts/Arial Unicode.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/simsun.ttc",
]

COLOR_POLICY_MAP = {
    "black": ColorPolicy.BLACK,
    "color": ColorPolicy.COLOR,
    "mono-light": ColorPolicy.MONOCHROME_LIGHT_BG,
}


def _setup_cjk_font():
    for path in CJK_FONT_CANDIDATES:
        if os.path.exists(path):
            try:
                font_manager.fontManager.addfont(path)
                name = font_manager.FontProperties(fname=path).get_name()
                plt.rcParams["font.family"] = name
                plt.rcParams["axes.unicode_minus"] = False
                return name
            except Exception:
                continue
    try:
        for f in font_manager.fontManager.ttflist:
            if any(k in f.name for k in ("CJK", "Hei", "Song", "YaHei", "PingFang", "SimSun")):
                plt.rcParams["font.family"] = f.name
                plt.rcParams["axes.unicode_minus"] = False
                return f.name
    except Exception:
        pass
    return None


def _find_dwg_converter():
    """查找 dwg2dxf 或 ODA File Converter。返回 (路径, 类型) 或 (None, None)。"""
    for name in ("dwg2dxf",):
        p = shutil.which(name)
        if p:
            return p, "libredwg"
    # ODA File Converter 在 macOS 上的常见安装位置
    oda_paths = [
        shutil.which("ODAFileConverter"),
        "/Applications/ODAFileConverter.app/Contents/MacOS/ODAFileConverter",
    ]
    for p in oda_paths:
        if p and os.path.exists(p):
            return p, "oda"
    return None, None


def _ensure_dxf(input_path):
    ext = os.path.splitext(input_path)[1].lower()
    if ext == ".dxf":
        return input_path, None
    if ext != ".dwg":
        raise ValueError(f"不支持的文件类型: {ext}（仅支持 .dxf / .dwg）")

    conv, kind = _find_dwg_converter()
    if not conv:
        raise RuntimeError(
            "检测到 DWG 文件，但未找到转换器。\n"
            "请安装 LibreDWG（brew install libredwg）或 ODA File Converter，\n"
            "或先在 CAD 中另存为 DXF 后再拖入。"
        )
    tmp_dir = tempfile.mkdtemp(prefix="dxf2pdf_")
    base = os.path.splitext(os.path.basename(input_path))[0]
    out_dxf = os.path.join(tmp_dir, base + ".dxf")
    if kind == "libredwg":
        subprocess.run([conv, "-o", out_dxf, input_path], check=True,
                       capture_output=True)
    else:
        in_dir = os.path.dirname(os.path.abspath(input_path)) or "."
        subprocess.run([conv, in_dir, tmp_dir, "ACAD2018", "DXF", "0", "1",
                        os.path.basename(input_path)], check=True, capture_output=True)
    if not os.path.exists(out_dxf):
        raise RuntimeError("DWG 转换失败，未生成 DXF。")
    return out_dxf, tmp_dir


def convert_to_pdf(input_path, output_path=None, margin_ratio=0.02,
                   color="black", fig_height=16.0, min_lineweight=0.4):
    """主入口。返回 (output_path, info)。"""
    if output_path is None:
        output_path = os.path.splitext(input_path)[0] + ".pdf"

    dxf_path, tmp = _ensure_dxf(input_path)
    try:
        font_name = _setup_cjk_font()
        doc = ezdxf.readfile(dxf_path)
        msp = doc.modelspace()

        ext = bbox.extents(msp, fast=False)
        if not ext.has_data:
            raise ValueError("图纸为空，无可渲染内容。")
        xmin, ymin, _ = ext.extmin
        xmax, ymax, _ = ext.extmax
        w, h = xmax - xmin, ymax - ymin
        m = margin_ratio * max(w, h)
        xlo, xhi, ylo, yhi = xmin - m, xmax + m, ymin - m, ymax + m
        W, H = xhi - xlo, yhi - ylo

        fig_w = fig_height * (W / H)
        fig = plt.figure(figsize=(fig_w, fig_height))
        ax = fig.add_axes([0, 0, 1, 1])
        ax.set_axis_off()

        cfg = Configuration(color_policy=COLOR_POLICY_MAP.get(color, ColorPolicy.BLACK))
        Frontend(RenderContext(doc), MatplotlibBackend(ax), config=cfg).draw_layout(
            msp, finalize=True)

        for coll in ax.collections:
            try:
                lws = np.atleast_1d(coll.get_linewidths())
                coll.set_linewidths([max(float(lw), min_lineweight) for lw in lws])
            except Exception:
                pass
        for ln in ax.lines:
            if ln.get_linewidth() < min_lineweight:
                ln.set_linewidth(min_lineweight)

        ax.set_xlim(xlo, xhi)
        ax.set_ylim(ylo, yhi)
        ax.set_aspect("auto")
        fig.set_size_inches(fig_w, fig_height)
        ax.set_position([0, 0, 1, 1])

        os.makedirs(os.path.dirname(os.path.abspath(output_path)) or ".", exist_ok=True)
        fig.savefig(output_path, format="pdf")
        plt.close(fig)

        info = {
            "bbox_w": w, "bbox_h": h, "aspect": W / H,
            "font": font_name or "（未找到中文字体）",
            "margin": margin_ratio,
        }
        return output_path, info
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)
