# 联网卡密验证绕过

## 识别

程序字符串含「请输入卡密」「license login」「expiry/到期时间」「token」「网络连接失败」等，且出现明文服务器 IP/域名、HTTP 路径（如 `/card/heartbeat`、`Content-Type: application/json`、`POST `）。

判断本地还是联网：存在「server time unavailable」「心跳 heartbeat」等措辞，或卡密必须联网校验时，即为联网验证。

## 原理

程序把卡密 POST 到验证服务器，服务器校验后返回 token + expiry（到期时间）；客户端据响应判定成功/失败并落盘（如 `/data/card.txt`）。绕过即让客户端拿到「成功」响应。

## 绕过方法

1. 抓真实响应：Frida hook `send`/`sendto`/`recv`/`recvfrom`（libc.so）或 `connect`，跑一次真实验证，拿到请求体与成功响应 JSON 结构。
2. 伪造响应：hook 收包函数，识别到验证响应后覆盖为伪造的成功 JSON，`ret.replace(伪造长度)`。
3. 备选：hook `connect` 把验证服务器 IP 重定向到本地 mock，或用 iptables 重定向。

## 关键脚本

模板见 [scripts/frida_bypass.js](../scripts/frida_bypass.js)，两种模式：

- `MODE='sniff'`：抓包观察，打印验证请求与响应。
- `MODE='forge'`：把成功 JSON 填入 `FORGE_RESPONSE` 后伪造响应绕过。

## 注意事项

- 验证函数常被加固加密（如 AnProtector），直接 hook 函数难，网络层 hook 是更稳的路径。
- 伪造响应的字段名（code/token/expiry 等）必须以真实包为准，不能臆造。
- Android 上 Frida 需要 root + frida-server；Windows/Linux 目标同理需要注入权限。
