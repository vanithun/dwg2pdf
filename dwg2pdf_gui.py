#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DWG2PDF.app —— 拖拽 DXF/DWG 进窗口，即生成「最小矩形包含全部内容」的矢量 PDF。

GUI 用 Tkinter（macOS 自带）+ tkinterdnd2（拖拽支持）。
拖入文件后在后台线程渲染，避免界面卡死；完成后在 Finder 中高亮输出文件。
"""
import os
import threading
import traceback

import tkinter as tk
from tkinter import ttk, filedialog

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
    _HAS_DND = True
except Exception:
    _HAS_DND = False
    TkinterDnD = None

import dwg2pdf_core as core


SUPPORTED = (".dxf", ".dwg")


class App:
    def __init__(self, root):
        self.root = root
        root.title("DWG2PDF — 最小边界框出图")
        root.geometry("520x420")
        root.minsize(460, 380)

        # 顶部说明
        ttk.Label(root, text="把 DXF / DWG 文件拖到下方区域",
                  font=("PingFang SC", 15, "bold")).pack(pady=(18, 4))
        ttk.Label(root, text="自动裁剪为包含全部可见内容的最小矩形 · 导出矢量 PDF",
                  foreground="#666").pack()

        # 拖拽区
        self.drop = tk.Frame(root, bg="#f3f4f6", relief="ridge", bd=2,
                             highlightthickness=2, highlightbackground="#c8ccd2")
        self.drop.pack(fill="both", expand=True, padx=20, pady=14)
        self.drop_label = tk.Label(self.drop, text="⬇\n拖拽文件到这里\n（或点击选择）",
                                   bg="#f3f4f6", fg="#888",
                                   font=("PingFang SC", 14), justify="center")
        self.drop_label.pack(expand=True)
        self.drop.bind("<Button-1>", lambda e: self.pick_file())
        self.drop_label.bind("<Button-1>", lambda e: self.pick_file())

        if _HAS_DND:
            self.drop.drop_target_register(DND_FILES)
            self.drop.dnd_bind("<<Drop>>", self.on_drop)

        # 参数行
        opt = ttk.Frame(root)
        opt.pack(fill="x", padx=20)
        ttk.Label(opt, text="线条颜色:").grid(row=0, column=0, sticky="w")
        self.color = tk.StringVar(value="black")
        ttk.Combobox(opt, textvariable=self.color, width=12, state="readonly",
                     values=["black", "color", "mono-light"]).grid(row=0, column=1, padx=6)
        ttk.Label(opt, text="边距:").grid(row=0, column=2, sticky="w", padx=(14, 0))
        self.margin = tk.StringVar(value="2%")
        ttk.Combobox(opt, textvariable=self.margin, width=6, state="readonly",
                     values=["0%", "2%", "5%", "10%"]).grid(row=0, column=3, padx=6)

        # 状态
        self.status = ttk.Label(root, text="就绪", foreground="#444")
        self.status.pack(pady=(10, 2))
        self.prog = ttk.Progressbar(root, mode="indeterminate", length=420)

        if not _HAS_DND:
            self.status.config(
                text="提示：未安装 tkinterdnd2，拖拽不可用，请点击区域选择文件",
                foreground="#b45309")

    def pick_file(self):
        path = filedialog.askopenfilename(
            title="选择 DXF 或 DWG 文件",
            filetypes=[("CAD 图纸", "*.dxf *.dwg"), ("所有文件", "*.*")])
        if path:
            self.handle(path)

    def on_drop(self, event):
        # event.data 可能是 "{/path with space.dxf}" 或多个文件
        raw = event.data
        paths = self.root.tk.splitlist(raw)
        valid = [p for p in paths if p.lower().endswith(SUPPORTED)]
        if not valid:
            self.set_status("⚠️ 请拖入 .dxf 或 .dwg 文件", "#b45309")
            return
        self.handle(valid[0])  # 一次处理一个；多文件可后续扩展

    def handle(self, path):
        self.set_status(f"处理中: {os.path.basename(path)} …", "#2563eb")
        self.prog.pack(pady=4)
        self.prog.start(12)
        threading.Thread(target=self._work, args=(path,), daemon=True).start()

    def _work(self, path):
        try:
            margin = {"0%": 0.0, "2%": 0.02, "5%": 0.05, "10%": 0.10}[self.margin.get()]
            out, info = core.convert_to_pdf(
                path, margin_ratio=margin, color=self.color.get())
            msg = (f"✅ 完成: {os.path.basename(out)}\n"
                   f"边界框 {info['bbox_w']:.0f}×{info['bbox_h']:.0f} · "
                   f"比例 {info['aspect']:.3f}")
            self.root.after(0, lambda: self.done(msg, out))
        except Exception as e:
            tb = traceback.format_exc()
            self.root.after(0, lambda: self.fail(str(e), tb))

    def done(self, msg, out):
        self.prog.stop(); self.prog.pack_forget()
        self.set_status(msg, "#15803d")
        # 在 Finder 中高亮文件
        try:
            import subprocess
            subprocess.run(["open", "-R", out])
        except Exception:
            pass

    def fail(self, err, tb):
        self.prog.stop(); self.prog.pack_forget()
        self.set_status(f"❌ {err.splitlines()[0]}", "#b91c1c")
        print(tb)

    def set_status(self, text, color="#444"):
        self.status.config(text=text, foreground=color)


def main():
    root = TkinterDnD.Tk() if _HAS_DND else tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
