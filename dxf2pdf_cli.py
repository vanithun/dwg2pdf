#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dxf2pdf —— 将 CAD 图纸导出为「最小矩形包含全部可见内容」的矢量 PDF

固化了以下经验性处理(这些是把同类任务做对的关键):
  1. 自动计算所有实体的真实边界框(bbox.extents, fast=False),页面 = 该框 + 边距。
  2. color-7(白/黑)实体在白底上会“隐形”，默认用 BLACK 颜色策略统一渲染为黑线。
  3. 中文 MTEXT 需要 CJK 字体，自动探测并注册系统中的 Noto/思源等字体。
  4. 强制最小可见线宽，避免矢量发丝线在缩放后消失。
  5. 页面长宽比与内容边界框严格一致，导出后无多余白边(L 形布局除外，矩形包络本身如此)。

输入：
  - .dxf            直接处理
  - .dwg            若系统装有 dwg2dxf / ODA File Converter 则自动转换，否则报错提示。

用法示例：
  python3 dxf2pdf.py 平面图.dxf
  python3 dxf2pdf.py 平面图.dxf -o out.pdf --margin 0.03 --color color --height 20
  python3 dxf2pdf.py 平面图.dwg            # 需要 dwg2dxf 在 PATH 中
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

import ezdxf
from ezdxf import bbox
from ezdxf.addons.drawing import RenderContext, Frontend
from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
from ezdxf.addons.drawing.config import Configuration, ColorPolicy


# 常见 CJK 字体候选(按优先级)；命中任意一个即可正确渲染中文标注
CJK_FONT_CANDIDATES = [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    "C:/Windows/Fonts/msyh.ttc",       # 微软雅黑
    "C:/Windows/Fonts/simsun.ttc",     # 宋体
    "/System/Library/Fonts/PingFang.ttc",  # macOS
]

COLOR_POLICY_MAP = {
    "black": ColorPolicy.BLACK,            # 全黑线(最稳妥,推荐)
    "color": ColorPolicy.COLOR,            # 保留原图层颜色
    "mono-light": ColorPolicy.MONOCHROME_LIGHT_BG,
}


def setup_cjk_font():
    """探测并注册一个可用的 CJK 字体；返回字体名或 None。"""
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
    # 退而求其次:用 fontconfig 找
    try:
        import matplotlib.font_manager as fm
        for f in fm.fontManager.ttflist:
            if any(k in f.name for k in ("CJK", "Hei", "Song", "YaHei", "PingFang", "SimSun")):
                plt.rcParams["font.family"] = f.name
                plt.rcParams["axes.unicode_minus"] = False
                return f.name
    except Exception:
        pass
    return None


def ensure_dxf(input_path):
    """若输入是 DWG,尝试转换为临时 DXF;返回 (dxf_path, tmp_to_cleanup_or_None)。"""
    ext = os.path.splitext(input_path)[1].lower()
    if ext == ".dxf":
        return input_path, None
    if ext != ".dwg":
        raise SystemExit(f"不支持的文件类型: {ext}(仅支持 .dxf / .dwg)")

    converter = shutil.which("dwg2dxf") or shutil.which("ODAFileConverter")
    if not converter:
        raise SystemExit(
            "检测到 DWG 输入,但系统未安装 DWG→DXF 转换器。\n"
            "请先在 CAD 中另存为 DXF,或安装 LibreDWG(dwg2dxf)/ODA File Converter 后重试。"
        )
    tmp_dir = tempfile.mkdtemp(prefix="dxf2pdf_")
    out_dxf = os.path.join(tmp_dir, os.path.splitext(os.path.basename(input_path))[0] + ".dxf")
    if "dwg2dxf" in converter:
        subprocess.run([converter, "-o", out_dxf, input_path], check=True)
    else:
        # ODAFileConverter 用法:输入目录 输出目录 版本 格式 递归 审计 过滤
        in_dir = os.path.dirname(os.path.abspath(input_path)) or "."
        subprocess.run([converter, in_dir, tmp_dir, "ACAD2018", "DXF", "0", "1",
                        os.path.basename(input_path)], check=True)
    if not os.path.exists(out_dxf):
        raise SystemExit("DWG 转换失败,未生成 DXF。")
    return out_dxf, tmp_dir


def render(input_path, output_path, margin_ratio=0.02, color="black",
           fig_height=16.0, min_lineweight=0.4):
    dxf_path, tmp = ensure_dxf(input_path)
    try:
        font_name = setup_cjk_font()
        if font_name is None:
            print("⚠️  未找到 CJK 字体,中文标注可能显示为方框。", file=sys.stderr)

        doc = ezdxf.readfile(dxf_path)
        msp = doc.modelspace()

        # —— 1. 真实边界框 ——
        ext = bbox.extents(msp, fast=False)
        if not ext.has_data:
            raise SystemExit("图纸为空,无可渲染内容。")
        xmin, ymin, _ = ext.extmin
        xmax, ymax, _ = ext.extmax
        w, h = xmax - xmin, ymax - ymin
        m = margin_ratio * max(w, h)
        xlo, xhi, ylo, yhi = xmin - m, xmax + m, ymin - m, ymax + m
        W, H = xhi - xlo, yhi - ylo

        # —— 2. 页面长宽比严格等于内容框 ——
        fig_w = fig_height * (W / H)
        fig = plt.figure(figsize=(fig_w, fig_height))
        ax = fig.add_axes([0, 0, 1, 1])
        ax.set_axis_off()

        # —— 3. 颜色策略:默认全黑,解决 color-7 白线隐形 ——
        cfg = Configuration(color_policy=COLOR_POLICY_MAP.get(color, ColorPolicy.BLACK))
        ctx = RenderContext(doc)
        out = MatplotlibBackend(ax)
        Frontend(ctx, out, config=cfg).draw_layout(msp, finalize=True)

        # —— 4. 强制最小可见线宽 ——
        import numpy as np
        for coll in ax.collections:
            try:
                lws = np.atleast_1d(coll.get_linewidths())
                coll.set_linewidths([max(float(lw), min_lineweight) for lw in lws])
            except Exception:
                pass
        for ln in ax.lines:
            if ln.get_linewidth() < min_lineweight:
                ln.set_linewidth(min_lineweight)

        # —— 5. 裁剪到最小矩形并锁定页面 ——
        ax.set_xlim(xlo, xhi)
        ax.set_ylim(ylo, yhi)
        ax.set_aspect("auto")
        fig.set_size_inches(fig_w, fig_height)
        ax.set_position([0, 0, 1, 1])

        os.makedirs(os.path.dirname(os.path.abspath(output_path)) or ".", exist_ok=True)
        fig.savefig(output_path, format="pdf")
        plt.close(fig)

        print(f"✅ 已生成: {output_path}")
        print(f"   内容边界框: {w:.1f} × {h:.1f}（图形单位，含 {margin_ratio:.0%} 边距）")
        print(f"   页面比例: {W/H:.4f}")
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)


def main():
    p = argparse.ArgumentParser(
        description="将 DXF/DWG 导出为最小矩形包含全部可见内容的矢量 PDF")
    p.add_argument("input", help="输入 .dxf 或 .dwg 文件")
    p.add_argument("-o", "--output", help="输出 PDF 路径(默认同名 .pdf)")
    p.add_argument("--margin", type=float, default=0.02,
                   help="边距比例(相对最长边,默认 0.02 即 2%%)")
    p.add_argument("--color", choices=["black", "color", "mono-light"],
                   default="black", help="颜色策略(默认 black:全黑线,最稳妥)")
    p.add_argument("--height", type=float, default=16.0,
                   help="页面高度(英寸,仅影响物理尺寸,矢量不影响清晰度)")
    p.add_argument("--min-lw", type=float, default=0.4,
                   help="最小线宽(磅),防止发丝线消失")
    args = p.parse_args()

    out = args.output or (os.path.splitext(args.input)[0] + ".pdf")
    render(args.input, out, margin_ratio=args.margin, color=args.color,
           fig_height=args.height, min_lineweight=args.min_lw)


if __name__ == "__main__":
    main()
