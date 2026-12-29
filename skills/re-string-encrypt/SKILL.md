---
name: re-string-encrypt
description: 字符串加密与恢复学习包：识别并还原 XOR（单字节/密钥调度/滚动密钥）、AES、RC4、Base64、栈字符串、运行时拼接、函数名哈希（DJB2/ROR13/CRC32/FNV-1a）等字符串混淆，给出动态断点抓明文、Unicorn/脚本仿真解密、批量回写注释与验证的方法。
---

# 字符串加密：识别、还原与批量解密（re-string-encrypt）

> 自包含学习包。静态 strings 全是乱码或短片段时，多半是字符串加密；目标是把明文恢复出来并批量标注。

## 1. 常见形态（先对号入座）

| 形态 | 特征 | 恢复方式 |
|---|---|---|
| XOR 循环 | 对字节数组 `s[i] ^= key` 的循环 | hook / 模拟解密函数 |
| 密钥调度 XOR | `key[i % keyLen]` 滚动 | 提取 key 数组，离线解密 |
| 栈字符串 | 一条条 `mov [esp+n], 'H'` 拼出来 | 反编译/脚本重排，或 IDA FLIRT / Ghidra 脚本 |
| RC4 | 密文块 + 二进制里/运行时派生 key | 提取 key，离线 RC4 解密 |
| AES | 密文块 + 运行时派生的 key/IV | hook 解密后抓明文 |
| Base64 变体 | 字符集/表被改 | 找解码函数，确认变体后自己解 |
| 运行时拼接 | `"Create"+"Remote"+"Thread"` 或 ASCII 码数组 | 动态跑，断在调用点看拼接结果 |
| 函数名哈希 | 没有明文 API 名，只有一堆整数常量 | 识别哈希算法，遍历导出表反查 |

## 2. 识别线索

- 熵分析：`.rdata`/数据段里有一块高熵小块（比正常文本高很多）。
- 字符串交叉引用指向一个会被多次调用的函数（解密函数），而不是直接引用字符串。
- 导入表里看不到 `CreateRemoteThread` 这类敏感 API，但程序能调用它们（哈希解析/动态取址）。
- 运行时断在 `strcmp`/`printf` 一类函数，发现参数是明文，但静态没有。

## 3. 常见算法族（自己写解密器时要区分）

**XOR**：单字节密钥（`s[i] ^= k`）、密钥调度（`key[i % n]`）、滚动密钥（`key = f(key, i)`）、异或前先做加减、按 dword/qword 而不是按字节。

**RC4**：KSA 初始化 S 盒 + PRGA 生成密钥流；加解密同一操作。特征是 256 字节 S 盒初始化循环和 `s[i]+s[j]` 相关运算。

**AES**：密文长度通常是 16 的倍数；找 S-Box/密钥扩展特征。

**Base64**：字符集 `A-Za-z0-9+/=`；可能被换成自定义表。

**栈字符串 / 动态构造**：单字符或整数常量写入栈/堆，再拼接或传给 API。

**函数哈希**（用于隐藏 API 名）：

| 算法 | 公式 | 常见于 |
|---|---|---|
| ROR13 | `h = (h >> 13 | h << 19) + c` | shellcode / Metasploit |
| djb2 | `h = h * 33 + c`（初值 5381） | 多种恶意代码 |
| CRC32 | 标准 CRC32(函数名) | 较成熟的保护器 |
| FNV-1a | `h = (h ^ c) * 0x01000193` | 现代恶意代码 |

反查：遍历目标 DLL 的导出表，对每个导出名算同一个哈希，和目标常量比对即可恢复 API 名。

## 4. 恢复方法（从易到难）

### A. 动态抓明文（最快）

1. 在解密函数返回处 / 字符串被使用处（如调用 `printf`、`CreateFileA`）下断。
2. 读出缓冲区的参数（指针、长度、key）。
3. 在内存窗口里把明文读出来（x64dbg：内存搜索 ASCII；Frida：hook 目标函数打印参数）。
4. 记录：密文地址、长度、算法、key。

### B. 模拟解密函数（可控、可批量）

用 Unicorn 把解密函数当黑盒跑：

```python
from unicorn import *
mu = Uc(UC_ARCH_X86, UC_MODE_64)
mu.mem_map(0x400000, 0x10000)
mu.mem_write(0x400000, code_bytes)          # 解密函数代码
mu.mem_write(0x500000, encrypted_bytes)     # 密文缓冲区
mu.emu_start(decrypt_start, decrypt_end)
plaintext = mu.mem_read(0x500000, length)
```

或者更简单的：直接照抄解密逻辑用 Python 重写（看反编译代码 5 分钟就能复刻）。

### C. 脚本批量处理

1. 找出所有 xref（谁调用了这个解密函数/引用了这块密文）。
2. 提取每个调用的参数（密文地址、长度、key）或 key 调度。
3. 循环解密，把明文写回 IDA/Ghidra 注释或导出映射表。
4. 用其他样本点验证（不是只看一个）。

### D. 栈字符串 / 动态构造

- 反编译看写入顺序（常见是逐字节写 `mov [rsp+i], imm8`）。
- 用 Ghidra/IDA 脚本或符号执行把这些立即数按偏移还原。
- 也可以在函数返回后 dump 缓冲区。

## 5. 检测与对抗（了解防御方怎么看）

- 熵分析、已知混淆模式签名（例如固定 key 0xAA）。
- 仿真执行解密后扫描内存、监控解密函数调用（API trace）。
- 内存扫描：运行时扫解密后的明文。
- 对抗：自定义算法、多层混合（AES+XOR+Base64）、每 payload 独立 key、延迟解密（不要启动时全解）、混淆解密代码本身。

## 6. 常见坑

- key 不是常量而是运行时派生（从注册表/时间/环境算出来）。
- 解密是原地覆盖：第二次读时已经变了。
- 多字节 key 的周期/初值搞错；加减和异或的先后顺序搞错。
- 长度字段本身是加密的，长度猜错导致解出乱码。
- 大写/小写/宽字符（UTF-16）版本；字符串含嵌入 NUL。
- 混淆层：解密函数本身被控制流平坦化（先做 `re-vm-bytecode`/`re-unpacking`）。

## 7. 自检清单

- [ ] 已确认是字符串加密（不是壳、不是压缩）
- [ ] 定位到解密函数与所有相关数据引用
- [ ] 算法与 key/IV 来源说清楚
- [ ] 已批量还原并回写注释/映射表
- [ ] 至少两个独立样本点验证正确
- [ ] 若是函数哈希：反查表能还原出 API 名

## 8. 与其他专题的关系

- 混淆/反汇编花招见 `re-vm-bytecode` 与 `re-unpacking`（SMC）。
- 动态断不下来先看 `re-anti-debug`。
- 用 Z3/Unicorn 解复杂变换：`re-symbolic-exec`。

## 9. 原始资料出处

- `原始资料/string/SKILL.md`（本机 skillfusion vendor/codex-skills · string-obfuscation，含 XOR/AES/RC4/Base64/动态构造/函数哈希示例）
- `原始资料/string/code-obfuscation-deobfuscation/SKILL.md` 第 6 节「STRING ENCRYPTION」与第 7 节「IMPORT HIDING」（yaklang/hack-skills）
