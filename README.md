# SM-PPT

[![License: MIT](https://img.shields.io/badge/license-MIT-1F4E5F.svg)](LICENSE)
[![Release](https://img.shields.io/badge/release-v1.0.0-4A8798.svg)](https://github.com/Siumingkm/sm-ppt/releases)

一个给 AI Agent 用的演示文稿（PPT / 幻灯片）制作技能：**先把讲稿写对，再把页面做对。**

做 PPT 真正的成本不在排版，在"讲什么"和"讲多久"。这个技能把这件事拆成五个确认闸，每个闸都有明确的交付物和通过标准，不让 agent 一口气生成四十页然后发现方向全错。

## 两条入口

```
A 线：只有主题 ──► 五问 ──► 框架 ──► 讲稿定稿 ──┐
                                                  ├──► 大纲 ──► 模板 ──► 批量制作 ──► 备注回写 ──► 交付
B 线：已有讲稿 ───────────────────────────────────┘
C 线：已有 PPTX ──► 审计 ──► 改造（保留原有文字与备注）
```

A 线走完自动汇入 B 线——定稿的讲稿就是 B 线的源材料。

## 五个确认闸

| 闸门 | 交付物 | 通过标准 |
|---|---|---|
| G1 参数 | 五问清单 | 主题、演讲者身份、听众、场合、时长（或字数）明确 |
| G2 框架 | 板块结构 + 各板块时长字数配额 | 板块 4–6 个，时长累计等于总时长 |
| G3 讲稿 | 可照读的完整讲稿 | 字数落在配额 ±15% |
| G4 大纲 | 逐页清单 | 页数落在时长对应区间，一页一内容 |
| G5 模板 | 封面/目录/章节/内容页 A/内容页 B/封底 样张 | 配色、字体、字号、图文比例确认 |

**G5 不可跳。** 跳过它不是省一步，是把几十页的返工提前埋进去。

## 目录

```
sm-ppt/
├── SKILL.md                          流程主干与五闸
├── references/
│   ├── workflow-no-script.md         A 线：五问、框架模板、讲稿写作规范
│   ├── workflow-with-script.md       B 线：大纲、模板、批量、备注；C 线：改造
│   ├── visual-spec.md                文字密度、配图规则、手绘风格、配色派生、出图参数
│   └── execution.md                  平台命令、备注写法、坑位清单
├── scripts/
│   ├── word_budget.py                时长 / 字数 / 页数 / 每页备注字数 三向换算
│   └── deck_check.py                 制作清单体检：结构页配图、行数上限、备注分布、时长匹配
├── assets/manifest.example.json      deck_check 的输入示例
└── examples/                         5 页脱敏样张：逐页文字、清单与五张配图
```

## 安装

把整个文件夹放进你的 skills 目录即可，例如：

```
~/.doubao/agent_mode/workspace/.user_skills/sm-ppt
~/.claude/skills/sm-ppt
```

> 目录名与 `name` 必须是 `sm-ppt`（小写连字符是技能命名规范）；对外展示名仍写作 **SM-PPT**。

`SKILL.md` 顶部的 `name` 与 `description` 是触发入口，`description` 里已经列全了该用的场景。

## 快速试用

```bash
# 45 分钟党课，需要多少字、多少页、每页备注多长
python scripts/word_budget.py --minutes 45 --genre party

# 只有 8000 字稿子，讲下来大概多久
python scripts/word_budget.py --words 8000 --genre report

# 制作清单体检
python scripts/deck_check.py assets/manifest.example.json
```

`word_budget.py` 的体裁参数：`party`（党课/正式讲话）、`lecture`（培训授课）、`report`（工作汇报）、`demo`（说课/路演）、`roundtable`（座谈圆桌）。

## 示例

`examples/` 里有一份 5 页脱敏样张，可以直接看"五道闸跑完之后成品长什么样"：

- `examples/sample-deck.md` — 逐页文字稿：页面文字、配图说明、可照读备注
- `examples/sample-manifest.json` — 对应清单，跑 `python scripts/deck_check.py examples/sample-manifest.json` 复核
- `examples/images/` — 五张配图，手绘线稿加淡彩，共用一套三色

结构页四类各一张主视觉且都不是装饰图；内容页只有 3 行要点，长解释全部进备注；五张图只取深青、浅青、暖米三色。

## 设计主张

- **页面是提词板，不是文档。** 每页 ≤5 行、单行 ≤22 字、正文 ≥18pt，超了就拆页不缩字号。
- **该配图的地方必须有图。** 封面、目录、章节过渡、封底四类结构页各一张主视觉，缺一算未完成；内容页文字 ≤3 行时配与内容直接相关的插图。
- **插图不是装饰。** 默认手绘线稿加淡彩，画面内不出现文字，取色只来自主题色三档派生。
- **讲稿进备注。** 每页备注视该页时长为 200–600 字的可照读文本，交付时回算命数是否匹配目标时长。

## 平台

流程本身与平台无关，`references/execution.md` 以飞书幻灯片（lark-cli slides）为例给出命令与坑位。换成 PowerPoint、Keynote、Google Slides 时，只需替换执行章节，五闸与两份 workflow 不用动。

## License

MIT