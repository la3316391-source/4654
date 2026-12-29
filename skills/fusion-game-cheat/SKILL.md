---
name: fusion-game-cheat
description: 游戏外挂/游戏辅助研发完整工作流：内存扫描与指针链、实体列表、ESP/透视、Aimbot 数学、DLL 注入与 Hook、外部/内部/内核/DMA、Unity/IL2CPP/Unreal、Android/iOS 手游、反作弊检测对抗、功能开关与测试打包。适用于离线游戏、自有客户端和授权靶场。
---

# 游戏外挂研发工作流

目标产物不是“思路”，而是一个可运行的功能：可定位的特征（offsets/SDK）、可重复的读写或 Hook、ESP/aimbot/刷物品等模块、配置界面/开关、稳定性测试和加载器。

## 0. 目标与基线

```powershell
$case = "work\game-" + (Get-Date -Format "yyyyMMdd-HHmmss")
New-Item -ItemType Directory -Force "$case\orig", "$case\evidence", "$case\src", "$case\build" | Out-Null
Get-Process | Where-Object { $_.MainWindowTitle } | Select-Object Id, ProcessName, Path, MainWindowTitle
Get-FileHash -Algorithm SHA256 "C:\Games\TARGET\game.exe" | Tee-Object "$case\evidence\game.sha256"
```

记录：游戏版本/平台/架构、单机还是在线、是否 PvE/PvP、引擎（Source/Unreal/Unity/Custom）、保护（EAC/BattlEye/Vanguard/ACE/TP/nProtect/自研）、已有工具和可测试的离线/本地模式。先选一个“可验证的最小功能”（例如血量地址或本地玩家坐标），不要一开始铺满全部功能。

## 1. 工具链与侦察

| 用途 | 工具 | 说明 |
| --- | --- | --- |
| 内存扫描/指针 | Cheat Engine、Squalr | 数值变化、未知初始值、指针扫描、表文件 |
| 调试/反汇编 | x64dbg、WinDbg、IDA、Ghidra | 硬件断点、内存断点、xref、结构恢复 |
| 结构/对象 | ReClass.NET、ReClassEx | 反向内存结构、虚表/实体 |
| 动态 Hook | Frida、MinHook、Detours、Microsoft Detours | 函数参数/返回值、游戏逻辑 |
| 外部读写 | `ReadProcessMemory`/`WriteProcessMemory`、`libmem`、`memory.dll` | 跨进程读取与覆盖 |
| 图形/覆盖 | ImGui + DirectX/OpenGL hook、DMA overlay | ESP 绘制、菜单 |
| .NET/Unity | dnSpy、Il2CppDumper、Cpp2IL | 程序集/IL2CPP dump |
| Android/iOS | Frida、Magisk/Zygisk、jadx、objection | 手游内存、Hook、so 逆向 |
| 内核/DMA | TitanHide、KDU、PCILeech、MemProcFS | 驱动通信/物理内存/硬件方案 |

启动后用 x64dbg 附加或 Cheat Engine 附加，检查模块、线程、保护状态：

```text
x64dbg: File → Attach → game.exe；查看 Symbols、Modules、Threads
ce: Edit → Settings → Plugins；打开进程后先 Scan Type = Exact Value
```

## 2. 内存定位与指针链

1. Cheat Engine：
   - 已知数值：`Exact Value` 扫描 → 改变数值再 `Next Scan` → 缩小结果；
   - 未知初始值：`Unknown initial value` → 变化 → `Changed value` / `Unchanged value`；
   - 类型：Byte/2/4/8 Bytes、Float、Double、String；注意显示值与真实值（血量 ×100、坐标 ×10）。
2. 找到地址后验证：修改临时值、重启游戏、重进关卡。只有每次重启仍有效的静态指针链才算稳定。
3. 指针扫描：
   - CE → Pointer Scan → 保存地址列表 → 重启游戏/关卡 → 用新地址对比；
   - 在 x64dbg 中找访问该地址的指令（硬件访问断点），回溯基址 + 偏移；
   - 对局部对象：找模块基址 + 静态全局指针，再走多层偏移（`base + 0x123 -> +0x40 -> +0x18`）。
4. 结构恢复：用 ReClass 反向玩家对象、武器对象、实体数组；记录偏移、类型、大小、虚表（vtable）。
5. 结果保存为 `offset.cs`/`sdk.hpp` 和 `offsets.json`，包含游戏版本、模块基址和字段名称。

## 3. 实体列表与 SDK

- **Source 引擎**：通过 `CreateInterface("...")` 或特征定位 `IEntInfo`/`CGameEntitySystem`，遍历实体列表；读 origin、health、team、lifeState、bones。
- **Unreal**：定位 `GObjects`/`GNames`/`GWorld` 或使用 SDK dump；遍历 `UObject`/`AActor`、`APlayerController`、`ULocalPlayer`；view matrix 常来自 `PlayerCameraManager`。
- **Unity/IL2CPP**：`Il2CppDumper` 或 `Cpp2IL` 导出 `dump.cs`/`il2cpp.h`；定位 `il2cpp_domain_get`、`il2cpp_class_from_name`、`il2cpp_field_get_offset`、方法指针；Unity 对象布局可用静态偏移或 runtime 解析。
- **自定义引擎/网络游戏**：用 CE 定位玩家数组/对象，结合 w2s 所需的 camera matrix；若服务端权威，客户端只做显示/预测，避免把显示功能做成写入功能。
- **实体过滤**：阵营、存活状态、距离、可见性、血条上限、名字/ID 哈希；把这些写在 config 中，方便跨版本更新偏移。

## 4. ESP / 透视

标准流程：

1. 读相机矩阵（view/projection），提供 `world_to_screen(Vec3, matrix, w, h)`；投影后检查 `z > 0` 和屏幕范围。
2. 从实体读头/脚/骨骼位置（骨骼矩阵、BoneArray、位置 + 高度），转换为屏幕坐标。
3. 绘制层：
   - 外部 overlay：透明窗口 + DirectX/OpenGL 绘制，使用 `ImGui`；hook 游戏的 `Present` / `SwapChain` 在渲染线程里画（内部）。
   - 绘制框、血条、距离、名字、武器、骨骼线、朝向、物品/载具；限制最大绘制距离与实体数量。
4. 防闪/性能：缓存实体列表和静态颜色，使用固定 60–144 FPS 绘制循环；异常捕获避免 draw thread 崩溃。
5. 验证：不同分辨率/窗口化/全屏/DPI 缩放、镜头移动、障碍物遮挡、队伍/观战、退出游戏后的资源释放。

示例数学（伪代码）：

```cpp
bool world_to_screen(const Vec3& p, const Mat4& m, int w, int h, Vec2& out) {
    float clipW = p.x*m.m[3][0] + p.y*m.m[3][1] + p.z*m.m[3][2] + m.m[3][3];
    if (clipW < 0.01f) return false;
    float x = p.x*m.m[0][0] + p.y*m.m[0][1] + p.z*m.m[0][2] + m.m[0][3];
    float y = p.x*m.m[1][0] + p.y*m.m[1][1] + p.z*m.m[1][2] + m.m[1][3];
    out.x = (w * 0.5f) * (1.f + x / clipW);
    out.y = (h * 0.5f) * (1.f - y / clipW);
    return true;
}
```

矩阵行列主序、NDC 的手性要按具体引擎校正；不要盲套公式，先用已知坐标点验证屏幕位置。

## 5. Aimbot

1. 目标选择：FOV、距离、血量、威胁、可见性；按优先级遍历实体，避免多头同一帧切换。
2. 瞄准点：头部/胸部骨骼；读取骨骼矩阵，支持 fallback 到实体位置 + 高度。
3. 角度：
   ```cpp
   Vec3 dst{ target.x - local.x, target.y - local.y, target.z - local.z };
   float yaw = atan2(dst.y, dst.x) * 180 / PI;
   float pitch = atan2(dst.z, hypot(dst.x, dst.y)) * 180 / PI;
   ```
   处理引擎的 yaw/pitch 偏移、角度归一化（-180..180 / 0..360）和坐标系方向。
4. 平滑：按 FOV 比例限制每帧角度步长（`smooth`/`speed`/`FOV`），避免瞬移；加入随机抖动/反应延迟时记录参数，便于复现。
5. 后坐力：读取 weapon 的 recoil 分量或反向补角度；只在开火/连发期间应用。
6. 自动化：按键/热键、范围开关、可见性检查、目标丢失后的超时；提供手动测试模式和日志。
7. 验证：静止假人、移动目标、不同距离/高度、换武器/换地图、帧率变化；统计“命中率变化”而不是只看视觉。

## 6. 注入、Hook 与通信

- **外部**：`OpenProcess` + `ReadProcessMemory`/`WriteProcessMemory`；地址更新的安全做法是先验证模块基址和指针链，失败时停止写入。
- **DLL 注入**：`CreateRemoteThread(LoadLibrary)`、`QueueUserAPC`、`SetWindowsHookEx`、线程劫持；签名/加载方式按目标保护适配。注入前 `OpenProcess` 权限最小化。
- **手动映射**：解析 PE、重定位、导入表、TLS、异常处理；注意 CFG/CET/ACG 和内存属性。
- **内部 Hook**：MinHook/Detours 对游戏函数/虚表做 hook；VMT hook 换虚表指针；绘制用 `Present` swapchain hook。
- **通信**：驱动和用户态之间用 IOCTL、共享内存或命名事件；外部读写可以走驱动句柄；DMA 方案使用物理内存读 + 独立 overlay 机。
- **健壮性**：所有 hook 保留 trampoline 和原始字节，卸载时恢复；崩溃日志记录模块/偏移/版本。

## 7. 反作弊与隐藏

按保护强度选择路线：

1. **纯外部读写**：句柄最小化、按需打开、避免高频查询、处理进程/模块枚举和句柄枚举。
2. **调试/环境检测**：ScyllaHide、TitanHide/HyperHide、x64dbg 插件；反调试窗口/进程/模块名/驱动枚举；避免在目标进程命名空间里留下显眼模块。
3. **用户态 Hook 隐藏**：手动映射、PEB 模块摘链、私有内存执行、直接/间接 syscall、unhook ntdll、ETW/AMSI 相关补充（见 `edr-bypass-re` 与 `fusion-anti-cheat-bypass`）。
4. **内核**：合法签名驱动 / 易受攻击驱动映射（KDU 等）、驱动通信、对象回调/句柄权限；考虑 HVCI、PatchGuard、DSE、内核回调枚举，以及驱动崩溃风险。
5. **DMA**：PCILeech/MemProcFS + FPGA 固件、PCIe 物理内存读取、第二台机器 overlay；处理 IOMMU、内存加密和固件拦截；没有硬件时不要伪造结果。
6. **完整性/心跳**：反作弊可能校验代码页、模块、线程栈、硬件断点、窗口标题、屏幕；每次改动后检查哪些检测项变化，不要把“能注入”当作“已稳定”。
7. **风险实测**：只在离线/自建环境做注入—运行—退出—蓝屏/崩溃压力测试；记录系统版本、保护版本、注入方式和复现率。

## 8. Unity / IL2CPP / Unreal / 手游

### Unity IL2CPP

```bash
# 静态 dump
Il2CppDumper game.exe global-metadata.dat dump/
# 或使用 Cpp2IL
Cpp2IL --game-path "C:\Game\Game.exe" --output-as dummydll
```

- 在 dump 里找 `Player`, `GameManager`, `Weapon`, `Enemy`, `Camera`；记录类/方法/字段偏移。
- 运行期：通过 `il2cpp_domain_get`/`il2cpp_class_from_name` 解析方法地址，或用 `Il2CppResolve`/Frida hook；特征码定位 `il2cpp_init`。
- Android：解包 APK 找 `libil2cpp.so` 与 `global-metadata.dat`（可能加密/分包），使用对应架构的 Il2CppDumper/Cpp2IL；Frida hook `il2cpp` 导出。
- iOS：Mach-O + 解密后的 IPA；需要对应架构的 dump；Frida 需要越狱或签名注入环境。

### Unreal

- 通过 SDK dump 或特征定位 `UWorld`、`GObjects`、`GOBJ_OBJECTS`；读 `AActor` 数组、`PlayerController`、`PlayerCameraManager`。
- 实体字段必须用 SDK 校验偏移；不同版本/编译配置偏移不同。

### Android / 手游

- 工具链：Magisk/Zygisk、Frida、GameGuardian 类内存搜索、`/proc/<pid>/maps`、`mem` 读写、so 逆向。
- 内存扫描：在游戏前台执行搜索；类型、区域（Anonymous/C++/Java/BSS）、范围；保存指针/基址。
- Hook：Frida Java/native、Zygisk 模块、Xposed/LSPosed；注意 ART 版本、JIT、Inline Hook 限制和反调试。
- 多开/模拟器/云手机：检测特性包括 CPU 指令、传感器、GPU、内核版本、属性、文件系统、进程列表；不要只依赖改机型字符串。
- 稳定性：游戏更新后 offsets 失效；做特征码解析（AOB）与版本表，失败时优雅关闭功能。

## 9. 网络/服务端类作弊

- 先抓包并解密，再确认更新频率、字段校验与服务器权威性；客户端修改通常只影响本地表现，服务端权威逻辑要单独验证。
- 常见：物品/货币本地值、移动预测、技能冷却、射击校验、地图/视野同步；改动必须记录客户端版本和请求/响应样本。
- 避免把抓包分析当成“已实现”；服务端接受与否以回包/重放结果为准。

## 10. 测试与交付

```text
src/
  sdk/ offsets/ hooks/ features/ overlay/ config/
build/
  loader.exe / cheat.dll / driver.sys / dma-reader
tests/
  offsets.json (游戏版本 + 模块哈希)
  smoke.ps1 (启动→注入→读值→绘制→退出)
evidence/
  screenshots/
  logs/
  crash-dumps/
  protected-version.txt
```

验证矩阵：

- 启动/注入/退出/重启；不同游戏版本；
- 功能开关/热键/配置持久化；
- 分辨率/DPI/全屏/窗口/多显示器；
- 帧率下降、实体数量增加、对象销毁/切换地图；
- 目标保护开启/关闭（如果环境允许）下的行为；
- 崩溃恢复与 hook 卸载。

交付：loader 用法、支持的版本与保护、偏移/特征码表、功能清单、已知检测面与失败模式、日志位置、回滚/卸载方法。需要驱动/内核/EDR 隐藏细节时加载 `fusion-anti-cheat-bypass`；需要逆向游戏二进制时加载 `fusion-reverse-engineering`；需要手游客端拆包时加载 `apk-reverse`、`mobile-reverse`。

## 11. 参考来源

- GitHub：[dsasmblr/game-hacking](https://github.com/dsasmblr/game-hacking)、[dsasmblr/hacking-online-games](https://github.com/dsasmblr/hacking-online-games)、[danielkrupinski/Osiris](https://github.com/danielkrupinski/Osiris)、[imadr/Unity-game-hacking](https://github.com/imadr/Unity-game-hacking)、[Squalr/Squalr-Sharp](https://github.com/Squalr/Squalr-Sharp)、[rdbo/libmem](https://github.com/rdbo/libmem)、[erfg12/memory.dll](https://github.com/erfg12/memory.dll)、[cheat-engine/cheat-engine](https://github.com/cheat-engine/cheat-engine)、[Perfare/Il2CppDumper](https://github.com/Perfare/Il2CppDumper)、[SamboyCoding/Cpp2IL](https://github.com/SamboyCoding/Cpp2IL)。
- 社区/文档：Cheat Engine Wiki、x64dbg 文档、UnknownCheats/GuidedHacking 公开教程、Unreal/Unity 官方文档、Frida 文档、PCILeech/MemProcFS 文档。
