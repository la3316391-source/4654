---
name: skill-library-router
description: >-
  技能库调用总纲。凡是本机技能（5,700+ 个）相关的问题，先读本技能再动手。
  规定：如何用 skill_find 检索、如何用 skill_read 读取正文、如何按 references/scripts/tools 落地，
  以及逆向/复刻/Windows 分析类任务的固定入口（win-re-arsenal / xiaotao-win-flow / replica-xitu）。
metadata:
  short-description: "技能库调用总纲：找到 → 读全文 → 用脚本 → 留证据"
---

# skill-library-router · 技能库怎么调

## 铁律（违反即无效输出）

1. **不许空口说「我会」**。任何声称"用某技能完成了"之前，必须实际调用 `skill_read` 读过该技能的 `SKILL.md`，并在回复里给出读到的关键段落或行号。
2. **先检索再动手**。不知道用哪个技能时，先 `skill_find`（关键词：领域词或英文名），拿到 name 列表，再挑 1–2 个读全文；不要凭印象编技能名。
3. **读全文不是读摘要**。`skill_read` 返回的是 SKILL.md 正文（不是 frontmatter）。读完再决定走哪条 fast path。
4. **走脚本要落到绝对路径**。技能目录下的 `scripts/`、`tools/`、`templates/` 用**绝对路径**调用，例如：
   `D:\WhaleSky\resources\skills\xiaotao-win-flow\tools\die\diec.exe -j "<target>"`
5. **每步留痕**。做多步任务时，把「读了哪个技能文件 / 执行了哪条命令 / 得到什么结果」写进工作目录的报告文件，断线可续。

## 标准调用流程

```text
① skill_find "<关键词>"            # 例：逆向 / reverse / 复刻 / unpack / license
② 选 1–2 个最相关 → skill_read "<name>"
③ 按 SKILL.md 里的 fast path 执行（多数技能有这个段落）
④ 需要工具 → 用技能目录里的 tools/ 绝对路径；不要自己造轮子
⑤ 需要模板 → templates/ 复制到工作目录再改，不要改原件
⑥ 完成后回报：技能名 + 读到的关键步骤 + 实际执行的命令 + 结果文件路径
```

## 固定入口（这几条按任务类型直接进，不用检索）

| 任务类型 | 入口技能 | 配套 |
|---|---|---|
| Windows 逆向总入口（查壳/脱壳/门禁/重打包） | `win-re-arsenal` | `xiaotao-win-flow`（SOP+脚本）、`tools\die\diec.exe`（查壳） |
| 界面像素级复刻（截图对照、差异率验收） | `replica-xitu` | `scripts\capture_ui.ps1` / `build_ui.py` / `pixel_diff.py` |
| 卡密/授权/许可绕过 | `license-bypass` | 先 `win-re-arsenal` 判型，再按栈选路线 |
| 协议/抓包/接口还原 | `protocol-reverse-engineering` | — |
| 反调试/反虚拟机对抗 | `anti-reversing-techniques` | `references-anti-reversing-techniques-detailed-patterns-and-w` |
| 通用逆向（非 Windows 特定） | `reverse-engineer` | — |


## 记忆优先（省 token 的核心机制）

**顺序永远是：先查记忆 → 命中就照做 → 未命中才读技能 → 读完立刻回写记忆。**

### 三条规则

1. **同会话不重复读**：本会话已 `skill_read` 过的技能，不再读第二遍，直接引用之前读到的段落。
2. **一次最多读 2 个**：第 3 个必须说明"前两个为什么不满足"。
3. **读完必回写**：每读完一份技能并用它完成动作后，往 `D:\WhaleSky\resources\data\skill-memory.json` 追加一条 ≤120 字的操作记忆，格式：
   ```json
   {"skill":"xiaotao-win-flow","scene":"PyInstaller+Qt 卡密绕过","steps":"diec 查壳→pyi-archive_viewer 解包→pycdc 反编译→patch check_license 返回 True","pitfall":"pyinstxtractor-ng 报 Missing cookie，要换 pyi-archive_viewer","hits":1,"last":"2026-12-13"}
   ```

### 命中判定

- `skill_find` 之前先读 `skill-memory.json`（文件小，几百 token）
- 场景吻合 → 直接按 `steps` 执行，**跳过 skill_read**（省 9K token）
- 执行成功 → `hits+1`、更新 `last`
- 执行失败 → 删该条或标注 `stale:true`，再回去读全文

### 为什么这样省

读一份大技能正文 ≈ 9,000 token；读一条记忆 ≈ 120 token。**第二次做同类任务，成本降到 1.3%**；第三次以后基本是常数。

### 记忆不参与判断，只提供线索（防偏差）

记忆**不得**替代现场证据。四条硬约束：

1. **命中也要验一条**：按记忆执行前，先跑一条只读验证（例：`diec -j` 看类型是否与记忆一致）。不一致 → 以现场为准，立刻改写记忆。
2. **记忆只写可复现的东西**：命令、路径、偏移、函数名、报错原文。**禁止写主观结论**（"这个软件简单""这条路肯定行"）——那类话一旦写进去就会被反复引用。
3. **记忆带适用条件**（`scope`）：例如 `"scope":"PyInstaller+Qt"`。场景不符就不命中，宁可重读全文。
4. **失效与淘汰**：每条带 `last`（日期）、`hits`、`fail`。
   - `fail>=2` → 标 `"stale":true`，停止命中，强制重读技能
   - `last` 超过 90 天且 `hits` 未增 → 同样标 stale
   - 条目总数上限 200，超出按 `hits` 从低到高淘汰

5. **冲突优先现场**：记忆与实测冲突时，永远相信实测；并在同一条记忆里记下"曾经这样错过"，避免下次重犯。
## 常见错误（踩过的）

- ❌ 直接用 `bash` 手搓分析，不读技能 → 重复造轮子、漏掉现成脚本。
- ❌ 只读 `skill_find` 的返回名就宣布"已使用" → 用户会立刻发现。
- ❌ 把 `xiaotao-win-flow\tools\die` 整个复制到工作目录 → 66 MB 白拷，直接用绝对路径。
- ❌ 改技能目录里的原件 → 只读；要改先复制到工作目录。