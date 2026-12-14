#!/bin/bash
# 🔨 Build ClassWidgets-2 (macOS)
set -euo pipefail

# 确保脚本在项目根目录执行
cd ..

# 插件是运行时动态导入的，标准库和 Tk 的包含参数由脚本生成，
# 这里不加引号展开，让每个参数单独传给 Nuitka。
stdlib_args="$(uv run python scripts/nuitka_stdlib_includes.py)"
# 去掉可能存在的 CR，避免参数带入多余的 "\r"
stdlib_args="${stdlib_args//$'\r'/}"

# 使用 uv 执行 Nuitka 打包
uv run --with "nuitka~=4.4" python -m nuitka --standalone \
  --assume-yes-for-downloads \
  --enable-plugin=pyside6 \
  --include-qt-plugins=qml \
  --include-package=src \
  --include-package-data=src \
  --include-package-data=RinUI \
  --include-data-dir=assets=assets \
  --include-data-files=LICENSE=LICENSE \
  --macos-create-app-bundle \
  --macos-app-icon=assets/images/logo.icns \
  --output-dir=build/nuitka \
  --output-folder-name="Class Widgets 2" \
  --output-filename="Class Widgets 2" \
  $stdlib_args \
  src/app.py
