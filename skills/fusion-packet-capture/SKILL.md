---
name: fusion-packet-capture
description: 抓包与流量分析完整工作流：tcpdump/Wireshark/tshark/dumpcap、mitmproxy/Burp 代理抓包、Chrome/curl/Electron 的 SSLKEYLOGFILE 解密、PCAP 提取与重放、TLS/HTTP2/WebSocket/gRPC/DNS 分析。适用于桌面、Web、API、Android 和本地回环服务。
---

# 抓包与流量分析工作流

产物：可重放 PCAP/PCAPNG、捕获条件（接口、过滤器、时间、代理）、TLS 解密材料说明、提取出的请求/响应或协议字段、可复现分析命令、隐私处理后的报告。

## 1. 选择捕获点

| 场景 | 首选 | 备注 |
| --- | --- | --- |
| 本机回环 HTTP(S) | mitmproxy/Burp 代理 | 先解决 CA 信任和 pinning |
| 普通网络流量 | dumpcap/Wireshark/tcpdump | 需要 Npcap/libpcap，抓到完整帧 |
| Linux 服务器无 GUI | `tcpdump -i any -s 0 -w` | 配合任务结束后 `-r` 分析 |
| Windows 无 GUI | `dumpcap.exe -i <n>` | 存在 Npcap 时可用 |
| Android 未 root | PCAPdroid/系统 VPN 抓包 | 应用级抓包，依赖 App 允许 VPN |
| Android root/越狱 iOS | tcpdump、Frida 抓 socket | 证书 pinning 需额外处理 |
| WebSocket/SignalR | 浏览器 DevTools WS 面板 + PCAP | 长连接需截取握手和帧 |
| TLS 应用 | SSLKEYLOGFILE / 代理 CA / 内存密钥 | 首选 keylog 解密，代理可能被 pinning 阻止 |

## 2. 捕获命令

Linux（替代 `eth0` 为实际接口）：

```bash
sudo tcpdump -i any -s 0 -w capture.pcapng
# 带过滤、滚动文件
sudo tcpdump -i eth0 -s 0 -w 'cap-%Y%m%d-%H%M%S.pcap' -G 300 -C 100 'tcp and host 10.0.0.5'
```

Windows（Npcap + Wireshark）：

```powershell
dumpcap -D                              # 列出接口
dumpcap -i 3 -s 0 -w capture.pcapng -a duration:300
tshark -D
```

常用 BPF：

```text
host 10.0.0.5 and (tcp port 80 or tcp port 443)
tcp[tcpflags] & (tcp-rst|tcp-fin) != 0
udp port 53
!(arp or icmp6 or multicast)
```

抓取时尽量同时记录：UTC 时间、接口 IP、路由、DNS 解析结果、代理设置。回环流量通常走 loopback 接口而非物理网卡。

## 3. 授权与代理抓包

mitmproxy：

```bash
mitmproxy -p 8080 --set confdir=~/.mitmproxy
# 只抓取非浏览器客户端时，直接设置 HTTP_PROXY/HTTPS_PROXY
curl -x http://127.0.0.1:8080 -k https://TARGET/
```

- 安装并信任 mitmproxy CA：`http://mitm.it`。
- 导出 HAR/流量：mitmproxy web 界面或 mitmproxy2swagger；也可以 `mitmdump -w flows.mitm` 后离线分析。
- 透明代理（Linux）：将网关流量重定向到 8080，注意防火墙、DNS 和 IPv6。
- 浏览器/Electron：设置系统代理或用启动参数；Chromium 可加 `--proxy-server=http://127.0.0.1:8080`。
- Android：Wi-Fi 代理指向电脑，安装用户 CA 到系统信任或仅在调试配置中信任；7.0+ App 默认可能不信任用户 CA，需要 network_security_config 或 root 将 CA 移入系统证书。
- iOS：安装描述文件并在“证书信任设置”启用。
- 遇到 TLS pinning：先用 Frida hook 常见校验函数（`TrustManager`/`OkHttp`/`SSLContext`/BoringSSL 等），确认 pinning 位置之后再考虑拦截。

## 4. TLS 解密

### 4.1 浏览器/命令行 keylog

启动带 keylog 的进程：

```powershell
$env:SSLKEYLOGFILE = "$PWD\work\tlskeys.log"
& "C:\Program Files\Google\Chrome\Application\chrome.exe" --ssl-key-log-file="$env:SSLKEYLOGFILE"
curl.exe --ssl-key-log-file="$env:SSLKEYLOGFILE" https://example.com
```

Electron/Node 原生 TLS 不保证自动读取该变量；可用代理或 `NODE_OPTIONS`/代码 hook。Firefox 可在 `about:config` 设置 `security.ssl.keylog_file`（旧版本）或环境变量。

### 4.2 Wireshark/tshark 解密

Wireshark：首选项 → Protocols → TLS → `(Pre)-Master-Secret log filename` 指向 `tlskeys.log`。

```bash
tshark -r capture.pcapng -o tls.keylog_file:tlskeys.log -Y http.request -T fields -e ip.src -e http.host -e http.request.method -e http.request.uri -e http.file_data
```

没有 keylog 时不要浪费时间“破解 TLS”；改用代理 CA 或端点上层的 hook（例如导出随机数、hook 加密前后数据）。TLS 1.3 对被动解密更严格；只有密钥日志或会话密钥可用。

## 5. PCAP 快速分析

```bash
capinfos capture.pcapng
tshark -r capture.pcapng -q -z conv,tcp
tshark -r capture.pcapng -Y "http.request" -T fields -e frame.number -e ip.src -e ip.dst -e http.host -e http.request.uri -e http.user_agent
tshark -r capture.pcapng -Y "dns" -T fields -e dns.qry.name | sort -u
tshark -r capture.pcapng -Y "tls.handshake.extensions_server_name" -T fields -e tls.handshake.extensions_server_name | sort -u
tshark -r capture.pcapng -Y "http.response" -T fields -e http.response.code -e http.content_type -e http.content_length
```

- 追踪流：`tshark -r cap.pcapng -q -z follow,tcp,ascii,<stream_index>`；或者 Wireshark 右键 → Follow → TCP/HTTP/TLS Stream。
- 导出对象：
  ```bash
  tshark -r cap.pcapng --export-objects http,http_objects
  tshark -r cap.pcapng --export-objects smb,smb_objects
  ```
- 查看 NTLM/Kerberos：`tshark -Y ntlm -V` / `-Y kerberos`；HTTP NTLM 握手不等于可用明文口令。
- HTTP/2：Wireshark 显示为 `HTTP2`，tshark 用 `-d tcp.port==443,http2` 或 `-Y http2`；HPACK 解码依赖完整流。
- WebSocket：`-Y websocket`；注意帧掩码和压缩扩展。
- gRPC/Protobuf：需要 `.proto` 或 wire-type 推断；先提取明文帧（HTTP/2 DATA），再用 `protoc --decode_raw` 或 grpcurl 对比。
- DNS/ICMP/QUIC 隧道：检查载荷长度分布、域名熵、时序与目标端口；先做统计再判断。
- 大 PCAP：`editcap -A/-B` 切片、`mergecap` 合并、`tshark --ring-buffer` 减少内存。

## 6. 提取凭证、Token 与 API 样本

- HTTP：Authorization/Cookie/Set-Cookie/CSRF token；注意 Cookie 可能带加密签名，重放需要匹配时间与绑定。
- 登录接口：记录完整请求体、响应、错误分支和限速头。
- JWT：保存 header/payload/签名，分析 `alg`、`kid`、`exp`、`aud`、`iss`；是否可重放取决于服务端校验。
- TLS 解密后的 PCAP 是证据，但报告前删去无关的敏感数据，只保留复现所需最小字段；可以使用占位符替换 secret。
- 将提取结果生成 HAR/curl/HTTPie 或 Python requests 脚本；用 `curl -x` 直接从代理重放。

## 7. 重放与导出

```bash
# 重放已有 HTTP 流（需先恢复明文）
mitmproxy -r flows.mitm --mode regular --set upstream_cert=false
# 从过滤后的 PCAP 重放（谨慎控制速率）
tcpreplay --intf1=eth0 --pps=20 selected.pcap
# HTTP 请求重放
curl -x http://127.0.0.1:8080 -H @headers.txt -X POST --data-binary @body.bin https://TARGET/ENDPOINT
```

从 PCAP 直接生成请求（需代理或 HTTP 流已解密）：

```bash
tshark -r cap.pcapng -Y "http.request" -T fields -e http.request.full_uri -e http.content_type -e http.file_data
```

## 8. 交付清单

```text
evidence/
  capture.pcapng
  tlskeys.log            # 若使用；不进入公开报告
  mitm-flows.mitm
  extracted/
    requests.http
    responses.json
    objects/
  analysis.md
```

交付时写明：接口/过滤器、采集时间、网络路径、是否经过代理、TLS 解密方式、已知缺口（未抓到握手/被 pinning 阻止/QUIC 未解密）、重放命令与清理步骤。需要协议字段逆向时加载随包 `protocol-reverse`；需要 Wi-Fi 层抓包时转 `fusion-wifi-handshake`。
