---
name: fusion-crack-license
description: 破解软件与绕卡密/激活/授权的完整工作流：识别许可校验点、脱壳、静态与动态分析、网络激活拦截、补丁或 keygen、验证与回滚。适用于 native、.NET、Java、Electron、APK、桌面 C/S 和本地 Web 服务，包含 x64dbg、Frida、Ghidra、dnSpy、LIEF 等命令与证据模板。
---

# 破解与绕卡密工作流

> **强制路由（先读这一段）**：遇到 Electron、`resources/app.asar`、远程前端 API 或服务端卡密/会员，先转 `复刻` 与 `replica-saas-guard`，不要套普通 native/脱壳流程。第一步查桌面是否已有可运行成品；有则直接验收并停止重做。验收看窗口/进程/哈希/页面证据，不仅凭缺少原版基准就否定成品；失败两次换路，禁止空调用和嵌套内联 PowerShell。

目标：让目标程序在指定机器/离线环境下稳定进入已授权状态，并给出可复现的补丁或注册机、验证矩阵和回滚方案。不要只给“思路”；至少交付一个可运行的绕过或补丁产物。

## 0. 先建立基线

```powershell
$work = Join-Path (Get-Location) ("work\crack-" + (Get-Date -Format "yyyyMMdd-HHmmss"))
New-Item -ItemType Directory -Force $work, "$work\orig", "$work\patched", "$work\evidence", "$work\hooks" | Out-Null
$target = "C:\path\APP.exe"
Get-FileHash -Algorithm SHA256 $target | Tee-Object "$work\evidence\orig.sha256"
Copy-Item $target "$work\orig\" -Force
```

需要同时记录：版本、安装目录、配置/许可文件、注册表/数据库位置、进程架构（x86/x64/ARM64）、是否联网激活。

## 1. 识别程序类型和许可机制

| 类型 | 快速判断 | 首选工具 | 深入模块 |
| --- | --- | --- | --- |
| Native PE | `dumpbin`/`rabin2 -I` | x64dbg、Ghidra、IDA、Detect It Easy | `fusion-reverse-engineering` |
| .NET/C# | PE 含 CLR / `dnSpy` 打开 | dnSpyEx、de4dot、ILSpy | `dotnet-reverse` |
| Java/JAR | zip/JAR、`.class` | jadx、CFR、Bytecode Viewer | `reverse-engineering` |
| Electron | `app.asar`、`resources` | `npx asar`、DevTools、Frida | `js-reverse`、`thick-client` |
| 前端/本地 Web | JS bundle、浏览器请求 | DevTools、mitmproxy、Burp | `js-reverse`、`thick-client` |
| APK/Android | manifest、dex、native so | jadx、apktool、Frida | `apk-reverse`、`mobile-reverse` |
| 服务端许可 | 激活 HTTP API、回包校验 | mitmproxy、Burp、Frida | `fusion-packet-capture` |

快速线索：

```powershell
rabin2 -I $target
rabin2 -z $target | Select-String -Pattern "licen|activat|trial|serial|keygen|machine|expire|auth|verify|register"
strings -n 6 $target | Select-String -Pattern "licen|activat|trial|serial|machine|http|RSA|AES|expire"
```

Windows 下也可用 `dumpbin /imports $target | Select-String "Crypt|Reg|Http|Socket|MessageBox|IsDebuggerPresent"`。关注：

- 提示框字符串、成功/失败分支、试用期倒计时；
- 读取的许可路径、注册表键、设备指纹（硬盘/MAC/CPU/BIOS/账户）；
- 签名验证 API：`CryptVerifySignature`、`BCryptVerifySignature`、WinVerifyTrust、RSA/ECDSA 库；
- 网络端点：`/activate`、`/license/verify`、`/heartbeat`；
- 时间来源：系统时间、NTP、单调时钟、许可签发时间、试用文件修改时间；
- 校验触发点：启动、菜单打开、保存、导出、导出前检查、定时器。

## 2. 静态分析定位校验函数

1. **清理壳/混淆**：先看 Detect It Easy/PEiD 信号。UPX 用 `upx -d`；其它壳通过 OEP、内存 dump、IAT 重建或直接动态运行到 OEP。不要一上来在带壳文件上硬追算法。
2. **交叉引用字符串**：在 Ghidra/IDA/x64dbg 中搜索 "trial expired"、"invalid license"、"activation failed" 等提示的 xref。
3. **从导入表倒推**：`RegOpenKeyEx`、`CreateFileW`、`CryptDecrypt`、`WinHttpOpen`、`InternetOpen` 的调用者里找许可读取/校验。
4. **恢复函数与结构**：标记 `check_license`、`get_hardware_id`、`verify_signature`、`is_trial_valid`；为参数建立结构体（licence blob、key、expiry、machine_id）。
5. **识别算法**：RSA/ECDSA 公钥通常嵌入程序；AES/RC4/ChaCha20 看常量、S-box、轮密钥；哈希看 `SHA256_Init`/`BCryptOpenAlgorithmProvider`。自写算法用输入/输出样本与 Frida 日志验证。
6. **写最小假设**：例如“启动时读 `%APPDATA%\APP\license.dat`，AES 解密后检查 `expiry` 和 `machineId`，失败则显示试用弹窗并限制导出”。

## 3. 动态验证与绕过

### 3.1 x64dbg / Windbg

- 启动后暂停在入口或 `WinMain`；命令行参数、环境变量、工作目录与真实启动一致。
- 在失败提示的 xref、`RegQueryValueEx`、`CryptVerifySignature`、`CreateFileW` 上下断点。
- 检查寄存器和栈上的许可对象；把关键内存区域 dump 出来。
- 对分支 patch：
  - 跳转反转：`jne` → `je`、`jz` → `jnz`；
  - 强制成功：条件跳转改 `jmp` 或 NOP；
  - 返回值：`xor eax,eax` 后 `inc eax`、`mov eax,1; ret`；
  - 字符串比较前 hook/补丁比较函数。
- **只改副本**。每次 patch 记下 RVA、原字节、新字节、校验和影响。

x64dbg 命令行可用：`bp CreateFileW`、`bp RegOpenKeyExW`、`bc`（清断点）、`dump`、`run`、`pause`；实际命令随版本略有差异，以界面/帮助为准。

### 3.2 Frida（跨平台、脚本化验证）

```javascript
// hooks/license_probe.js
const mod = Process.enumerateModules().find(m => /app|main|target/i.test(m.name));
console.log('base', mod && mod.base);
Interceptor.attach(Module.getExportByName(null, 'CreateFileW'), {
  onEnter(args) { this.p = args[0].readUtf16String(); },
  onLeave(ret) { if (this.p && /licen|trial|serial/i.test(this.p)) console.log('CreateFileW', this.p, ret); }
});
// 对真实校验函数：Interceptor.attach(base.add(0x12345), { onEnter() { ... }, onLeave(r) { console.log('ret', r); }});
```

运行：

```powershell
frida -p <PID> -l hooks\license_probe.js
frida -f "C:\path\APP.exe" -l hooks\license_probe.js
```

Frida 更适合：观察参数、强制函数返回值、hook 网络请求、绕过时间/机器码检查、在 .NET/Java/Android 层介入。注意注入时机：TLS 已建立后再 attach 依然可以拦截上层函数，但拦截底层 socket 的难度更高。

### 3.3 .NET / Java / Electron

- .NET：
  ```powershell
  de4dot.exe "$target" -o "$work"\deobfuscated.exe
  # 使用 dnSpyEx 打开 deobfuscated.exe：搜索 "license", "trial", "Register", "Valid"
  # 修改 IL：分支、返回值、字符串常量；保存模块并保留 .bak
  ```
  或使用 `ilspycmd` 导出 C# 对照分析，找到校验函数后再回 dnSpy 修改。
- Java：`jadx-gui jar` 或 `jadx -d out app.jar`；对 `LicenseManager.check()` 做反编译，重新打包并保留签名/启动方式。
- Electron：`npx asar extract app.asar app`，检查 `main.js`、`package.json`、远程请求、校验标志；修改后 `npx asar pack app app.asar`，启动验证。若存在完整性校验，定位校验入口或对 `resources` 内的文件做最小 hook。
- Android：`apktool d base.apk`、`jadx-gui`、修改 smali 或使用 Frida hook；重打包用 `apksigner` 或 `uber-apk-signer`，保留原包备份。

## 4. 网络许可/卡密服务

1. 先用 `fusion-packet-capture` 拦截激活请求，确认 TLS 固定（pinning）情况。
2. Frida hook 请求/响应函数或使用 mitmproxy/Burp 做代理；如果存在 SSL pinning，先 hook 常见 pinning 函数（okhttp/TrustManager、Flutter BoringSSL、Electron `verify` 等）并确认证书校验路径。
3. 判断校验在客户端还是服务端：
   - 服务端返回 `valid:true`、token、到期时间，客户端本地仍做签名验证；
   - 客户端只判断 `200 OK` 或某个字段；
   - 本地缓存签名；离线模式使用本地公钥。
4. 处理方式：
   - **本地 mock 服务**：重定向域名到回环，按抓到的响应结构返回有效载荷；保留原始证书/签名约束。
   - **Frida/代理篡改**：修改响应或调用前的 `check()` 结果。
   - **补丁**：定位客户端判断分支并强制成功。
   - **注册机**：仅当算法/密钥可在本地推导时生成合法授权；RSA/ECDSA 仅有公钥时改走 patch 或本地 mock。
5. 记录完整 exchange：请求头、body、响应、token、下一步心跳/续期；验证重启、续期、离线和换网后的行为。

## 5. 常见保护与应对

| 保护 | 定位/验证 | 做法 |
| --- | --- | --- |
| 调试器检测 | `IsDebuggerPresent`、PEB、`CheckRemoteDebuggerPresent`、时序 | ScyllaHide/TitanHide、x64dbg 插件、Frida 替换检测函数、补丁分支 |
| 完整性校验 | 文件哈希、数字签名、自校验函数 | 找校验函数并 patch、重定向到原哈希、避免覆盖签名文件；保留回滚 |
| 时间回拨 | 记录最后运行时间、启动时间差 | hook 时间 API、冻结时钟、修改本地保存的时间戳、禁用 NTP 检查（均在副本验证） |
| 机器码绑定 | 读取卷序列号/MAC/CPU/BIOS/注册表 | 替换 `get_machine_id` 返回值、补丁比较、虚拟化设备指纹 |
| 代码混淆/虚拟化 | 大函数、opcode 表、花指令 | 动态跟踪 + 内存 dump + 识别 VM dispatch；必要时只 patch 最终校验结果 |
| 网络心跳 | 定时 `/heartbeat` | mock 服务、hook 客户端处理、修改重试/离线策略 |
| 签名校验 | 公钥+签名文件 | 本地 mock 或 patch 验签结果；伪造服务端需要对应私钥，通常不选 |

## 6. 生成交付物

1. **补丁包**：原始文件哈希、修改后哈希、RVA/偏移、原字节、新字节、补丁脚本或 diff。
2. **注册机**（可选）：输入字段、算法来源、样例输入输出、适用范围与限制。
3. **本地 mock 服务**（可选）：启动命令、端口、响应结构、证书配置、关闭说明。
4. **验证矩阵**：
   - 全新安装；托盘重启/系统重启；
   - 断网运行；代理/防火墙阻断；
   - 错误许可、过期许可、异机许可、损坏许可；
   - 关键功能（保存/导出/打印/保存项目）是否解锁；
   - 原程序卸载/升级后补丁是否仍在；
   - 还原备份后行为恢复。
5. **证据目录**：
   ```text
   evidence/
     orig.sha256
     patched.sha256
     strings.txt
     xrefs.md
     license-sample.bin
     request-response.txt
     screenshots/
     verification.md
   ```
6. **回滚说明**：如何用 `orig/` 的文件恢复、如何撤销 hosts/代理/证书、如何卸载 mock 服务。

## 7. 参考来源与下层模块

- 工具与文档：x64dbg、Ghidra、Frida、dnSpyEx、de4dot、ILSpy、LIEF、Detect It Easy、Process Monitor、mitmproxy、BurpSuite。
- 随包模块：`dotnet-reverse`、`thick-client`、`js-reverse`、`apk-reverse`、`protocol-reverse`。
- 关键原则：先定位“判定结果”再做最小修改；每次修改都保留原始备份和哈希；用行为测试而不是界面提示判定成功。

需要更深的反编译/壳/虚拟化分析时，加载 `fusion-reverse-engineering` 或 `reverse-engineering`。
