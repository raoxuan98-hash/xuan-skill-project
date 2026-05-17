---
name: docx-to-pdf
description: Convert DOC/DOCX documents to PDF with maximum layout fidelity. Prioritizes Microsoft Word for pixel-perfect conversion (preserving fonts, equations, tables, headers/footers), falling back to LibreOffice for cross-platform compatibility. Use when converting Word documents to PDF before visual analysis or image conversion.
---

# DOCX to PDF Converter

将 DOC/DOCX 文档高质量转换为 PDF，**优先使用 Microsoft Word 以最大程度保留原始排版**（字体、公式、表格、页眉页脚、图文混排等）。

## 为什么需要这个工具

常见的 DOC/DOCX 转换方案（如 macOS `textutil`、在线转换器）普遍存在以下问题：
- 特殊字体替换为默认字体
- 数学公式变形或丢失
- 表格边框、单元格合并异常
- 页眉页脚、页码错位
- 图文环绕关系改变

本工具通过**优先调用 Microsoft Word 原生引擎**进行转换，可近乎完美地保留原始排版。在未安装 Word 的环境下，自动降级使用 LibreOffice 作为备选方案。

## 快速开始

### 基本用法

```bash
# 默认输出到同目录同名 PDF
python skills/docx-to-pdf/scripts/docx_to_pdf.py thesis.docx

# 指定输出路径
python skills/docx-to-pdf/scripts/docx_to_pdf.py thesis.docx ./output/thesis.pdf
```

### 完整工作流（结合 pdf-to-images）

```bash
# Step 1: DOCX -> PDF（保留排版）
python skills/docx-to-pdf/scripts/docx_to_pdf.py thesis.docx thesis.pdf

# Step 2: PDF -> Images
python skills/pdf-to-images/scripts/pdf_to_images.py thesis.pdf ./thesis_images 300
```

## 依赖安装

### 方案 A：Microsoft Word（推荐，排版最保真）

如果你已安装 Microsoft Word（macOS 或 Windows），只需安装 Python 封装库：

```bash
pip install docx2pdf
```

> **说明**：`docx2pdf` 在 macOS 上通过 AppleScript 调用 Word，在 Windows 上通过 COM 接口调用 Word，转换质量与手动「另存为 PDF」完全一致。

### 方案 B：LibreOffice（跨平台，无需 Word）

如果未安装 Microsoft Word，安装 LibreOffice 即可：

- **macOS**: `brew install --cask libreoffice`
- **Ubuntu/Debian**: `sudo apt-get install libreoffice`
- **Windows**: 从 [libreoffice.org](https://www.libreoffice.org/) 下载安装

安装后确保 `soffice` 命令在 PATH 中：
```bash
which soffice
```

## 转换策略

脚本会按以下优先级自动选择最佳转换引擎：

| 优先级 | 引擎 | 条件 | 排版保真度 | 备注 |
|-------|------|------|----------|------|
| 1 | Word (docx2pdf) | 已安装 Word + `pip install docx2pdf` | ⭐⭐⭐⭐⭐ | 推荐 |
| 2 | Word (win32com) | Windows + 已安装 Word | ⭐⭐⭐⭐⭐ | Windows 原生 |
| 3 | Word (AppleScript) | macOS + 已安装 Word | ⭐⭐⭐⭐⭐ | macOS 原生 |
| 4 | LibreOffice | 已安装 `soffice` | ⭐⭐⭐⭐ | 跨平台备选 |

> **提示**：如果 LibreOffice 转换后排版仍不理想（如特殊字体缺失），建议先在 Word 中手动「导出为 PDF」，再使用 `pdf-to-images` 处理。

## 故障排查

### "转换失败：请确保系统已安装以下工具之一"

- 安装 Microsoft Word 并执行 `pip install docx2pdf`
- 或安装 LibreOffice 并确保 `soffice` 在 PATH 中

### Word 转换时弹出权限对话框（macOS）

首次运行时，系统可能要求授予「终端」或「Python」控制 Word 的权限。在「系统设置 → 隐私与安全性 → 自动化」中允许即可。

### LibreOffice 转换后中文字体显示异常

LibreOffice 可能缺少对应中文字体。安装对应字体或更换为常见字体（如 SimSun、Microsoft YaHei）后再尝试。

## 与 master-thesis-reviewer 的集成

本工具专为 `master-thesis-reviewer` 的输入工作流设计：

```bash
# 1. 学位论文 DOCX -> PDF（保留排版）
python skills/docx-to-pdf/scripts/docx_to_pdf.py thesis.docx thesis.pdf

# 2. 评审模板 DOCX -> PDF（如有）
python skills/docx-to-pdf/scripts/docx_to_pdf.py template.docx template.pdf

# 3. PDF -> Images
python skills/pdf-to-images/scripts/pdf_to_images.py thesis.pdf ./thesis_images 300
python skills/pdf-to-images/scripts/pdf_to_images.py template.pdf ./template_images 300

# 4. 使用 ReadMediaFile 读取图片进行评审
```

## 技术细节

- **输入**: `.doc`, `.docx`
- **输出**: `.pdf`
- **支持平台**: macOS, Windows, Linux
- **Word 调用方式**: AppleScript (macOS) / COM (Windows) / docx2pdf 封装库
- **LibreOffice 调用方式**: `soffice --headless --convert-to pdf`
