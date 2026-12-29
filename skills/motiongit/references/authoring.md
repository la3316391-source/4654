# 从完成工程提炼可复用模板

适用于作者提炼、升级及重新封装自己有权发布的 HTML、DOM、Canvas 或兼容原生工程。只拿到成片时，可以做参考设计；成片不能证明源动画、音效及运行依赖已完整提取。使用官网下载的个人模板制作新视频，回到上级 `SKILL.md` 的个人包入口。

## 1. 固定范围和来源

先按用户指定的工程和版本清点场景、控件、文字动作、背景、粒子、相机、转场、音效和跨场尾音。默认覆盖指定范围，不因为私人媒体、移植困难或演示片未选中而省略源动作。用户明确选择片段时，交付说明也限定到该片段。

保留源工程，在新目录提炼。登记每个源单元的入口、共享依赖、用户内容、素材口及验证结果；相似实现可以复用，但不能丢掉不同编舞和音效。源码存在于 ZIP、演示能播放、音效调用数量一致都不等于完整覆盖。存在未处理项时交付明确的部分提炼草稿，不能称完整模板。

制作工具、客户端和模型按实际来源填写 `ai.authoring`。打包工具单独记在 `extensions["motiongit.com:packaging"]`，不改写原制作来源。Claude 是推荐工具，上传不按工具品牌限制；最终以当前平台检查和人工效果审核为准。

## 2. 把方法与本期内容分开

保留动作、样式、渲染引擎及必要资源，把原片标题、事实、数字、人物、作品墙和私有录屏变成有实际用途的输入。原素材的运动载体也要保留，不能用删掉素材的办法跳过场景。

- `params.schema.json` 声明真实消费的字段、类型、容量、缺省行为和合法数量；新输入必须实际改变画面。空替换列表、旧 demo 重放不能算新内容适配通过。
- `guide.json` 说明适用类型、表达目的、素材角色、文字来源、时长策略和缺失输入的处理。已有能力不依赖用户猜参数；没实现的能力不能只写进指南。
- `ai.entry` 与 `ai.guide` 指向一致、可读的制作说明。入口给出实际输入结构及必要示例；若返回的是 schema 文件路径，就清楚要求读取文件，不能把路径字串当作结构对象。
- 保留否定、条件、程度、数量单位和因果关系。清单、比较和结论按各自含义编排，行动句不自动变成第四个编号，未完成事项不套用已完成动画。
- 源结构不适合新内容时，优先选同风格合适组件、拆镜头或明确容量缺口。新增表达组记为扩展，不拿它抵扣原场景遗漏。
- 用真实字体测量短文案、最大合法容量及增减条目的情况，检查最终字形、过冲与遮挡。多语言和画幅只声明实际支持并验证过的范围。

来源归档、原完整样片、私人照片、原旁白和提炼笔记放在发行包外。运行核心只保留可复用方法、允许再分发的素材、字体和许可。扫描器不能识别照片肖像、素材授权或所有私人信息，需结合实际内容检查。

## 3. 路径、声音与时间依据

### 跨平台路径

包内清单、计划和素材绑定使用相对路径及 `/` 分隔符。Python 在序列化相对 `Path` 时用 `.as_posix()`，不要直接 `str(path)` 把 Windows 的反斜杠写进 JSON。读取边界先按声明规范化，再校验路径位于允许根目录；仅用 `startsWith('user-assets/')` 不足以完成路径安全检查。只处理路径字段，不能把所有文本里的反斜杠全局替换。

包内容可以只读；准备、缓存和输出写入用户实例或工具默认缓存。验证新目录、含空格路径、只读来源和 Windows 路径形式；实际 Windows 导出未做时如实写未验证。

### 原声完整性

分别记录视频和音频的起点、时长、采样率、声道及输出时钟。默认保留完整原声、开头留白、内部停顿和句尾；用户明确选段时，对声音、字幕和人物画面应用同一裁切映射。不能为了迁就固定动画而拉伸人声或独立重置音频起点。

浮点音频 `[-1,1]` 不能直接 `astype(int16)`，这会把大多数采样截为零。使用明确的 PCM 编码转换或经检查的缩放、裁切和量化。下面是保留共同时间原点的 FFmpeg 抽音示例；先探测实际输入，对特殊时间戳另做核对：

```sh
ffprobe -v error -show_entries format=start_time,duration:stream=index,codec_type,start_time,duration,sample_rate,channel_layout -of json SOURCE.mp4
ffmpeg -copyts -start_at_zero -i SOURCE.mp4 -map 0:a:0 -vn -af "aresample=async=1:first_pts=0" -c:a pcm_s16le -ar 48000 VOICE.wav
```

保留原文件，抽音和最终混音均检查实际解码样本、非有限值、全零音轨、峰值及完整时长；安静音频不能仅凭固定响度阈值误判失败。ASR 需要的低采样率副本单独生成，最终配音继续绑定完整原声或等价的高质量音轨。音乐、人声和动作音效分别绑定；“没有音乐”与“完全静音”分别处理。

### 字幕和动作对应

把原声时钟、用户提供的 ASR/字幕、助手新编排的强调时间、模板实际输出分开记录。收到音画不合反馈时先比较这些证据，不能只凭成片就归因于模板或用户 ASR。

句级字幕只提供句级时间。没有真实更细对齐时，将完整句对应整体标题、说明或结论；不能按字数平均分配或凭感觉猜左右、关键词的切换点，再标作词级实测。

确实使用词级或短语强调时，保存实际 ASR／强制对齐原始结果、原声摘要、工具及版本、时间基准、裁切偏移和引用词索引。由被引用词的真实区间推导时点，检查文本、顺序和输出范围；生成计划后保留对应证据，渲染前复核绑定。摘要一致只证明文件可追溯，不能证明识别准确或语义正确。

原识别记录与人工或助手修订分别保留。对照实际声音检查否定词、数字、句尾和关键短语。最终编码还要核对字幕可读区、强调可见性与所讲内容；正确的时间字段不保证渐变字、遮罩或层级下的焦点真正可见。

## 4. 需要时间与动态装饰的设计

用户或所选源风格需要时间与动态装饰时，可安排右上角输出时间与圆形动态装饰标志交替，作为模板视觉设计的一部分。使用如 `cornerDecoration`、`timeBadge` 的名称，guide 自然描述显示效果；用户修改设计时遵循其要求。此设计不是其它作者模板的上传或可用性门槛，不添加强制保留提示。

从 [MotionGit 品牌资源](https://motiongit.com/brand)按许可选择实际素材，并如实记录来源、商标、许可与摘要。时间取最终输出时钟；浅底、深底选对应资源，保持透明度、动画相位和淡入淡出。素材许可和可再分发范围独立核对。

预览和导出共用同一合成入口，原生场景、文字扩展及已支持画幅均接通。旧角标先去重，短片也应检查完整交替，避免遮挡人物、章节、字幕和片尾。仅放资源文件、官网 demo 出现或代码有定义，不能证明用户新内容导出会显示。

从实际最终视频检查时间、装饰、时间恢复及中间淡变；确认透明素材没有黑底、声音没有被覆盖。后处理若只改画面，应保持原音轨及时间对应，并验证最终编码。

## 5. 内容清单与打包

当前内容层版本为 `0.1.0-draft.1`；个人交付外层 `personal-download-v1` 的 `1.0.0-rc.1` 是另一个层级，不能写进内容清单的 `specVersion`。模板版本、skill 版本和命令工具版本也分别管理。以 [当前规范](https://motiongit.com/spec)及 [内容层 Schema](https://motiongit.com/schema/motion/0.1.json)核对实际字段。

```text
motion.json
guide.json
README.md
params.schema.json
presets/demo.json
motion.lock.json
asset-manifest.json
src/
assets/
licenses/
integrity.json
```

根目录直接放 `motion.json`。`SKILL.md`、渲染脚本及适配器按实际入口需要加入，不要求改写原引擎。内容清单示例：

```json
{
  "$schema": "https://motiongit.com/schema/motion/0.1.json",
  "format": "motiongit-template",
  "specVersion": "0.1.0-draft.1",
  "template": { "id": "example-title", "version": "1.0.0", "name": "Example Title" },
  "runtime": { "profile": "html-canvas/1", "entry": "src/index.html", "dependencyLock": "motion.lock.json" },
  "parameters": { "schema": "params.schema.json", "defaultPreset": "presets/demo.json" },
  "assets": { "manifest": "asset-manifest.json" },
  "output": { "width": 1920, "height": 1080, "fps": { "num": 30, "den": 1 }, "durationPolicy": "fixed", "durationSeconds": 6 },
  "license": { "file": "licenses/TEMPLATE-LICENSE.txt" },
  "permissions": { "network": false, "read": ["package", "instance-inputs"], "write": ["instance-output"] },
  "ai": { "entry": "guide.json", "guide": "guide.json", "authoring": { "tool": "codex", "client": "codex" } },
  "integrity": "integrity.json"
}
```

这是字段示例，不是完整工程；作者来源、画幅、时长、profile 和引用要改为实际值，引用文件必须存在。参数 schema 顶层为 `object`，用 `additionalProperties: false` 和真实约束界定输入。预设与可选 `variants` 都通过实际 schema；多语言指南不机械沿用中文命令。

`motion.lock.json` 记录依赖与实际测试环境，`asset-manifest.json` 记录资源用途、来源、许可和是否随包。凭据、`.env`、私钥、`motiongit.key.json`、个人绝对路径、缓存、日志、虚拟环境和依赖安装目录不进入作者包；也不加入会被宿主自动加载的 `AGENTS.md`、`CLAUDE.md`、`.cursorrules` 等配置。

```sh
node scripts/motion.mjs scan TEMPLATE_DIR
node scripts/motion.mjs pack TEMPLATE_DIR OUTPUT.motion
node scripts/motion.mjs inspect OUTPUT.motion
```

命令从当前公开 skill 目录调用，项目和输出路径含空格时加引号。`pack` 生成 `integrity.json`，之后修改文件须重新打包；相同输入重复打包核对字节摘要。`inspect` 使用随工具版本冻结的静态规则，官网仍按当前规则重新检查；两者成功都不能替代实际制作验收。

## 6. 作为新用户复用后再交付

在干净实例仅提供待发布包、独立的新文案及必要原素材，按包内公开入口完成方案、参数检查、真实预览和带所需声音的成片。不要提供作者调好的实例、旧方案或测试答案；不依赖作者机器的隐藏文件、全局安装和缓存。

`html-canvas/1` 作者优先实现 `window.renderFrame(整数帧, 参数)`；现有 `window.seek(秒, 参数)` 可由 rc.14 及以后随包工具兼容。按[HTML/Canvas 制作说明](html-canvas.md)从真实个人下载包实测；声明该 profile 不再意味着必须另写 Python/Node 适配器。其它 profile 仍须提供实际运行合同与适配器，不能只用清单中的名称宣称可执行。

验证默认值、替换内容、容量边界、支持语言／画幅、路径和时长。按[动画应用与成片核验](motion-coverage.md)把源动效映射到新内容，检查每个过渡的运动中段并记录未用原因。原动画重放、全源覆盖、新内容复用与实际第三方助手测试分别记录；一套代表模板的通过不代表所有模板或所有助手通过。没有实际运行的环境写未验证。

对最终编码分别记录完整解码、音轨／时长检查、代表画面检查、连续观看和试听。只做波形或抽帧时不要声称完整看听。导出失败保留可恢复的工程与中间结果，修订另存，不删除旧结果重跑。

交付作者 `.motion`、版本与 SHA-256、可改内容、实际预览、制作和打包来源、许可及验证范围。先按用户授权提交到 [官网发布](https://motiongit.com/publish)，网站继续校验和审核；未获发布授权时只交付可审阅的包。官网个人下载包由平台封装下载者自己的凭据和签名，不能把个人下载副本作为作者源重新上传。
