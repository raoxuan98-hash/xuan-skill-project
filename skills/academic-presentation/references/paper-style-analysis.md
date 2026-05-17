# 用户论文写作风格分析（LR-RGDA & HopDC）

> 基于用户本人论文《LR-RGDA & HopDC》的完整阅读分析。该论文发表于 ICML 2026（投稿中），代表了用户最自然、最习惯的学术写作风格。

---

## 一、整体写作逻辑

### 1.1 经典漏斗式 Intro

用户的 intro 遵循严格的"漏斗"结构：

| 段落 | 目的 | 手法 |
|:-----|:-----|:-----|
| P1 | 铺背景 | 大领域趋势 → 具体到子领域（CIL with ViTs） |
| P2 | 指问题 | 将 Stage-2 分解为两个子问题，逐一引用文献 |
| P3 | 寻解药 | 回顾最相关的基础方法（LDA / QDA / GDA），由简入繁 |
| P4 | 找 Gap | 提出 RGDA 的优点，但指出其致命缺陷（𝒪(Cd²) 复杂度） |
| P5-P6 | 给方案 | 引入 LR-RGDA 和 HopDC，引用 Figure 1/2 建立直觉 |
| P7 | 列贡献 | 显式的编号贡献列表 |

### 1.2 核心递进模式：由简入繁 + Gap 驱动

用户最擅长的结构是 **逐层递进**，每一步都由"上一个方法有什么不足"来驱动：

```
LDA（共享协方差，快但太简）
  → QDA（类特定协方差，准但太慢）
    → RGDA（正则化折中，Bayes 最优但 𝒪(Cd²)）
      → LR-RGDA（低秩分解，又快又准）
```

每个过渡都使用对比式修辞：
- "RGDA relaxes the homoscedastic assumption by..."
- "Our proposed LR-RGDA bridges the gap between the speed of LDA and the expressivity of RGDA."

### 1.3 实验叙事：三段式

每个实验结果的叙述都遵循 **Observation → Explanation → Implication**：
1. *Observation*：图中展示了什么
2. *Explanation*：为什么会这样
3. *Implication*：对方法意味着什么

---

## 二、公式习惯与符号体系

### 2.1 变量命名规范

| 类型 | 记号 | 例子 |
|:-----|:-----|:-----|
| 标量 | 斜体小写 | C, d, r, t, n, α₁, τ |
| 向量 | **粗体小写** | **x**, **μ**_c_, **w**_c_, **u**_c_ |
| 矩阵 | **粗体大写** | **Σ**_c_, **B**, **U**_c_, **M**_c_ |
| 希腊统计量 | **粗体希腊** | **μ**_c_, **Σ**_c_, **Δ**_c_^est |
| 集合/函数 | 花体 | 𝒟_t_, 𝒴_t_, ℋ_t_, ℒ_CE_, 𝒢_c_ |
| 网络/模型 | 花体 | ℱ_θ_, 𝒞_φ_ |

### 2.2 上标标记系统

| 上标 | 含义 | 例子 |
|:-----|:-----|:-----|
| `reg` | 正则化 | **Σ**_c_^reg |
| `old` / `new` | 时间态 | **F**^old, **F**^new |
| `est` | 估计值 | **Δ**_c_^est |
| `cal` | 校准后 | **Z**_c_^cal |
| `proj` | 投影相关 | **P**_c_^proj |

### 2.3 下标标记系统

| 下标 | 含义 | 例子 |
|:-----|:-----|:-----|
| `c` | 类级别 | **μ**_c_, **Σ**_c_ |
| `t` | 任务级别 | 𝒟_t_, 𝒴_t_ |
| `avg` | 全局平均 | **Σ**_avg_ |

### 2.4 公式书写风格

1. **全局编号**：所有重要公式顺序编号 (1)-(40)
2. **比例记号**：判别函数用 `∝` 而非 `=`
3. **维度标注**：矩阵后显式标注维度，如 **U**_c_ ∈ ℝ^{d×r}
4. **复杂度嵌入正文**：Big-O 直接写在句子中
5. **Underbrace 分组**：证明中用 underbrace 标注各项含义
6. **对齐环境**：多行公式使用 aligned 环境
7. **QED 结束**：证明以 `□` 结尾

---

## 三、语言风格特征

### 3.1 概念包装能力

善于将观察提炼为易记的术语：
- "efficiency-accuracy dilemma"
- "spectral concentration"
- "feature space rectification"
- "upper-left universality"

### 3.2 对比式修辞

大量使用对立/对比结构：
- "frozen baseline" vs. "fine-tuned counterpart"
- "coarse-grained tasks" vs. "fine-grained datasets"
- "global parameter" vs. "local interpolation"

### 3.3 从具体到泛化

先给 dataset-specific 结果，再提升到 universal claims：
> "Crucially, these consistent gains across the full spectrum of classifiers... substantiate HopDC as a versatile and classifier-agnostic solution."

### 3.4 视觉-文本紧耦合

- 图注很 substantial，重复核心 takeaway
- 正文频繁精确引用子图
- "As illustrated in Figure X..." 是标准过渡句式

---

## 四、汇报时的启示

基于上述分析，帮助用户做汇报时应当：

1. **Intro 严格按漏斗结构**：背景 → 问题拆解 → 方法回顾 → Gap → 方案 → 贡献
2. **方法介绍用"由简入繁+Gap驱动"**：每一步都说清楚"上一个方法哪里不够好"
3. **公式遵循用户的符号体系**：粗体向量/矩阵、花体集合、希腊粗体统计量、上标/下标系统
4. **实验结果用三段式叙事**：Observation → Explanation → Implication
5. **适当包装概念**：给核心 insight 起一个 catchy 的名字
6. **对比是核心修辞武器**：frozen vs. fine-tuned、coarse vs. fine、global vs. local
7. **从具体数据泛化到普遍结论**：先摆数字，再说"这说明……"
