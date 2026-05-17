# Academic Search Strategies
# 学术搜索策略

> 用于深度调研阶段的 Web 搜索指导。当需要查找学术论文、benchmark、技术细节时使用。
> Use when searching academic papers, benchmarks, and technical details during deep research.

## Search Sources / 搜索源

### Primary Academic Sources / 主要学术来源
- **Google Scholar** (scholar.google.com) — 综合学术搜索引擎，支持高级搜索
- **arXiv** (arxiv.org) — 计算机科学、物理学等预印本
- **Semantic Scholar** (semanticscholar.org) — AI 驱动的学术搜索，含引用网络
- **Hugging Face Papers** (huggingface.co/papers) — ML/AI 每日/每月热门论文
- **DBLP** (dblp.org) — 计算机科学文献索引
- **ResearchGate** (researchgate.net) — 学术社交网络
- **ACM Digital Library** (dl.acm.org) — 计算机科学会议/期刊
- **IEEE Xplore** (ieeexplore.ieee.org) — 电子工程/计算机科学
- **Papers With Code** (paperswithcode.com) — 论文 + benchmark + 代码

### Chinese Academic / 中文学术来源
- **知网 CNKI** (cnki.net) — 中文学术论文
- **万方数据** (wanfangdata.com.cn) — 中文学术资源
- **百度学术** (xueshu.baidu.com) — 综合学术搜索
- **AMiner** (aminer.cn) — AI 领域学术搜索

## Query Strategies / 查询策略

### Paper Lookup / 论文查找
- 精确标题：用引号包围 `"Attention Is All You Need"`
- 作者搜索：`author:"Zhengxiao Du" OR author:"Josh Achiam"`
- 年份范围：`2023..2025` 或 `after:2023`
- 会议限定：按会议名搜索（NeurIPS, ICML, CVPR, ACL 等）
- DOI 搜索：直接搜索 DOI 号

### Benchmark & Evaluation / 评测与 Benchmark
- 搜索 `{dataset_name} benchmark leaderboard`
- 搜索 `{task_name} SOTA 2025`
- 搜索 `{method_name} evaluation results`
- PapersWithCode 上查找 SOTA 排行

### Citation Tracking / 引用追踪
- Google Scholar 查看引用量和引用网络
- 反向引用追踪：高引论文会引出该领域关键工作
- 论文的 "Related Work" 部分是极好的线索来源

### Code & Implementation / 代码与实现
- GitHub 搜索官方实现：`{paper_name} official implementation`
- GitHub 搜索社区复现：`{paper_name} pytorch implementation`
- Hugging Face 搜索已集成模型

## Search Pattern for Deep Research
## 深度调研搜索模式

对每个调研字段，按以下优先级搜索信息：
For each research field, search in this priority order:

1. **Direct search** / 直接搜索：`{item_name} {field_name}` → 最精确
2. **Review/overview** / 综述搜索：`survey of {topic}` → 全局信息
3. **Comparison** / 比较搜索：`{item_name} vs competitor` → 对比信息
4. **Details** / 细节搜索：`{item_name} technical details` → 深入信息
5. **Community** / 社区讨论：Reddit、知乎、Twitter/X 辅助验证
