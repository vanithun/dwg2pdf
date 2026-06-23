#!/bin/bash
# 一键打包 DWG2PDF.app —— 在 macOS 上运行
# 用法:  chmod +x build_app.command && ./build_app.command
#        或直接在 Finder 里双击 build_app.command

set -e
cd "$(dirname "$0")"

echo "================================================"
echo "  DWG2PDF —— Mac 应用打包脚本"
echo "================================================"
echo ""

# 1. 检查 Python
if ! command -v python3 &>/dev/null; then
  echo "❌ 未找到 python3。请先安装：brew install python  （或从 python.org 下载）"
  exit 1
fi
echo "✅ Python: $(python3 --version)"

# 2. 创建独立虚拟环境（避免污染系统）
echo ""
echo "→ 创建虚拟环境 .venv ..."
python3 -m venv .venv
source .venv/bin/activate

# 3. 安装依赖
echo "→ 安装依赖（首次较慢）..."
pip install --upgrade pip wheel >/dev/null
pip install ezdxf matplotlib pymupdf numpy tkinterdnd2 py2app

# 4. （可选）安装 DWG 转换器
echo ""
if command -v dwg2dxf &>/dev/null; then
  echo "✅ 已检测到 dwg2dxf，支持直接拖入 DWG"
else
  echo "ℹ️  未检测到 DWG 转换器。若需要直接处理 DWG，请运行："
  echo "      brew install libredwg"
  echo "    （不装也能用，DWG 需先在 CAD 里另存为 DXF）"
fi

# 5. 打包
echo ""
echo "→ 用 py2app 打包（这一步需要几分钟）..."
rm -rf build dist
python3 setup.py py2app

echo ""
echo "================================================"
echo "✅ 打包完成！"
echo "   应用位置: $(pwd)/dist/DWG2PDF.app"
echo ""
echo "   把它拖进「应用程序」文件夹即可。"
echo "   首次打开若提示「无法验证开发者」，"
echo "   右键点 App → 选「打开」即可放行。"
echo "================================================"

# 在 Finder 中显示
open dist/ 2>/dev/null || true
