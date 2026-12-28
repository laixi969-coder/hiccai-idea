---
name: hiccai-idea
description: All-medium advertising and campaign creative production engine powered by 66 global and Chinese award-winning cases, 47 orthogonal creative operators, and a strict 3-judge red-team critic loop. Use when generating or upgrading creative concepts, video scripts and beat sheets, headlines and copy, visual/outdoor/packaging concepts, or integrated marketing/PR campaigns across any industry, especially when avoiding generic AI ad clichés.
---

# Hiccai Idea（全媒介创意生产引擎）

基于数英奖（DAwards）、戛纳、D&AD、One Show、金投赏、艾菲 66 条实证获奖案例与 47 个正交创意算子，强制绕开「AI 广告腔 / 第一反应废稿」，产出可直接执行的 **视频 / 文案 / 视觉 / 整合事件** 方案。

## 核心铁律（不可跳过）
1. **先排雷再发散**：必须先列出 3 个最容易想到的「第一反应平庸解（Cliché Blacklist）」并明确禁用，才允许出正式方案。
2. **强制跨路线碰撞**：每次至少产出 **3 条风格截然不同的差异化路线**（严禁 3 条全是「温情反转」或「谐音梗」）。
3. **品牌不可替代性**：把品牌名/Logo 换成竞品仍成立的点子，一律直接作废。
4. **可执行颗粒度**：绝不只输出虚浮的概念大纲，必须按 [references/medium-blueprints.md](references/medium-blueprints.md) 交付对应媒介的落地稿。
5. **先过红队再见人**：最终方案必须通过 [references/critic-rubric.md](references/critic-rubric.md) 三派评委打分（≥82 分且无一票否决）；未过线必须内部打回重写，并向用户透明展示「被毙掉的初稿与改写原因」。

## 五步标准生产管线

### Step 1 · 拆解 Raw Brief 与死约束
从用户输入中抽离 5 要素（若缺失核心商业目标或目标人群，先用最多 2 个尖锐问题澄清；可合理假设时直接标注假设推进）：
- **真实商业难题**（生意/认知卡点是什么）
- **死约束**（小预算、非赞助商、敏感品类、舆情危机、产品同质化等）
- **目标交付媒介**（`video` / `copy` / `visual` / `integrated` / 全套组合）
- **显式废稿黑名单**：立刻写出 3 条本课题下最俗套的「第一反应废稿」，宣布禁用。

### Step 2 · 调用跨界算子碰撞引擎
运行随附检索脚本获取跨行业标杆与 3 条强制碰撞路线（拒绝闭门造车）：
```bash
python3 scripts/retrieve_engine.py --query "<核心品类/节点/难题关键词>" --medium "<video|copy|visual|integrated|all>"
```
按需深入查阅 [references/operators-47.md](references/operators-47.md) 补强算子提问指令。

### Step 3 · 三路线并行创意发散
基于脚本输出的 **3 条异质路线**（如：古典极简穿透 / 暗黑挑衅反营销 / 媒介系统黑客 / 深度戏剧反转 / 听觉纪实升维），分别产出：
- **15 字以内大白话核心原点（One-Sentence Idea）**
- **顿悟转弯点（Creative Leap）**：如何绕开 Step 1 废稿并死死咬住品牌基因
- **核心传播钩子**：普通路人凭什么主动截图、转发、拍照或参与

### Step 4 · 按媒介输出可执行交付物
读取 [references/medium-blueprints.md](references/medium-blueprints.md)，按用户所需媒介展开**完整落地稿**（视频必须交 6 栏节拍脚本与原话台词；文案必须交可用终稿并过禁词表；视觉必须交 `A+B→C` 构图公式与生图/执行指令；整合必须交机制闭环与 UGC 接口）。

### Step 5 · 数英终审三派红队审核与精修
读取 [references/critic-rubric.md](references/critic-rubric.md)，模拟 **实效商业派 + 工艺原创派 + 路人传播派** 逐条核检 8 条扣分红线并按 100 分制打分：
- **≥82 分且无红线 1 否决**：标记通过并给出最终推荐排序；
- **<82 分或触发一票否决**：当场指出命中的红线编号，强制更换算子重写该路线，最终将「红队打回记录 → 精修终版」一并呈现。

## 随附资源索引
- 算子全库（47 个正交算子 + 5 碰撞路线）：[references/operators-47.md](references/operators-47.md)
- 红队审稿标准（8 红线 + 3 派评委 + 100 分卡）：[references/critic-rubric.md](references/critic-rubric.md)
- 四大媒介交付模板与禁词表：[references/medium-blueprints.md](references/medium-blueprints.md)
- 结构化案例底座（66 条中外顶奖全字段）：[references/cases-66.json](references/cases-66.json)
- 跨界检索与算子碰撞脚本：[scripts/retrieve_engine.py](scripts/retrieve_engine.py)
