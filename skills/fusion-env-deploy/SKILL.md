---
name: fusion-env-deploy
description: 安全与开发环境一键部署工作流：Windows 工具链（winget/Scoop/Chocolatey）、Kali/WSL2、USB Wi-Fi 直通、Docker/Compose、Python/Node/Java 运行环境、逆向/抓包/攻防/防御工具安装、离线包、PATH/代理/证书配置、快照回滚与验收脚本。
---

# 环境部署与工具箱工作流

交付目标：从一个干净环境开始，用可复跑脚本得到可用工具链；脚本写明安装目录、版本、PATH、依赖、服务启动方式、卸载/回滚步骤。

## 1. 先确定场景

| 场景 | 推荐方案 | 验收 |
| --- | --- | --- |
| Windows 桌面逆向/破解 | 原生 Windows + x64dbg/IDA/Ghidra/Frida/Python/Node | 样本可打开、脚本可执行 |
| Web/内网/无线渗透 | Kali Linux（物理机/虚拟机/WSL2+USB直通） | 网卡监听/注入、代理、工具版本正常 |
| 协议/抓包 | Wireshark + Npcap + mitmproxy/Burp | 能抓回环/物理网卡，TLS keylog 解密 |
| 容器化工具链 | Docker Desktop 或 Linux Docker Engine | `docker run --rm hello-world`、挂载目录可读写 |
| 跨平台开发 | Git + Node LTS + Python + Go/Rust + 编辑器 | 版本号、构建、测试通过 |
| 离线环境 | 预下载的安装包/镜像/wheel/npm 缓存 | 断网复跑安装成功 |

先检查系统：Windows 版本、WSL 状态、虚拟化、磁盘、内存、已有工具、代理。不要覆盖已有环境变量/配置；修改前备份。

## 2. Windows 基础环境

PowerShell 7 与包管理器：

```powershell
winget --version
winget install --id Microsoft.PowerShell --source winget
winget install --id Git.Git --source winget
winget install --id OpenJS.NodeJS.LTS --source winget
winget install --id Python.Python.3.12 --source winget
# 可选：Scoop 或 Chocolatey
Set-ExecutionPolicy -Scope Process Bypass -Force
irm get.scoop.sh | iex
scoop install git python nodejs-lts 7zip curl jq
```

验证：

```powershell
$PSVersionTable.PSVersion
git --version; node -v; npm -v; python --version; py --version
[Environment]::GetEnvironmentVariable('Path','Machine')
[Environment]::GetEnvironmentVariable('Path','User')
```

安装后只更新当前会话或用户 PATH，避免覆盖系统 PATH；脚本结束时验证命令可见。Python 有多个版本时用 `py -3.12`/虚拟环境固定版本，不要全局 pip 乱装。

## 3. Kali Linux 与 WSL2

### WSL2 安装（Windows 11 管理员 PowerShell）

```powershell
wsl --install
wsl --list --verbose
wsl --set-default-version 2
# Kali 官方发行版（若 Microsoft Store 版本不可用，使用官方 tar/镜像）
wsl --install -d Kali-linux
```

如果只安装 Kali：

```powershell
wsl --install -d Kali-linux
wsl --set-default Kali-linux
wsl --update
```

USB Wi-Fi 网卡直通（Kali WSL）：

```powershell
winget install usbipd
usbipd list
usbipd bind --busid <BUSID>
usbipd attach --wsl --busid <BUSID>
```

进入 Kali 验证：

```bash
lsusb
iw dev
sudo airmon-ng start wlan0
```

虚拟化平台需开启 VT-x/AMD-V、USB 控制器与 USB 直通；VMware/VirtualBox 中把整块 USB Wi-Fi 网卡直通给 Kali，避免只挂载虚拟网卡。

### Kali 软件与工具链

```bash
sudo apt update && sudo apt full-upgrade -y
sudo apt install -y kali-linux-headless kali-tools-top10
# 或按需安装分类
sudo apt install -y kali-tools-information-gathering kali-tools-web kali-tools-exploitation \
  kali-tools-passwords kali-tools-wireless kali-tools-forensics kali-tools-reverse-engineering \
  kali-tools-reporting
```

常用工具集合（按实际安装验证）：

```bash
sudo apt install -y nmap masscan ffuf feroxbuster gobuster sqlmap nuclei whatweb sqlmap \
  tcpdump wireshark tshark mitmproxy git curl jq yq proxychains4 \
  aircrack-ng hcxtools hcxdumptool hashcat kismet reaver bully \
  ghidra radare2 rizin cutter gdb pwndbg \
  jadx apktool adb frida-tools frida object2burp \
  binwalk binutils elfutils strace ltrace
```

注意：

- Kali 的 `kali-tools-top10` 很大；网络慢时按类别安装。
- WSL 默认没有 systemd 的某些能力；Kali 新版本可在 `/etc/wsl.conf` 启用 systemd：
  ```ini
  [boot]
  systemd=true
  ```
  修改后 `wsl --shutdown` 再进入。需要图形界面时安装 Win-KeX 或 X11/WayV 方案，按 Kali 官方文档操作。
- `airmon-ng start wlan0` 会停掉 NetworkManager 对无线接口的管理；结束时 `airmon-ng stop wlan0mon` 并恢复 NetworkManager。

## 4. Docker 与隔离工具

Docker Engine（Linux）：

```bash
curl -fsSL https://get.docker.com -o get-docker.sh
# 先审阅脚本再执行（本地环境可用 sh get-docker.sh）
sudo usermod -aG docker "$USER"
newgrp docker
docker run --rm hello-world
```

Compose：

```yaml
services:
  kali:
    image: kalilinux/kali-rolling
    command: sleep infinity
    volumes:
      - ./work:/work
      - ./pcap:/pcap
    working_dir: /work
    network_mode: bridge
```

```bash
docker compose up -d
docker exec -it kali bash
```

常用环境：`kalilinux/kali-rolling`、`python:3.12-slim`、`node:22-bookworm`、`ghcr.io/...`。镜像不可信时不要挂载 host Docker socket；不要默认 `--privileged`。需要 k8s 实验时用 kind/minikube 的独立集群。

## 5. 逆向/破解工具链

Windows：

```powershell
winget install --id x64dbg.x64dbg --source winget
winget install --id NationalSecurityAgency.Ghidra --source winget
winget install --id Python.Python.3.12 --source winget
# Frida 与 Python 工具
py -3.12 -m pip install --upgrade pip frida frida-tools pyinstaller pefile
# Node/Electron 解包
npm install -g @electron/asar
```

Ghidra 需要 JDK（安装时确认版本要求，通常 JDK 17/21）；IDA 为商业/许可软件，按已有许可安装；x64dbg 插件（ScyllaHide、x64dbgpy、TitanHide）与 dnSpyEx 从官方仓库下载并校验哈希。

Linux 逆向：

```bash
sudo apt install -y ghidra radare2 rizin cutter gdb strace ltrace elfutils binutils
python3 -m pip install --user --break-system-packages frida frida-tools pwntools capstone unicorn keystone-engine
python3 -m pip install --user --break-system-packages angr  # 较大，可放虚拟环境
```

验证：

```bash
ghidraRun --version || true
r2 -v
gdb --version | head -1
python3 -c "import frida; print(frida.__version__)"
```

`pip install --break-system-packages` 仅用于容器/一次性环境；本地优先用 venv：

```bash
python3 -m venv ~/venvs/rev
source ~/venvs/rev/bin/activate
pip install frida frida-tools pwntools capstone unicorn
```

## 6. 抓包与代理环境

Windows：

```powershell
winget install --id WiresharkFoundation.Wireshark --source winget
winget install --id mitmproxy.mitmproxy --source winget
# Burp Suite Community/Professional 按官网安装；Chrome 安装证书后重启
```

Linux：

```bash
sudo apt install -y wireshark tshark tcpdump mitmproxy
sudo usermod -aG wireshark "$USER"
```

配置：

- Wireshark 安装时勾选 Npcap（Windows）；抓包权限按组配置。
- mitmproxy CA：启动 `mitmproxy` 后打开 `http://mitm.it`；浏览器/系统/设备按目标信任。
- Chrome SSLKEYLOGFILE：设置环境变量并用 `--ssl-key-log-file` 启动；Wireshark TLS 首选项配置 keylog 文件。
- 代理只监听回环或受信接口；配置好 `NO_PROXY` 以排除本地服务。

## 7. Java / APK / 移动环境

```bash
sudo apt install -y openjdk-17-jdk jadx apktool adb
# Android SDK 可按需通过 Android Studio 或 commandline-tools 安装 platform-tools/build-tools
adb devices
jadx --version
apktool --version
```

- Frida server 与设备架构/版本匹配：从官方 release 下载对应 ABI，推送到设备，`chmod 755` 后运行；不要在未知来源的脚本里直接信任二进制。
- iOS 侧需要 macOS + Xcode/越狱设备（或使用 Corellium/真机测试环境）；在 Windows 上部署只能做静态/模拟。
- Android SSL pinning/root 检测绕过脚本放在独立 hooks 目录并按 App 版本管理。

## 8. 攻防环境

- 红队：Docker/Kali 中的侦察、代理、C2、隧道、靶场；用独立虚拟网络/快照。
- 蓝队：Wazuh、Sigma、Sysmon、Suricata/Zeek、CIS-CAT/OpenSCAP；先小范围试运行，再批量部署。
- 靶场：VulnHub、HackTheBox、TryHackMe、本地 Docker 靶场（DVWA/Juice Shop/OWASP WebGoat）等；每次实验前创建快照，记录网络拓扑和重置方式。
- 日志容量与时间同步：NTP/UTC，预留磁盘；不要把生产凭据/数据复制到实验环境。

## 9. 代理、证书与网络

- 先检查现有代理：`echo $HTTP_PROXY $HTTPS_PROXY` / `$env:HTTP_PROXY`，不要随意覆盖系统代理。
- 工具参数级代理：`curl -x`、`pip --proxy`、`npm config set proxy`（仅临时/项目级）、`git -c http.proxy=`；避免全局污染。
- 企业/自签证书：把 CA 放进系统或工具信任库（Java `keytool`、Python `certifi`、Node `NODE_EXTRA_CA_CERTS`），记录证书指纹。
- WSL 的 localhost 代理需视网络模式（mirrored/NAT）配置；容器访问宿主要使用 `host.docker.internal` 或宿主机 IP。

## 10. 环境验收与回滚

脚本模板：

```powershell
# verify-env.ps1
$checks = @(
  @{ Name='git'; Cmd={ git --version } },
  @{ Name='node'; Cmd={ node -v } },
  @{ Name='python'; Cmd={ py -3.12 --version } },
  @{ Name='wireshark'; Cmd={ tshark -v } },
  @{ Name='x64dbg'; Cmd={ Get-ChildItem "C:\Tools\x64dbg" -ErrorAction SilentlyContinue } }
)
$fail = 0
foreach ($c in $checks) { try { $out = & $c.Cmd 2>&1; "{0}: {1}" -f $c.Name,$out } catch { "{0}: MISSING" -f $c.Name; $fail++ } }
exit $fail
```

- 记录安装包/镜像版本、哈希、下载 URL、安装时间；
- 保存修改前的 PATH/环境变量/配置文件备份；提供 `uninstall.ps1` 或恢复步骤；
- 对服务型组件写清端口、启动/停止命令、日志位置和数据目录；
- 交付 `bootstrap.ps1`/`bootstrap.sh`、`verify` 脚本、`README.md` 和离线包清单。

参考：Microsoft WSL 文档、Kali 官方文档、Docker Engine 安装文档、Frida/Ghidra/x64dbg 官方文档、Wireshark User's Guide、Aircrack-ng 文档、Hashcat Wiki。
