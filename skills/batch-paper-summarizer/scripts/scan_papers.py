#!/usr/bin/env python3
"""
扫描本地 PDF 论文目录，检查哪些尚未被总结。
输出未总结论文的列表，供 batch-paper-summarizer 处理。

用法:
    python scan_papers.py [论文目录]

输出:
    JSON 格式，包含已总结/未总结论文列表及统计信息。
"""

import os
import sys
import json
import re
from pathlib import Path

# 默认配置
DEFAULT_PAPERS_DIR = os.path.expanduser("~/Papers")
REVIEWS_DIR = Path("workspace/skill/deep-paper-reader/reviews")


def find_pdfs(directory):
    """递归查找所有 PDF 文件"""
    pdfs = []
    for root, _, files in os.walk(directory):
        for f in files:
            if f.lower().endswith('.pdf'):
                pdfs.append(Path(root) / f)
    return sorted(pdfs)


def extract_pdf_info(pdf_path):
    """尝试提取 PDF 元数据"""
    info = {
        'path': str(pdf_path),
        'filename': pdf_path.name,
        'title': '',
        'pages': 0
    }
    
    try:
        import pdfplumber
        with pdfplumber.open(pdf_path) as pdf:
            meta = pdf.metadata or {}
            info['title'] = meta.get('Title', '') or meta.get('title', '')
            info['pages'] = len(pdf.pages)
    except ImportError:
        # pdfplumber 未安装，尝试 PyPDF2
        try:
            import PyPDF2
            with open(pdf_path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                info['pages'] = len(reader.pages)
                if reader.metadata:
                    info['title'] = reader.metadata.get('/Title', '') or ''
        except Exception:
            pass
    except Exception:
        pass
    
    return info


def normalize_filename(name):
    """规范化文件名用于匹配"""
    name = Path(name).stem
    name = re.sub(r'[_\-\.]+', ' ', name)
    name = re.sub(r'\s+', ' ', name).strip()
    return name.lower()


def check_summarized(pdf_path):
    """
    检查该 PDF 是否已有总结。
    返回 (是否已总结, 总结文件路径)
    """
    if not REVIEWS_DIR.exists():
        return False, None
    
    pdf_norm = normalize_filename(pdf_path.name)
    
    for md_file in REVIEWS_DIR.glob('*.md'):
        # 策略1: 基于文件名匹配
        md_norm = normalize_filename(md_file.name)
        if pdf_norm in md_norm or md_norm in pdf_norm:
            return True, str(md_file.relative_to('.'))
        
        # 策略2: 检查内容中是否包含原始文件名（对应 Front Matter 中的 pdf_path/pdf_file）
        try:
            content = md_file.read_text(encoding='utf-8')
            if pdf_path.name in content and ('pdf_path:' in content or 'pdf_file:' in content):
                return True, str(md_file.relative_to('.'))
        except Exception:
            pass
    
    return False, None


def main():
    papers_dir = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_PAPERS_DIR
    papers_dir = Path(papers_dir).expanduser().resolve()
    
    if not papers_dir.exists():
        print(json.dumps({
            "error": f"目录不存在: {papers_dir}",
            "papers_dir": str(papers_dir)
        }, ensure_ascii=False))
        sys.exit(1)
    
    pdfs = find_pdfs(papers_dir)
    
    results = []
    unsummarized = []
    
    for pdf in pdfs:
        info = extract_pdf_info(pdf)
        summarized, review_file = check_summarized(pdf)
        info['summarized'] = summarized
        info['review_file'] = review_file
        
        results.append(info)
        if not summarized:
            unsummarized.append(info)
    
    output = {
        "papers_dir": str(papers_dir),
        "total": len(results),
        "summarized": len(results) - len(unsummarized),
        "unsummarized_count": len(unsummarized),
        "unsummarized": unsummarized,
        "all": results
    }
    
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
