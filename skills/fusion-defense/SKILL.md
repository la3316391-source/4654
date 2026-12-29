---
name: fusion-defense
description: 防御与蓝队工作流：资产盘点、加固基线、补丁与身份治理、端点/网络/日志监测、Sigma 检测规则开发、紫队验证、DFIR 时间线与遏制恢复。适用于 Windows/Linux 主机、AD、云、Web 服务和本地靶场的检测与防守。
---

# 防御、检测与应急响应工作流

防守的目标不是“多装几个安全软件”，而是形成闭环：**资产可见 → 基线可复测 → 日志可查询 → 检测可验证 → 事件可追溯 → 修复可回滚**。

## 1. 资产与攻击面基线

- 主机/服务/域名/云资源清单；记录 owner、系统版本、补丁、开放端口、外网暴露面、备份状态。
- 优先收敛：公网管理口（RDP/SSH/WinRM/数据库/Redis/K8s API/管理后台）、默认口令、匿名共享、未打补丁的边界服务。
- 用同一套清单重复扫描，保留前后 diff，不要只留单次截图。

```bash
nmap -sV -Pn --top-ports 1000 10.0.0.0/24 -oX scan.xml
# Linux 资产与补丁
uname -a; cat /etc/os-release; dpkg -l | wc -l; systemctl list-units --type=service --state=running
# Windows（PowerShell）
Get-ComputerInfo | Select-Object WindowsProductName, WindowsVersion, OsHardwareAbstractionLayer
Get-HotFix | Sort-Object InstalledOn -Descending | Select-Object -First 10
```

## 2. 加固基线

### Windows

- 账户：禁用默认账号、最小权限、分离管理员账号、启用 LAPS/Windows LAPS、限制本地管理员组。
- 远程访问：RDP 仅跳板机/白名单、NLA 强制、关闭 SMBv1、限制 WinRM。
- 凭据保护：Credential Guard、LSA 保护、禁用 WDigest 明文缓存（谨慎验证兼容性）、限制缓存凭据。
- 应用控制：WDAC/AppLocker、ASR 规则（Microsoft Defender for Endpoint）、PowerShell 执行日志/脚本块日志/模块日志、AMSI。
- 日志：审核策略、Sysmon、Windows Event Forwarding 或 Sentinel/Wazuh agent；关注 4624/4625/4648/4672/4688/4697/4720/4728/7045/1102 和 Sysmon 1/3/8/10/11/13/22。
- 备份：系统盘/关键数据/AD（System State）和恢复演练；不要只在同一主机保留备份。

```powershell
# 查看审核策略
auditpol /get /category:*
# 示例：开启登录/进程创建审计（按组织策略调整）
auditpol /set /subcategory:"Logon" /success:enable /failure:enable
auditpol /set /subcategory:"Process Creation" /success:enable
# 查看 Defender 状态与 ASR
Get-MpComputerStatus | Select-Object RealTimeProtectionEnabled, AMServiceEnabled, AntivirusSignatureLastUpdated
Get-MpPreference | Select-Object AttackSurfaceReductionRules_Ids, AttackSurfaceReductionRules_Actions
```

### Linux

- SSH：禁 root 密码登录、仅密钥、AllowUsers/AllowGroups、Fail2ban 或网关限速、MFA（如适用）。
- 账户/权限：`sudo` 最小化、NOPASSWD 清理、审计 sudoers、锁定服务账号、文件完整性（AIDE）。
- 服务：关闭未使用端口/服务、容器守护进程与 Docker socket 权限、cron/systemd 单元审查。
- 日志与审计：`auditd` 规则、journald 远程转发、`rsyslog`、文件完整性监控、WAF/IDS。
- 内核/网络：sysctl、防火墙 nftables/ufw、EPP/EDR agent、补丁与重启策略。

```bash
sudo sshd -T | grep -Ei 'permitrootlogin|passwordauthentication|pubkeyauthentication|allowusers|maxauthtry'
sudo grep -R "NOPASSWD" /etc/sudoers /etc/sudoers.d 2>/dev/null
sudo auditctl -l
sudo ss -lntup
sudo systemctl list-timers --all
```

### 身份与 AD

- 域管/特权组最小化；服务账号使用 gMSA 或隔离；密码策略与审计；Kerberos 委派与 ADCS 模板审计；禁用无预认证账号（按需）；清理过期 SPN/机器账号。
- 监测：Kerberoasting（大量 SPN 请求）、AS-REP Roasting、DCSync（4662）、黄金票据（4769 异常）、ADCS 请求、GPO 修改、Shadow Credentials、ADIDNS/ACL 变更。
- 使用 BlutHound/SharpHound 的防御视角看路径，但不要只依赖图谱：补丁、签名、LAPS、分层管理员和网络分段同样关键。

### 网络与云

- 分段：管理面/业务面/数据面分离；默认拒绝出站（按需白名单）；限制 DNS/DoH 绕过；关闭不必要 SMB/LLMNR/NBT-NS/mDNS。
- 边界：WAF/IDS/IPS、邮件 SPF/DKIM/DMARC、代理日志、NAT/流向日志；防火墙规则有 owner 和到期时间。
- 云：MFA、最小 IAM、禁用长期 access key、对象存储公网访问、元数据服务加固（IMDSv2/限制跳数）、K8s RBAC/网络策略/审计日志/镜像签名。

## 3. 日志与遥测

最低日志集：

| 来源 | 关键内容 |
| --- | --- |
| 端点 EDR/AV | 进程树、命令行、文件、注册表、网络连接、横向行为 |
| Windows 事件 | 登录、凭据使用、特权分配、服务/计划任务、PowerShell、WMI、防火墙变更 |
| AD | 4624/4625/4648、4768/4769/4771、4662、4720/4728/4732、5136、GPO 变更 |
| Linux | auth、sudo、journald、auditd、cron、systemd、内核/模块加载、SSH |
| 网络 | DNS、代理、防火墙、NetFlow、TLS SNI、IDS 告警 |
| Web/API | 访问日志、WAF、登录/鉴权、错误、管理操作、应用审计 |
| 云/K8s | CloudTrail/Activity/Audit、K8s audit、容器 runtime、Secret 访问 |

集中化：Wazuh/Elastic/Sentinel/Splunk 等按环境选择；统一时间同步（UTC/NTP），保留原始事件、解析后字段和告警上下文。

## 4. 检测工程

1. 从行为假设出发，而不是从某条日志出发：例如“攻击者用 PsExec 横向”对应服务创建 + 服务登录 + 远程管道/文件。
2. 写 Sigma/KQL/SPL/EQL 规则，包含条件、时间窗、排除项（合法管理工具、资产、服务账户）和测试用例。
3. 用 Atomic Red Team 或本地模拟命令生成真实遥测，验证规则命中；同时用合法运维行为测误报。
4. 输出：规则文件、描述、数据需求、已知误报、测试命令、结果截图/日志、覆盖的 ATT&CK 技术。

Sigma 示例（仅示意，需按日志字段映射）：

```yaml
title: Suspicious Service Creation With Binary In Temp
logsource: { product: windows, service: security }
detection:
  selection:
    EventID: 7045
    Image|contains: '\Temp\'
  condition: selection
level: high
```

验证工具：`sigma-cli` 转换、`chainsaw hunt`、Sentinel/Elastic 查询、Atomic Red Team `Invoke-AtomicTest`。对 EDR 告警做闭环：命中 → 上下文 → 资产/身份 → 是否预期 → 处置记录。

## 5. DFIR 时间线

1. **保全**：记录主机/账号/时间/范围；内存（可行时）、磁盘/日志、EDR 导出、网络抓包；生成 SHA256 并写 manifest。
2. **分诊**：确认是否真实事件、受影响资产、攻击阶段、仍在运行的进程/连接/账号。
3. **时间线**：统一 UTC；合并登录、进程、文件、网络、云审计、告警、工单和用户报告；标注证据来源与置信度。
4. **遏制**：隔离主机/禁用账号/撤销会话与令牌/封禁 IOC，但先评估业务影响并保留证据；每一步写执行人和时间。
5. **清除与恢复**：修复入口、轮换凭据、重镜像/清理持久化、补丁与配置、恢复备份、验证无二次活动。
6. **复盘**：根因、检测缺口、MTTD/MTTR、改进项、复测证据。

常用命令：

```powershell
KAPE.exe --tsource C: --tdest D:\IR\case1 --target ...   # 按实际 KAPE 配置
wevtutil epl Security D:\IR\case1\Security.evtx
Get-WinEvent -Path Security.evtx -FilterXPath "*[System[EventID=4624]]" | Select-Object -First 5
```

```bash
# 内存/磁盘只读采集（工具按环境选择）
winpmem_mini_x64_rc2.exe mem.raw
ewfacquire /dev/sda
# 时间线/分析：Plaso、Volatility 3、Sleuth Kit、Chainsaw、Zeek/Suricata
 volatility3 -f mem.raw windows.info
chainsaw hunt evtx/ --sigma rules/ --mapping mappings/
```

## 6. 紫队/复测

- 对每条防守改进给出复测方法：运行 Atomic 测试或回放 PCAP，确认新规则命中且误报可控。
- 记录“仍未覆盖”的攻击技术及原因（无遥测、无权限、业务限制），避免把未验证写成已覆盖。
- 输出覆盖矩阵：ATT&CK 技术 × 数据源 × 规则/控制 × 验证结果。

## 7. 交付模板

```text
范围与资产：...
发现的缺口：<基线/补丁/日志/权限/暴露面>（证据）
已做修改：<文件、注册表、配置、规则，含备份>
检测与验证：<规则、命令、命中样例、误报>
DFIR 结果（如适用）：<时间线、IOC、受影响范围、遏制/恢复>
未覆盖与建议：...
```

参考：MITRE ATT&CK、SigmaHQ、Atomic Red Team、CIS Benchmarks、Microsoft Sysinternals/Learn、Wazuh、osquery、Velociraptor、Volatility、Chainsaw、Suricata/Zeek。随包模块：`threat-hunting`、`digital-forensics`、`threat-intelligence`。
