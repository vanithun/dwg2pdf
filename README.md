# DWG2PDF.app —— Mac 拖拽出图小程序

把 DXF / DWG 文件**拖进窗口即生成**「最小矩形包含全部可见内容」的矢量 PDF。
真正的 `.app`，双击运行，自带 Python 运行环境。

---

## 怎么打包成 .app（只需做一次）

> ⚠️ 必须在 **macOS** 上打包。`.app` 无法在 Linux/Windows 上生成。

1. 把本文件夹（含 `dwg2pdf_gui.py`、`dwg2pdf_core.py`、`setup.py`、`build_app.command`）放到 Mac 上任意位置。
2. 打开「终端」，进入该文件夹，执行：
   ```bash
   chmod +x build_app.command
   ./build_app.command
   ```
   （或直接在 Finder 里双击 `build_app.command`）
3. 脚本会自动：建虚拟环境 → 装依赖 → 用 py2app 编译。
4. 完成后产物在 **`dist/DWG2PDF.app`**，把它拖进「应用程序」文件夹即可。

首次打开若提示「无法验证开发者」：**右键点 App → 选「打开」** 即可放行（只需一次）。

---

## 怎么用

1. 双击 `DWG2PDF.app` 打开窗口。
2. 把 `.dxf` 或 `.dwg` 文件**拖进灰色区域**（或点击区域选文件）。
3. 自动生成同名 PDF，完成后在 Finder 中高亮显示。

界面上可调两个参数：
- **线条颜色**：`black`（全黑，推荐）/ `color`（保留图层色）/ `mono-light`
- **边距**：0% / 2% / 5% / 10%

---

## 关于 DWG

App 支持直接拖入 `.dwg`，但需要系统装有转换器。最简单：
```bash
brew install libredwg
```
装完即可直接处理 DWG。不装的话，DWG 需先在 CAD 里「另存为 DXF」再拖入。

---

## 文件清单

| 文件 | 作用 |
|---|---|
| `dwg2pdf_gui.py` | GUI 主程序（拖拽窗口） |
| `dwg2pdf_core.py` | 渲染核心（最小框 / 黑线 / 中文字体 / 矢量线宽） |
| `dwg2pdf_cli.py` | 命令行版（`python3 dwg2pdf_cli.py 图纸.dxf`） |
| `setup.py` | py2app 打包配置 |
| `build_app.command` | 一键打包脚本 |

---

## 如果不想打包，临时跑一下也行

```bash
pip3 install ezdxf matplotlib pymupdf numpy tkinterdnd2
python3 dwg2pdf_gui.py
```

---

## 内置处理（为什么图能正确显示）

- **最小边界框**：取所有实体真实范围，页面 = 该框 + 边距，无多余白边。
- **白线隐形修复**：CAD 中 color-7 实体在白底是白色（看不见），默认统一渲染为黑线。
- **中文字体**：自动探测 PingFang / 思源 / 雅黑 / 宋体，MTEXT 中文正常显示。
- **发丝线**：强制最小线宽，防止矢量零宽线在查看器里消失。
