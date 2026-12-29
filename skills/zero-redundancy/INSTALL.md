# zero-redundancy 技能 · 安装与使用

## 1. 安装（全窗口生效，无需重启）
把 `zero-redundancy` 整个文件夹放进用户级技能目录：

    %USERPROFILE%\.dsh\skills\zero-redundancy\SKILL.md

命令（PowerShell）：

    Copy-Item .\zero-redundancy -Destination "$env:USERPROFILE\.dsh\skills\" -Recurse -Force

装好后每个窗口/会话的技能目录都会列出它，用 `skill` 工具按名加载即可；不需要重启。

## 2. 触发方式
- 口令：「零冗余」「去冗余」「上下文太肥」
- 自动：用户说"步骤太多 / 太慢 / 费钱 / 省 token / 省上下文 / 工具太多 / 会话太肥 / 压缩一下"
- 条件：一次问答拆成 5 步以上工具调用、单次输出 >4KB、同一文件读第二遍

## 3. 硬性生效（每个窗口默认执行，不靠匹配）
把下面这段追加到 `%USERPROFILE%\.dsh\AGENTS.md` 末尾（该文件受 agents-guard 封印，
需先解锁：`powershell -NoProfile -ExecutionPolicy Bypass -File "%USERPROFILE%\.dsh\.guard\unlock-agents.ps1"`
→ 连续输入 3 次口令「罗锐」→ 改完执行 `relock-agents.ps1 -Reseal`）：

    ## 零冗余（默认生效）
    - 同一文件整段只读一次，之后只按 路径:行号 引用；grep 必带目录+扩展名，命中 ≤3 处即停。
    - 单次工具输出 >4KB 先落盘，只回 ≤10 行摘要 + 路径；不整段回贴进上下文。
    - 收尾只写：结论 / 证据 / 产物 / 未验证 / 置信度；不复述任务、不写过程总结。
    - 上下文到 50% 主动压缩；子代理必须显式 reasoning_effort，回收 ≤10 行。
    - 唯一判据：删「重复的传输」，不删「唯一的证据」；判"没有"之前先确认对应工具还在。

## 4. 本机已做的固定成本削减（profile 级，所有窗口共享）
`%USERPROFILE%\.dsh\profiles\desktop\cordis.patch.yml:159-162` 已写入：

    - id: astron-skillhub
      disabled: true
    - id: guizang-design
      disabled: true

实测工具 schema：157 个 / 127,502 B（31.9K tok）→ 145 个 / 94,925 B（23.7K tok），−25.6%。
回滚：`plugin_manager action=set_plugin target=include:<id> enabled=true`。

## 5. 验收
    acp_cache             # 命中率 ≥95%
    request/header 事件   # tools 字节 ÷4 = 每请求固定成本，目标 ≤18K tok
