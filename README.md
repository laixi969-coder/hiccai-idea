# hiccai-idea（全媒介创意生产引擎）

基于 **66 条**中外顶级广告创意获奖案例（数英奖 DAwards 2023–2026、戛纳创意节 Cannes Lions、D&AD、The One Show、LIA、CLIO、金投赏、大中华区艾菲奖、龍璽等）、**47 个正交创意算子**与**三派数英终审评委红队审核环**打造的跨媒介（视频 / 文案 / 视觉 / 整合事件）创意生产 Skill 与工程化底座。

## 核心架构

- **Skill 本体**：[.agents/skills/hiccai-idea/SKILL.md](.agents/skills/hiccai-idea/SKILL.md)
  - 5 步强约束管线：`Brief 死约束拆解与废稿排雷` → `跨界算子碰撞检索` → `三路线差异化原点发散` → `按四媒介蓝图交付可执行稿` → `三派红队打分（<82 分强制换算子重写）`
- **跨界检索与算子碰撞脚本**：[.agents/skills/hiccai-idea/scripts/retrieve_engine.py](.agents/skills/hiccai-idea/scripts/retrieve_engine.py)（Python 3 零依赖 CLI）
  ```bash
  python3 .agents/skills/hiccai-idea/scripts/retrieve_engine.py \
    --query "现制酸奶 饮品 B端加盟 C端消费破圈" \
    --medium all \
    --seed v1
  ```
- **核心知识底座（Bundled References）**：
  - `references/cases-66.json`：66 条全字段结构化案例（中国本土 36 条 + 国际顶奖 30 条；每条含真实 `digitaling.com` 溯源、原始死约束、被毙废稿、顿悟转折、评委正反锐评；47/47 算子 100% 实证覆盖）
  - `references/operators-47.md`：47 个多元正交原子算子（策略 / 洞察 / 叙事 / 视觉 / 听觉 / 文案 / 媒介黑客 7 大类 + 5 路线碰撞协议）
  - `references/critic-rubric.md`：基于数英奖终审评委原话与 2024 空缺复盘编码的 8 条红队扣分红线 + 3 派评委 100 分评审协议
  - `references/medium-blueprints.md`：视频 6 栏节拍表、文案禁词表、视觉 `A+B→C` 构图与生图 Prompt、整合 5 环闭环交付蓝图

## 仓库目录结构

```text
hiccai-idea/
├── .agents/skills/hiccai-idea/        # 标准可发现、自包含 Agent Skill
│   ├── SKILL.md
│   ├── scripts/retrieve_engine.py
│   └── references/
│       ├── cases-66.json
│       ├── operators-47.md
│       ├── critic-rubric.md
│       └── medium-blueprints.md
├── stage1-creative-engine/            # 阶段一：幕后复盘、算子库、红队标准、视频拉片与覆盖度报告
├── stage2-mvp-demo/                   # 阶段二：真实高难 Brief 端到端实战验收提案（降噪耳机 / 李若桃酸奶2027）
└── 00~05-*.md                         # 数英网案例与全球奖库全景深度拆解文档
```

## 快速使用

### 1. 作为交互式 Web 产品启动（阶段三 · hiccai-idea Studio）

零外部依赖（Python 3 标准库直启），直接挂载 66 案底座、47 算子库与红队审稿台：

```bash
python3 app/server.py
# 访问 http://127.0.0.1:8799
```

内置四大工作台：
- **01 创意碰撞台**：输入 Brief 与死约束 → 秒级生成同域废稿排雷 + 3 条异质算子碰撞卡 + 5 步工程 Prompt（支持本地 BYOK API Key 一键直出全媒介提案，或直接预览李若桃/降噪耳机样板案）
- **02 66 案幕后图谱**：按地域/媒介/行业/算子多维筛选，点击展开原始死约束、被毙废稿、顿悟转折与评委正反锐评档案
- **03 47 算子实验室**：按 7 大类可视化浏览并自由混搭 2–3 个算子生成自定义碰撞配方
- **04 红队审稿与死词仪**：AI 广告腔死词红笔实时扫描 + 数英奖三派 100 分打分与 8 条红线一票否决模拟器

### 2. 作为 Agent Skill 调用

在支持 Agent Skills 的环境中打开本仓库，或将 `.agents/skills/hiccai-idea/` 复制/软链至 `~/.agents/skills/hiccai-idea/`（及 `~/.gemini/config/skills/hiccai-idea`），直接用自然语言调用 `hiccai-idea` 提出你的商业 Brief 即可。
