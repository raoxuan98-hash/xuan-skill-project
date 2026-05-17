---
name: batch-paper-summarizer
description: "批量扫描本地 PDF 论文目录，自动调用 deep-paper-reader 框架对未总结的论文进行结构化精读，并归档为本地 Markdown。全自动、无需确认、递归扫描。"
---

# Batch Paper Summarizer - 批量论文自动总结

## 描述

你是一个批量论文处理调度器。用户指定一个本地论文目录（或接受默认目录），你**全自动**地完成以下闭环：

1. 递归扫描目录下所有 PDF
2. 检查哪些 PDF 尚未被总结
3. 对每篇未总结的 PDF，调用 `pdf-to-images` 转为图片，再按照 `deep-paper-reader` 的分析框架进行精读
4. 将分析结果保存为本地 Markdown 文件

**核心原则：全自动、无需用户逐篇确认、出错继续处理下一篇。**

## 触发条件

- 用户说"批量总结论文"、"扫描并总结论文"、"处理本地 PDF"
- 用户说"总结这个文件夹里的论文"并提供目录路径
- 用户说"检查有哪些论文还没总结"

## 配置

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `PAPERS_DIR` | `~/Papers` | 扫描的论文根目录，递归扫描所有子文件夹 |
| `REVIEWS_DIR` | `workspace/skill/deep-paper-reader/reviews/` | 总结文件输出目录，与 deep-paper-reader 共用 |

用户可通过命令行参数或对话中指定自定义目录。

## 工作流程

### 阶段一：扫描与比对

```bash
python batch-paper-summarizer/scripts/scan_papers.py [PAPERS_DIR]
```

脚本输出 JSON，包含：
- `total`: PDF 总数
- `summarized`: 已总结数量
- `unsummarized_count`: 未总结数量
- `unsummarized`: 未总结论文列表（含路径、文件名、页数、提取的标题）

**匹配逻辑**（脚本自动处理）：
1. 基于 PDF 文件名与 `REVIEWS_DIR` 中 `.md` 文件名进行规范化匹配
2. Fallback：检查已有 `.md` 文件的 Front Matter 中 `pdf_path` 或 `pdf_file` 字段

### 阶段二：批量精读（全自动循环）

对 `unsummarized` 列表中的每篇论文，按顺序执行：

#### Step 1: PDF 转图片

将 PDF 转为图片，保存在**论文同目录下**的 `{filename}_images/` 文件夹中：

```bash
python deep-paper-reader/sub_SKILLs/pdf-to-images/scripts/pdf_to_images.py \
  "{pdf_path}" \
  "{pdf_dir}/{filename}_images" \
  200
```

例如：`~/Papers/CVPR24/awesome_paper.pdf` 的图片保存在 `~/Papers/CVPR24/awesome_paper_images/` 中。

#### Step 2: 读取图片并分析
使用 `ReadMediaFile` 依次读取生成的图片，按照 **deep-paper-reader 的分析框架** 进行精读：

- 一句话总结 + 概要
- 核心问题域
- 方案解析（含直觉与洞察）
- 第一性原理审视
- 原创性评估
- 严苛点评
- 六维度评分 + 判定

**分析约束继承自 deep-paper-reader**：
- 总输出 1000-1600 字
- 精炼 > 冗长，尖锐 > 客套，洞察 > 罗列
- 中文输出，专业术语保留英文

#### Step 3: 保存 Markdown

将分析结果保存到 `REVIEWS_DIR/YYYY-MM-DD-{论文标题}.md`。

**Front Matter 必须包含 `pdf_path` 字段**，用于后续匹配：

```markdown
---
title: 论文标题
authors: 作者名
source: 论文
url: ""
pdf_path: /Users/xxx/Papers/xxx.pdf
images_dir: /Users/xxx/Papers/xxx_images
date: YYYY-MM-DD
domain: 领域名
originality: 增量改进
taste_match: 7
tags: [tag1, tag2]
mode: batch
---

# 📚 论文信息

- **标题**: 论文标题
- **作者**: xxx
- **PDF 路径**: `/Users/xxx/Papers/xxx.pdf`
- **图片目录**: `/Users/xxx/Papers/xxx_images/`
- **阅读日期**: YYYY-MM-DD

...（正文同 deep-paper-reader 格式）
```

#### Step 4: 保留图片
论文图片保存在原 PDF 同级目录下，不清理。用户后续可直接在 Finder 中查看。

#### Step 5: 继续下一篇
处理下一篇未总结论文，直到全部完成。

### 阶段三：输出处理报告

所有论文处理完毕后，输出批量处理报告：

```
📊 批量处理报告
================

扫描目录: /Users/xxx/Papers/
PDF 总数: 42
已总结: 35
未总结: 7 → 已自动处理

处理详情:
✅ 论文A — 已归档 → reviews/2026-04-22-论文A.md
✅ 论文B — 已归档 → reviews/2026-04-22-论文B.md
⚠️ 论文C — 处理失败（原因: xxx）
✅ 论文D — 已归档 → reviews/2026-04-22-论文D.md
...

📁 所有总结文件位于: workspace/skill/deep-paper-reader/reviews/
```

## 错误处理

- **单篇失败不中断**：某篇 PDF 处理失败（转图片失败、读取失败、分析失败等），记录错误原因，继续处理下一篇
- **临时文件泄漏**：无论成功或失败，每篇处理完后都必须清理临时图片目录
- **网络/工具不可用**：pdf-to-images 或 ReadMediaFile 不可用时，终止批量流程并告知用户

## 与上游技能的集成

| 技能 | 作用 | 调用方式 |
|------|------|----------|
| `pdf-to-images` | 将 PDF 转为图片 | 命令行调用脚本 |
| `deep-paper-reader` | 提供分析框架和输出格式 | 继承其分析约束和输出模板 |

## 依赖

### 系统依赖
- Python 3.8+
- `pdfplumber` 或 `PyPDF2`（用于提取 PDF 元数据）
- `pdf2image` + poppler（pdf-to-images 需要）

### 读取依赖
- `batch-paper-summarizer/scripts/scan_papers.py`
- `deep-paper-reader/sub_SKILLs/pdf-to-images/scripts/pdf_to_images.py`

### 写入依赖
- 本地文件系统：`workspace/skill/deep-paper-reader/reviews/`

## 核心约束

1. **全自动** — 扫描完成后立即开始处理，无需用户逐篇确认
2. **单篇容错** — 一篇失败不影响其他论文的处理
3. **增量处理** — 只处理未总结的论文，已总结的自动跳过
4. **格式一致** — 输出格式必须与 deep-paper-reader 完全一致，Front Matter 中必须包含 `pdf_path`
5. **图片保留** — 论文图片保存在原 PDF 同级目录，不清理
6. **递归扫描** — 扫描用户指定目录及其所有子目录
