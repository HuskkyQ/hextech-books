# 海克斯搭配文档 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 生成覆盖 173 位英雄和 198 个当前海克斯的两份机制型搭配指南，并将本地项目关联到指定 GitHub SSH 仓库。

**Architecture:** 使用现有三份原始数据文档作为权威输入，通过一个独立生成脚本解析英雄技能、海克斯效果和装备属性，再用可审计的机制标签与规则生成两份 Markdown。另设独立验证脚本检查覆盖数量、名称集合、理由完整性和残留占位符，避免把旧检索表中的已移除海克斯带入结果。

**Tech Stack:** Python 3 标准库、Markdown、Git。

---

### Task 1: 初始化 Git 并配置远程

**Files:**
- Create: `.git/`
- Create: `.gitignore`

- [ ] **Step 1: 初始化仓库**

Run: `git init -b main`

Expected: 本地仓库创建成功，当前分支为 `main`。

- [ ] **Step 2: 配置远程**

Run: `git remote add origin git@github.com:HuskkyQ/hextech-books.git`

Expected: `git remote -v` 显示相同的 fetch 与 push URL。

- [ ] **Step 3: 添加最小忽略规则**

创建 `.gitignore`，内容仅包含：

```gitignore
__pycache__/
*.pyc
.DS_Store
```

- [ ] **Step 4: 验证远程状态**

Run: `git ls-remote origin`

Expected: 命令成功；空输出表示远程为空，不执行拉取或推送。

### Task 2: 建立搭配生成器

**Files:**
- Create: `generate_synergy_guides.py`
- Read: `英雄技能数据.md`
- Read: `海克斯大乱斗强化符文详解.md`
- Read: `海克斯大乱斗装备数据.md`
- Read: `ds_英雄海克斯适配检索表.md`
- Read: `ds_英雄装备适配检索表.md`

- [ ] **Step 1: 编写解析断言**

生成器首先解析三个权威文档，并在继续前断言：

```python
assert len(champions) == 173
assert len(augments) == 198
assert {"白银阶", "黄金阶", "棱彩阶"} == set(augment_tiers)
```

- [ ] **Step 2: 定义机制标签**

为英雄、海克斯和装备使用统一标签集合：

```python
TAGS = {
    "普攻", "攻击特效", "攻速", "暴击", "攻击力", "法强", "技能伤害",
    "持续伤害", "灼烧", "控制", "位移", "移速", "攻击距离", "生命值",
    "护甲", "魔抗", "法力值", "技能急速", "治疗", "护盾", "吸血",
    "召唤物", "终极技能", "雪球", "任务", "经济", "装备升级",
}
```

- [ ] **Step 3: 以技能文本提取英雄机制**

从被动、Q、W、E、R描述识别多段攻击、持续伤害、控制、位移、回复、护盾、召唤物和生命/法力转化；角色定位和攻击类型只作为补充，不能覆盖技能文本证据。

- [ ] **Step 4: 建立可解释评分**

每个英雄与海克斯组合使用以下分数：

```python
score = direct_trigger * 5 + tag_overlap * 2 + scaling_loop * 3 - conflict * 6
```

输出推荐时必须同时输出触发证据、收益结果和条件限制；无直接证据的泛用属性最多列为备选。

- [ ] **Step 5: 建立海克斯与装备联动评分**

优先级依次为：

```text
直接装备升级 > 属性转化闭环 > 同属性放大 > 提高触发频率 > 生存补足
```

任务型装备海克斯仅推荐其指定装备；地图或召唤师技能型海克斯允许输出“无刚需装备”。

### Task 3: 生成英雄与海克斯搭配指南

**Files:**
- Create: `英雄与海克斯搭配指南.md`

- [ ] **Step 1: 生成前言与机制索引**

写入版本、日期、覆盖数量、判断框架和按“普攻/暴击/持续伤害/治疗护盾/控制/位移/召唤物/生命值/法力值/终极技能/雪球”分类的英雄索引。

- [ ] **Step 2: 生成 173 个英雄条目**

每个英雄包含以下固定字段：

```markdown
### 英雄称号 · 英雄名
- **定位与机制**：
- **核心海克斯**：
  - **海克斯名**：英雄技能 → 海克斯触发 → 实战收益。
- **条件型选择**：
- **装备方向**：
- **避坑提示**：
```

核心海克斯为 3–6 个；推荐名称必须属于当前 198 个海克斯集合。

- [ ] **Step 3: 清理旧检索表污染**

生成结果不得包含“激光治疗”“护甲提升”“冰爆护甲”“法术工艺”等不在当前 198 项集合中的旧名称。

### Task 4: 生成海克斯与装备搭配指南

**Files:**
- Create: `海克斯与装备搭配指南.md`

- [ ] **Step 1: 生成属性分类目录**

按十二类机制组织正文：普攻、暴击、技能法强、持续伤害、技能循环、坦克、治疗护盾、位移距离、法力转化、控制辅助、召唤物雪球、任务经济。

- [ ] **Step 2: 生成 198 个海克斯条目**

每个海克斯包含：

```markdown
### 海克斯名（阶位）
- **效果摘要**：
- **属性标签**：
- **核心装备**：
- **联动链路**：
- **适用英雄类型**：
- **限制与冲突**：
```

核心装备名称必须存在于 `海克斯大乱斗装备数据.md`；没有装备依赖时明确写“无刚需装备”。

- [ ] **Step 3: 生成按名称排序的索引**

文末列出 198 个海克斯及其所属机制分组，便于全文搜索和后续结构化迁移。

### Task 5: 自动验证两份文档

**Files:**
- Create: `verify_synergy_guides.py`
- Read: `英雄与海克斯搭配指南.md`
- Read: `海克斯与装备搭配指南.md`

- [ ] **Step 1: 验证覆盖**

Run: `python3 verify_synergy_guides.py`

Expected:

```text
英雄覆盖：173/173
海克斯覆盖：198/198
当前海克斯名称引用：通过
装备名称引用：通过
理由完整性：通过
占位符检查：通过
```

- [ ] **Step 2: 执行人工抽样**

抽查至少以下机制代表：

```text
安妮（爆发与控制）
奥拉夫（普攻与吸血）
瑞兹（法力转化）
索拉卡（治疗护盾）
辛吉德（持续伤害）
亚索（暴击与位移）
约里克（召唤物）
努努和威朗普（雪球与治疗）
斯莫德（成长与技能暴击）
梅尔（护盾与技能反制）
```

每个抽样条目必须能从技能文本解释至少三个核心推荐。

- [ ] **Step 3: 检查工作区变更**

Run: `git status --short`

Expected: 只出现规格、计划、生成脚本、验证脚本、两份新指南、`.gitignore` 和用户已有未跟踪文件；不删除或改写用户原始数据。

