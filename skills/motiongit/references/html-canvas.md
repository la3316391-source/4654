# HTML/Canvas 个人包的制作入口

适用于验签后的 `runtime.profile: "html-canvas/1"`、入口为 `.html` 的模板。随包工具从 **1.0.0-rc.14** 起内置此渲染路线。按 `start` 返回的 `consumerExecution.htmlCanvas` 或 `assistantGuide.execution.htmlCanvas` 操作；不把 HTML 文件交给 Node 执行，也不要求作者临时补一个 Python 入口。

## 按新内容制作

先读取真实 `guide.json` 和参数 schema，了解可改的文案、主色与容量。形状、语言、画幅和时长只按该模板声明的能力处理。新文案写入实例内的 `inputs.json`，不要用演示原文冒充替换通过。

以下 `node assistant/motion.mjs` 指从个人包中提取并按固定官网元数据校验过的随包工具。`original.motion` 保留原个人包，`INSTANCE` 使用新的绝对路径；路径含空格时加引号。

```sh
node assistant/motion.mjs start original.motion
node assistant/motion.mjs run original.motion doctor
node assistant/motion.mjs new original.motion "INSTANCE"
node assistant/motion.mjs read original.motion params.schema.json
```

`doctor` 如实返回浏览器、FFmpeg、ffprobe 的可用状态。优先使用已安装的独立 Chromium headless shell；Windows 也可使用现有 Chrome/Edge，通过独立临时配置运行。`CHROME_PATH` 可明确指定现有浏览器。仅缺少浏览器时执行随包 `run original.motion setup`；FFmpeg/ffprobe 使用当前系统的普通安装方式准备。已有计划和内容工作可以继续，不能把缺依赖说成模板已成功渲染。

按实际 schema 写好 `INSTANCE/inputs.json` 后：

```sh
node assistant/motion.mjs run original.motion --instance "INSTANCE" check-params --inputs inputs.json
node assistant/motion.mjs run original.motion --instance "INSTANCE" plan --inputs inputs.json --out plan-v1.json
node assistant/motion.mjs run original.motion --instance "INSTANCE" prepare --plan plan-v1.json --out checks-v1
node assistant/motion.mjs run original.motion --instance "INSTANCE" preview --plan plan-v1.json --out preview-v1 --time 4
```

`--time` 是秒，须在本片时长内；未指定时选择片中时点。计划保存原输入、解析后的参数与来源摘要；修改文案后创建新计划，不手改已有计划绕过校验。输入超长、错误颜色、未知字段会在渲染前拒绝。预览输出 PNG 和检查记录；`prepare` 另检查起点、中间、末帧和独立 seek 的一致性。

## 配乐与完整导出

先按个人包的 `music-prepare` 合同把匹配的授权配乐放入实例，再把返回文件接到导出：

```sh
node assistant/motion.mjs run original.motion --instance "INSTANCE" render --plan plan-v1.json --out video-v1.mp4 --music music-v1/background.wav
```

仅在用户要求无配乐／静音，或明确标注诊断、权限限制时省略 `--music`。模板“本身没有音轨”不等于用户要求静音。配乐须足够长；工具不擅自循环任意短曲。原生 Web Audio、HTML 音视频及其声音需要另一个有明确音轨合同的适配器，本路线遇到它们会报告限制，不静默丢声。

输出全部在实例内并使用新文件／目录；不覆盖前一版。导出逐帧计算，核对编码后尺寸、帧数、时长和音轨，并写 `video-v1.mp4.json`。静态检查、重复帧验证和完整解码不能替代实际画面审核与试听，检查范围分别记录。

按[动画应用与成片核验](motion-coverage.md)清点实际动画阶段。固定模板须把完整聚合、形变、转场、拖尾、扫光、背景／镜头运动及淡出带入本期导出，仅核对已提供的效果。`prepare` 的起中末采样和单次 `preview` 都是静态图，不代表已经验证运动过程；对每个实际过渡用不同 `--time` 与新的 `--out` 目录检查起点、中段和终点，再核对完整 MP4 中的对应区间。记录未用效果和具体原因，交付可播放的循环预览或阶段重播入口。

## 作者与规范边界

新模板优先提供 `window.renderFrame(integerFrame, inputs)`；旧模板的 `window.seek(seconds, inputs)` 可兼容，时间由整数帧按 `frame × fps.den / fps.num` 换算。帧结果应与先前播放顺序无关，随机效果固定种子，字体与图片就绪后再绘制。

当前内置实现支持 `network: false`、包内资源、固定时长、偶数宽高不超过 4096 像素、1–120fps，最多 600 秒／36000 帧。它不代表所有 DOM、Canvas 或原生引擎都自动兼容；其它 profile 按其实际适配器处理。只声明实际验证的平台与语言。发布前必须从真实个人下载包用独立新内容完成预览与导出，不能只检查作者工程或旧样片。

旧工具返回 `RUNTIME_UNSUPPORTED` 时，核对它是否早于 rc.14，并说明实际工具缺口；当前官网重新下载的个人包会提供更新后的入口。保留旧包与已有实例，不手工修改签名包内的工具。
