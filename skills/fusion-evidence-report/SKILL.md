---
name: fusion-evidence-report
description: 安全任务证据链与报告交付：证据目录规范、SHA256 哈希与 manifest、命令/输出/时间戳记录、Evidence→Finding→Path 追溯、复现命令、渗透/逆向/破解/抓包/防御/部署报告模板、脱敏与清理。
---

# 证据链与报告交付

## 1. 证据目录

每个案例使用独立目录，原始证据只追加不覆盖：

```text
work/<case>/
  scope.md                 # 目标、范围、时间、环境、约束
  orig/                    # 原始样本/配置只读副本
  evidence/
    E-001-<topic>/
      command.txt          # 实际命令、cwd、用户、时间(UTC)、退出码
      stdout.txt
      stderr.txt
      files/               # 抓包、截图、日志、导出文件
      sha256.txt
    E-002-.../
  artifacts/               # 补丁、PoC、脚本、复刻工程、部署包
  timeline.md              # 统一 UTC 的事件/操作时间线
  findings.md             # 每个结论的要求/证据/状态/影响
  report.md
  cleanup.md               # 清理与回滚记录
  manifest.json            # 文件清单+哈希+大小
```

## 2. 哈希与 manifest

```powershell
# 对案例目录生成哈希清单
$root = (Resolve-Path "work\case").Path
Get-ChildItem $root -Recurse -File | ForEach-Object {
  $h = Get-FileHash -Algorithm SHA256 $_.FullName
  [pscustomobject]@{ path = $_.FullName.Substring($root.Length + 1); sha256 = $h.Hash; bytes = $_.Length }
} | ConvertTo-Json -Depth 4 | Set-Content "$root\manifest.json" -Encoding utf8
```

Linux：

```bash
cd work/case && find . -type f -print0 | sort -z | xargs -0 sha256sum > manifest.sha256
```

- 原始样本、抓包、补丁前文件、生成的 PoC、部署脚本都要哈希；
- 证据引用使用 `E-001` 编号；报告中的每条事实至少链接一个证据；
- 截图保留原始分辨率；如果需要裁剪，保留原图并在报告中说明。

## 3. 记录命令

每条执行命令写入 `command.txt`：

```text
UTC: 2026-12-15T12:00:00Z
CWD: C:\work\case
USER: PC\user
COMMAND: x64dbg.exe orig/app.exe
EXIT: 0
NOTE: 目标在 0x140012345 处停住...
```

- 渗透/进攻：记录请求的完整 URL、方法、头、正文、响应状态/长度/关键字段；盲打记录 OAST 回连、延时或 DNS 日志；
- 逆向/破解：记录断点、地址、原字节、新字节、Frida 脚本版本、寄存器/内存片段；
- 抓包：记录接口、过滤器、时间范围、keylog 文件哈希、提取脚本；
- 防御：记录基线检查、规则文件、命中查询、前后 diff、复测结果；
- 部署：记录系统版本、命令、安装源/哈希、端口/服务验证、卸载恢复。

## 4. 结论与追溯

每条 finding 采用固定结构：

```text
F-001 <标题>
状态：confirmed / candidate / false-positive / not-tested
严重度：critical/high/medium/low/info（说明评分依据）
证据：E-001, E-003
位置：URL / 函数地址 / 文件路径 / 主机/用户
前置条件：账号、网络、版本、配置
复现步骤：1... 2... 3...
观察结果：实际状态码/回显/文件字节/日志
影响：能读取/修改/执行/绕过什么，边界在哪里
修复/下一步：最小修复与验证方法
```

Evidence → Finding → Path：`E-编号`（可复现命令/文件）→ `F-编号`（结论）→ `Path`（行为链/攻击路径/复现步骤）。没有证据的推测只能写“候选”，不能写成 confirmed。

## 5. 报告模板

### 5.1 综合技术报告

```markdown
# <任务名称> 报告
- 日期/时间(UTC)
- 执行者/环境
- 目标/版本/哈希
- 范围与约束
## 摘要
## 关键发现
## 证据与方法
## 复现步骤
## 产物
## 未解决项
## 清理与回滚
```

### 5.2 渗透/进攻

包含范围、攻击面、入口点、验证请求/响应、权限提升链、可达资产、影响、修复建议、清理记录。

### 5.3 逆向/破解

包含样本信息、保护/壳、函数地址、伪代码片段、补丁 diff、验证矩阵、注册机算法与限制、回滚说明。

### 5.4 抓包/协议

包含拓扑、capture point、过滤器、解密方式、协议字段表、请求/响应、重放命令、未解密部分。

### 5.5 防御/DFIR

包含资产/基线、日志源、检测规则、命中/误报、时间线、范围、遏制/恢复、未覆盖技术。

### 5.6 部署

包含环境清单、脚本入口、版本/哈希、验证输出、服务/端口、卸载恢复、离线依赖说明。

## 6. 脱敏与保密

- 报告中的 token、Cookie、密码、私钥、session id、内网真实凭据用 `REDACTED` 或哈希替代；
- IP/用户名如无必要可只保留网段/角色；截图遮挡敏感信息；
- PCAP/TLS keylog、内存 dump、原始样本单独存放，不随普通报告外发；
- manifest 记录原始文件哈希，报告引用哈希而不是泄露内容。

## 7. 自检清单

- [ ] 所有关键结论都有 E/F 编号和可复现命令
- [ ] 原文件未被覆盖；补丁/修改可回滚
- [ ] 有成功、失败、边界三类测试
- [ ] 已删除临时账号、上传文件、隧道、C2、代理和 hosts 修改
- [ ] 报告写明未知/未测项，没有把推测写成事实
- [ ] manifest 的哈希与文件当前内容一致
- [ ] 部署/代码交付可以从干净目录按 README 复跑

需要更细的模板时加载随包 `docs-generator`、`case-review` 或 `ops/evidence-finding-path.md`。
