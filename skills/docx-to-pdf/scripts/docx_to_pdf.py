#!/usr/bin/env python3
"""
docx_to_pdf.py - 将 DOC/DOCX 高质量转换为 PDF，优先使用 Microsoft Word 以保留排版。

转换策略优先级：
1. Microsoft Word (docx2pdf) - 跨平台，需安装 Word + pip 包
2. Microsoft Word (win32com) - Windows 原生 COM 接口
3. Microsoft Word (AppleScript) - macOS 原生脚本接口
4. LibreOffice (soffice) - 跨平台，无需 Word，排版还原度约 85-95%
"""

import argparse
import os
import platform
import subprocess
import sys


def convert_with_docx2pdf(input_path, output_path=None):
    """使用 docx2pdf（调用 Microsoft Word）转换。排版最保真。"""
    try:
        from docx2pdf import convert
        convert(input_path, output_path)
        return True
    except ImportError:
        return False
    except Exception as e:
        print(f"  docx2pdf 转换失败: {e}")
        return False


def convert_with_win32com(input_path, output_path=None):
    """Windows 上直接使用 win32com 调用 Word 转换。"""
    if platform.system() != "Windows":
        return False
    try:
        import win32com.client as win32
        word = win32.Dispatch("Word.Application")
        word.Visible = False
        doc = word.Documents.Open(os.path.abspath(input_path))
        if output_path is None:
            output_path = os.path.splitext(input_path)[0] + ".pdf"
        doc.SaveAs(os.path.abspath(output_path), FileFormat=17)  # 17 = wdFormatPDF
        doc.Close()
        word.Quit()
        return True
    except ImportError:
        return False
    except Exception as e:
        print(f"  win32com 转换失败: {e}")
        try:
            word.Quit()
        except:
            pass
        return False


def convert_with_applescript(input_path, output_path=None):
    """macOS 上使用 AppleScript 调用 Microsoft Word 转换。"""
    if platform.system() != "Darwin":
        return False

    # 检查是否安装了 Word
    word_app = "/Applications/Microsoft Word.app"
    if not os.path.exists(word_app):
        return False

    if output_path is None:
        output_path = os.path.splitext(input_path)[0] + ".pdf"

    abs_input = os.path.abspath(input_path)
    abs_output = os.path.abspath(output_path)

    script = f'''
    tell application "Microsoft Word"
        activate
        set docPath to POSIX file "{abs_input}"
        set pdfPath to POSIX file "{abs_output}"
        open docPath
        save as active document file name pdfPath file format format PDF
        close active document
    end tell
    '''

    try:
        subprocess.run(
            ["osascript", "-e", script], check=True, capture_output=True, text=True
        )
        return True
    except subprocess.CalledProcessError as e:
        print(f"  AppleScript 转换失败: {e.stderr}")
        return False
    except FileNotFoundError:
        return False


def convert_with_libreoffice(input_path, output_path=None):
    """使用 LibreOffice 转换。跨平台，无需 Word。"""
    abs_input = os.path.abspath(input_path)
    outdir = os.path.dirname(abs_input)

    cmd = [
        "soffice",
        "--headless",
        "--convert-to",
        "pdf",
        "--outdir",
        outdir,
        abs_input,
    ]

    try:
        subprocess.run(cmd, capture_output=True, text=True, check=True)
        # LibreOffice 输出到原文件同目录，文件名相同但扩展名改为 .pdf
        generated = os.path.splitext(os.path.basename(input_path))[0] + ".pdf"
        generated_path = os.path.join(outdir, generated)

        if output_path:
            abs_output = os.path.abspath(output_path)
            if os.path.abspath(generated_path) != abs_output:
                os.rename(generated_path, abs_output)
        return True
    except FileNotFoundError:
        # soffice 未找到
        return False
    except subprocess.CalledProcessError as e:
        print(f"  LibreOffice 转换失败: {e.stderr}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="将 DOC/DOCX 转换为 PDF，优先使用 Microsoft Word 以保留排版。"
    )
    parser.add_argument("input", help="输入的 DOC/DOCX 文件路径")
    parser.add_argument(
        "output", nargs="?", help="输出的 PDF 文件路径（可选，默认与输入同名）"
    )
    args = parser.parse_args()

    if not os.path.exists(args.input):
        print(f"错误: 文件不存在: {args.input}")
        sys.exit(1)

    input_path = args.input
    output_path = args.output

    if output_path is None:
        output_path = os.path.splitext(input_path)[0] + ".pdf"

    print(f"正在转换: {input_path} -> {output_path}")

    # 按优先级尝试转换方案：Word 优先，LibreOffice 备选
    converters = [
        ("Microsoft Word (docx2pdf)", convert_with_docx2pdf),
        ("Microsoft Word (win32com)", convert_with_win32com),
        ("Microsoft Word (AppleScript)", convert_with_applescript),
        ("LibreOffice", convert_with_libreoffice),
    ]

    for name, converter in converters:
        print(f"尝试使用 {name} ...")
        if converter(input_path, output_path):
            print(f"✅ 转换成功: {output_path}")
            sys.exit(0)

    print("\n❌ 转换失败。请确保系统已安装以下工具之一：")
    print("   - Microsoft Word + pip install docx2pdf（推荐，排版最保真）")
    print("   - LibreOffice (soffice)（跨平台备选）")
    sys.exit(1)


if __name__ == "__main__":
    main()
