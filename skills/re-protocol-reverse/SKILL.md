---
name: re-protocol-reverse
description: 协议逆向学习包：从 PCAP / 代理导出 / 客户端日志恢复自定义二进制协议的帧布局、状态机、序列化与加密方式，产出消息类型表和可复现的解码脚本；覆盖定长头、魔数、TLV、Protobuf/gRPC、WebSocket 帧、压缩与加密帧。
---

# 协议逆向：从流量到帧布局与消息字典（re-protocol-reverse）

> 自包含学习包。适用：自定义二进制协议、Protobuf/gRPC、WebSocket 帧、PCAP 驱动的协议恢复。不适用：纯 Web 参数签名（走前端 JS 逆向）。

## 1. 输入素材

- PCAP / pcapng 抓包
- 代理导出（mitmproxy/Burp 的 flow、HAR、JSON）
- 客户端日志（请求/响应 hex dump）
- 客户端二进制（序列化/加解密函数在这里）
- 协议文档（如果有）

## 2. 四阶段工作流

### Phase 1 — 采集与分诊

逐项回答并记录：
- 方向：C→S / S→C；是否有握手、心跳、重连；消息是否分片。
- 帧边界：有没有魔数（如 `0xDEAD`）、固定头、长度字段（端序、含不含头）？
- 片段结构：TLV（type-length-value）重复？定长字段？varint？
- 压缩：zlib / gzip / lz4 / snappy？
- 加密：帧内 AES / ChaCha20？是否有 nonce/IV 在头里？密钥来自哪里（客户端 so/dll/JS）？

```bash
# 看 payload 十六进制
tshark -r cap.pcap -T fields -e frame.number -e ip.src -e tcp.payload

# 只看某个端口
tshark -r cap.pcap -Y "tcp.port==4433" -T fields -e tcp.payload | head

# 跟踪 TCP 流还原
tshark -r cap.pcap -qz follow,tcp,raw,0
```

### Phase 2 — 帧布局还原

- 把同类消息对齐排列，找**不变的字节**（魔数/版本/类型）和**自增序列号**。
- 长度字段：大端还是小端？含不含头？是否包含自身长度？是总长还是负载长？
- 校验字段：CRC16/CRC32、checksum、HMAC 放在哪、覆盖哪些字节（通常不含校验位本身）。
- 画状态机：`Connect → Auth → Ready → Request/Response → Close`；心跳/重连放在哪一步。
- 工具：Wireshark 自定义 dissector 草稿、ImHex 模式、010 Editor 模板、Kaitai Struct、Scapy。

常见布局模式：

| 模式 | 特征 | 提示 |
|---|---|---|
| 定长头 + 变长体 | 前 2/4 字节长度 | 注意长度是否包含头 |
| 魔数开头 | 固定 `0xDEAD` / `0xCAFE` | 便于流再同步与校验 |
| TLV | type-length-value 重复 | type 枚举即消息字典 |
| Protobuf | 字段号 + varint | `protoc --decode_raw` |
| 加密帧 | 熵高、无明文 URL/字符串 | 先找 nonce/IV 与密钥派生 |

最小解析骨架：

```python
import struct

def parse_frame(buf: bytes):
    magic, length, msg_type = struct.unpack_from(">IHI", buf, 0)
    body = buf[10:10 + length]
    return {"magic": magic, "type": msg_type, "body": body}
```

### Phase 3 — 序列化与加密

- **Protobuf**：`protoc --decode_raw < body.bin` 先看结构；用 blackboxprotobuf / pbtk 反推 `.proto`；反复出现的字段号记进表。
- **gRPC**：HTTP/2 headers + protobuf body；用 grpcurl（有反射的话）/ 自己解析 frames。
- **WebSocket**：先看握手（HTTP Upgrade），再看 opcode 与 mask；有 permessage-deflate 就先解压。
- **加密**：找密钥派生与 IV 的邻域；密钥通常在客户端 so/dll/JS 里——联合 `ida-reverse` / `js-reverse` / `apk-reverse` 专题。
- **重放**：仅在授权范围内；先重放无害字段（查询类），再考虑敏感操作。

### Phase 4 — 产物（必须交付）

- 消息类型表：`name / opcode / fields（偏移/类型/长度/端序）`
- 至少 1 条可复现的解码命令或脚本
- Evidence：原始 hex 摘录（脱敏）+ 解码结果 + 状态机图

示例消息表：

| opcode | name | 布局 |
|---|---|---|
| 0x01 | HELLO | magic u32 \| len u16 \| ver u8 \| flags u8 \| payload[len] |
| 0x02 | AUTH | token_len u16 \| token bytes |
| 0x03 | DATA | seq u32 \| crc32 u32 \| body |

## 3. 工具链

| 工具 | 用途 |
|---|---|
| tshark / Wireshark | PCAP 解析、流跟踪、自定义 dissector |
| Python3 + struct / Scapy | 解码与重放脚本 |
| blackboxprotobuf / pbtk / protoc | 未知 Protobuf |
| ImHex / 010 Editor / Kaitai Struct | 二进制模板与结构图 |
| Frida / mitmproxy | 运行时抓明文、抓密钥 |
| IDA / Ghidra / r2 | 找序列化/加密函数 |

## 4. 常见坑

- 长度字段含不含头搞错，导致所有帧偏移全错。
- 压缩/加密没识别就对 payload 硬解。
- 校验字段覆盖范围弄错（包含了校验位自身）。
- 只看到一个方向的流量就下结论；请求和响应要成对看。
- 样本太少：先做状态机与消息类型，不要急着猜语义。
- 加密帧：先找 nonce/IV 和密钥，不要在密文上做模式匹配。

## 5. 自检清单

- [ ] 帧边界确定，长度字段端序与是否含头已验证
- [ ] 校验算法与覆盖范围已验证（能对多条样本复算通过）
- [ ] 状态机画出来了（握手/认证/心跳/重连）
- [ ] 消息类型表完整
- [ ] 解码脚本可复现，最少的 1 条 hex 样例 → 结果
- [ ] 若加密：密钥/IV 来源已定位

## 6. 与其他专题的关系

- 密钥与序列化逻辑在客户端里 → `re-unpacking`、`re-vm-bytecode`、`re-string-encrypt` 配合。
- 反调试挡住抓包/调试器 → `re-anti-debug`。
- 自定义 VM 字节码也算一种"协议" → `re-vm-bytecode`。

## 7. 原始资料出处

- `原始资料/protocol/protocol-reverse/SKILL.md` 与 `references/protocol-workflow.md`（zhaoxuya520/reverse-skill）
- `原始资料/protocol/competition-custom-protocol-replay/`（GALIAIS，状态化重放）
