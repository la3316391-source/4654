---
name: fusion-replicate
description: 黑盒/灰盒复刻软件、网页、桌面端、API 或小程序的完整工作流：资产与界面采集、DOM/JS/PCAP 逆向、数据结构与接口还原、技术栈选择、逐步实现、差异测试、打包部署。适用于界面复刻、产品克隆、协议兼容层和遗留系统替代。
---

# 产品与界面复刻工作流

复刻不等于“照着截图写一个页面”。目标是把可观察行为拆成规格，再用可验证的实现逼近：**核心流程可用 → 数据模型/接口兼容 → 视觉与交互一致 → 边界/异常覆盖**。

## 1. 定义复刻等级

| 等级 | 含义 | 验收 |
| --- | --- | --- |
| L1 视觉 | 布局、配色、字体、组件状态 | 截图对比，主要视口误差在可接受范围 |
| L2 交互 | 导航、表单、弹窗、快捷键、状态流 | Playwright 场景测试通过 |
| L3 数据/API | 请求格式、响应结构、分页、错误码 | 契约测试 + 夹具回放 |
| L4 业务 | 权限、计费、配额、导入导出、并发 | 端到端测试与差异矩阵 |
| L5 兼容 | 文件格式、插件、SDK、更新/迁移 | 原数据可导入，回滚可恢复 |

先和用户/任务确认目标等级，把不可能一次做全的部分拆阶段。默认先交付 L1–L3 的可运行纵切，再补 L4–L5。

## 2. 观测与采集

### Web/桌面 UI

```bash
# 页面结构、资源、路由、请求
npx playwright codegen http://TARGET
# 打开录制 HAR 的浏览器会话；或使用 DevTools Network → Export HAR
# 提取 JS 中的接口和资源
grep -oE "(/api/|/v[0-9]/|graphql|websocket)[A-Za-z0-9_/?=&.-]*" app.js | sort -u
```

采集内容：

- 截图：桌面/移动/暗色/关键状态；使用固定视口（如 1440×900、390×844）。
- DOM：主要页面 outerHTML、CSS 变量、设计 token、字体、图标来源（SVG/iconfont）。
- 资源：JS/CSS/图片/字体，记录版本/哈希；不要只保存压缩后的 bundle，必要时格式化或 sourcemap 还原。
- 交互：登录、搜索、筛选、翻页、表单校验、弹窗、拖拽、键盘快捷键、空态/加载态/错误态。
- 网络：HAR/PCAP；记录方法、URL、头、请求体、响应、状态码、时序、WebSocket 帧。
- 存储：localStorage/sessionStorage/IndexedDB/Cookies；确认哪些是认证、哪些是缓存。
- 平台差异：桌面 / 移动 / PWA / Electron / 小程序；小程序用开发者工具或真机抓包查看 `wx.request` 与本地包。

### 静态文件/安装包/协议

- Electron：`npx asar extract app.asar app`，检查 `package.json`、preload、main、renderer。
- APK/IPA：`apktool d`、`jadx`、`strings`、Frida 观察 WebView 与原生 bridge。
- 桌面 C/S：抓包 + 进程/注册表/文件观察；用 `fusion-reverse-engineering` 定位协议结构。
- 浏览器插件：解包扩展，查看 manifest、background worker、content script、存储。

## 3. 把观察变成规格

创建 `spec/`：

```text
spec/
  routes.md            # 页面/路由/权限
  components.md        # 组件树、状态、设计 token
  api.yaml             # OpenAPI 风格的接口契约（从 HAR 整理）
  data-model.md        # 实体、字段、约束、分页/排序
  workflows.md         # 登录、下单、导出、导入等状态流
  fixtures/            # 脱敏后的请求/响应样本
  differences.md       # 与原目标的已知差异/取舍
```

接口契约模板：

```yaml
paths:
  /api/items:
    get:
      params: [page, pageSize, q, sort]
      responses:
        200:
          schema:
            items: [{ id: string, name: string, status: enum }]
            total: integer
            page: integer
```

从 HAR 自动生成初稿：mitmproxy2swagger、har-to-openapi、Postman Import；之后手工去除无关字段、补齐错误分支和鉴权。

## 4. 技术栈与工程脚手架

按可维护性和交付平台选择：

- Web：Next.js/Vite + React 或 Vue + TypeScript；CSS/Tailwind/组件库；用设计 token 而不是散落像素。
- 桌面：Electron/Tauri；保留原程序的启动参数、文件关联和本地存储路径。
- 后端：按流量模型选择 Node（Fastify/Express/Nest）、Python（FastAPI）、Go、Java；优先复用现有数据库/协议。
- 小程序/移动：保留原平台的页面结构和接口约定，先做 Web 原型验证。

脚手架必须包含：路由、状态管理、错误边界、请求封装（重试/超时/取消）、mock 数据夹具、基础测试、环境变量模板、Docker/本地启动命令、迁移/回滚说明。

## 5. 复刻实现顺序

1. **登录与会话**：Cookie/JWT/OAuth/Session；CSRF；token 刷新；退出。
2. **主工作流**：以真实样本驱动（查询 → 列表 → 详情 → 编辑 → 保存 → 删除）。
3. **关键状态**：加载中、空、错误、无权限、离线、超时、冲突、删除确认。
4. **数据契约**：字段名、类型、可选性、默认值、时间格式、分页/排序、错误码对齐。
5. **视觉细节**：像素间距、圆角、阴影、字重、图标、hover/focus/disabled、暗色模式、响应式断点。
6. **深水区**：文件上传/导出、剪贴板、快捷键、拖拽排序、虚拟列表、富文本、打印/PDF。
7. **兼容层**：旧数据导入、文件格式、URL scheme、插件/脚本；不能兼容时提供转换器。

实现时每完成一个流程就加 Playwright 测试，而不是最后补测试。

## 6. 差异与验收

```json
// tests/baseline.js（Playwright 伪代码）
test('login and list', async ({ page }) => {
  await page.goto(BASE_URL + '/login');
  await page.getByLabel('Email').fill('demo@example.test');
  await page.getByLabel('Password').fill('demo-pass');
  await page.getByRole('button', { name: /sign in/i }).click();
  await expect(page).toHaveURL(/dashboard/);
  await expect(page.getByRole('row')).toHaveCount(3);
});
```

对照矩阵：

| 维度 | 检查 | 工具 |
| --- | --- | --- |
| 布局/样式 | 1440×900、390×844、暗色模式 | Playwright screenshot + 像素/感知 diff |
| 交互 | 登录、搜索、分页、表单、弹窗 | Playwright 场景测试 |
| API | 同一请求的状态码、JSON、耗时 | HAR 回放 / 契约测试 / 自定义 diff |
| 数据 | 导入导出、分页排序、边界值 | 夹具 + 数据库断言 |
| 异常 | 断网、超时、500、无权限、重复提交 | mock server / 代理故障注入 |
| 兼容 | 旧配置/旧文件/旧 URL | 迁移测试脚本 |

差异优先级：阻断流程 > 数据错误 > 交互错误 > 视觉细节。记录 `known-differences.md`，不要把差异藏在“后续优化”。

## 7. 打包与交付

- 本地运行：`README.md` + 一条启动命令；Node 版本、依赖安装、环境变量模板。
- 浏览器：`npm run build` 后静态部署或打包；确认路由 fallback 与静态资源路径。
- 桌面：Electron/Tauri 打包，测试安装/卸载/升级；保留未签名版本的运行说明。
- 容器：`Dockerfile` + `compose.yaml`，健康检查；不要打包本地 secret。
- 交付目录：
  ```text
  work/<case>/
    spec/
    app/
    tests/
    fixtures/
    evidence/
    report.md
  ```

报告写明：复刻范围与等级、原目标信息/版本、采集方法、接口契约、当前差异、测试命令与结果、后续路线。需要深度逆向原程序内部实现时，加载 `fusion-reverse-engineering`；需要抓包/解密时加载 `fusion-packet-capture`；需要 UI 自动化时加载随包 `browser-automation`。
