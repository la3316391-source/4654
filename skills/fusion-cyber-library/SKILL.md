---
name: fusion-cyber-library
description: 随包 1482 个安全技能的总网关（Anthropic 818 个 + Codex 可读技能 664 个）。遇到跨领域安全任务、专业 DFIR/云/AD/威胁狩猎/AI 安全/漏洞研究等需求，或 fusion-* 与 reverse-skill 模块没有直接覆盖时加载，按 INDEX.md 与 CODEX-INDEX.md 搜索并读取对应 SKILL.md。
---

# 随包 Cyber Skills 总网关（818 + 664 = 1482 个技能）

本插件随包收录两套安全/工程技能：

- **Anthropic Cybersecurity Skills**：`vendor/anthropic-cybersecurity-skills/skills/`，818 个结构化技能，46 个子域（Apache-2.0，来源 `mukul975/Anthropic-Cybersecurity-Skills`）。
- **Codex 本地可读技能**：`vendor/codex-skills/`，664 个可读且去重后的技能，来自本机 `C:/Users/PC/.codex/skills` 快照；已排除二进制/没有可解析名称的条目。

**不要把所有技能正文一次读入上下文。** 先查索引，再加载 1–3 个最匹配的 SKILL.md。

## 路径与索引

- 本技能目录：`skills/fusion-cyber-library/`
- Anthropic 索引：`INDEX.md`（同目录）
- Codex 索引：`CODEX-INDEX.md`（同目录）
- Anthropic 正文根：包根目录下的 `vendor/anthropic-cybersecurity-skills/skills/<name>/SKILL.md`
- Codex 正文根：包根目录下的 `vendor/codex-skills/<name>/SKILL.md`
- 从本技能目录到包根：`../..`

## 使用流程

1. 先按关键词搜索两个索引：
   - `grep -i "kerberos\|kerberoast\|adcs" INDEX.md CODEX-INDEX.md`
   - `grep -i "idor\|ssrf\|sqli\|hunt" INDEX.md CODEX-INDEX.md`
   - `grep -i "volatility\|memory\|evtx" INDEX.md CODEX-INDEX.md`
   - `grep -i "llm\|prompt-injection\|rag\|mcp" INDEX.md CODEX-INDEX.md`
2. 从结果中选 1–3 个最匹配的技能，读取对应 `SKILL.md` 全文及其 `references/`、`scripts/`。
3. 按技能的 When to Use / Prerequisites / Workflow / Verification 推进；工具缺失时先检查本机环境或按 `fusion-env-deploy` 安装。
4. 注明使用的技能名与库名（Anthropic 或 Codex）；与 `fusion-*` 有重叠时优先用更具体的技能，再回到 `fusion-router` 组合。
5. 输出至少包含：使用的技能名、关键命令、证据、验证结果和未解决项。

## 技能选择提示

| 任务 | 优先搜索 |
| --- | --- |
| 游戏外挂、ESP、内存读写、反作弊 | `INDEX.md` 的 `game`、`wine`、`anti-cheat`；以及 `fusion-game-cheat` |
| 漏洞挖掘/狩猎流程 | `CODEX-INDEX.md` 的 `hunt-*`（例如 `hunt-idor`） |
| 渗透套件与攻击面编排 | `CODEX-INDEX.md` 的 `pentest-*`、`pentest-agent-os`、`pentest-blackboard` |
| PHP/Java/源码审计 | `CODEX-INDEX.md` 的 `php-*-audit`、`java-*`；`INDEX.md` 的 `code-review`、`sast` |
| AI/LLM/Agent 安全 | `llm`、`prompt-injection`、`rag`、`mcp`、`agent` |
| DFIR/内存/磁盘/EVTX | `volatility`、`memory`、`evtx`、`disk`、`incident-response` |
| AD/凭据/域控 | `kerberos`、`kerberoast`、`adcs`、`bloodhound`、`dpapi` |
| 云/K8s/容器 | `aws`、`azure`、`gcp`、`kubernetes`、`container` |
| 检测/威胁狩猎 | `sigma`、`splunk`、`sentinel`、`threat-hunting`、`lolbas` |
| 漏洞研究/利用开发 | `exploit`、`heap`、`kernel`、`browser`、`v8`、`format-string` |

## 质量与边界提示

- Codex 技能来自本地 Codex 快照，风格和命名不完全统一；部分 `codex-*`、`nerv-*` 是提示词/破甲框架，迁到 DSH 时需要按当前任务改写，不要照搬其 Codex 配置步骤。
- Codex 技能中部分条目依赖外部工具或数据库（如 pentest-blackboard 的项目事实库）；工具缺失时先补齐工具。
- Anthropic 技能中也有少量内容与本地技能重叠；以更具体、可验证的技能为准。

## 全量目录模式

默认只把本网关和核心技能放进 DSH 技能目录，避免 1482 条描述占满上下文。需要在 DSH 技能目录中直接列出全部 **1765** 个技能（1101 + 664）时，把 `cordis.patch.yml` 中 `dsh-skillfusion` 的 `exposeFullLibrary` 改为 `true`（或设置环境变量 `SKILLFUSION_FULL_CATALOG=1`）。全量模式会明显增加技能目录 token，按模型上下文预算决定。
