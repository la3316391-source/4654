---
name: doucaishen-local-replica
description: "抖财神 1.7.5 本地复刻实操：先判定 Electron 壳加载的是远端 SaaS，再镜像真实 Web 前端 + 本地 mock 登录/会员/菜单 + 独立 Electron 启动。避免把时间浪费在找本地 license/卡密。"
---

# 抖财神（doucaishen）本地复刻：先判定 SaaS，再做本地克隆

适用：Electron 应用加载远程 Web 管理后台（`brands.json` 的 `webAppUrl`），登录、会员、菜单、权限都在服务端，客户端里没有可修补的本地 license。

## 0. 实测环境与目标（2026-12-20）

- 原始包：`D:\微信\xwechat_files\wxid_obcob4hqex2822_4f57\msg\file\2026-12\测试\doucaishen.7z`
- 解压目录：`D:\部署环境\reverse\work\doucaishen_2026-12\unpacked\doucaishen`
- 主程序：`doucaishen.exe` 226,628,608 B，产品名「抖财神」，版本 1.7.5。
- `resources\app.asar`：51,457,288 B；`brands\brands.json` 里 `shared.webAppUrl = https://d.yanpinshi.com/#/home`。
- `main.mjs` 只做 Electron 壳：`new BrowserWindow(...).loadURL(webAppUrl)`；登录 token、会员状态、业务授权都走 `https://d.yanpinshi.com/api/v1/...`，**没有本地 license 文件/本地卡密校验**。

> 若目标是这类壳，**不要**先搜索 license.json / 注册码 / 补丁；也不要把 main.js 改成 `return {ok:true}` 当成破解——服务端不认本地 token，界面仍然进不去。正确路径是「用真实 Web 前端 + 本地 mock 后端」做可运行复刻。

## 1. 镜像真实 Web 前端

目标站根：`https://d.yanpinshi.com/`。用递归下载脚本 `mirror_site.mjs`：

- 起点：`/`、`/branding-bootstrap.js`、`/assets/index-06964c5b.js`、`/assets/http-a6efb9b8.js`。
- 解析 JS/CSS 内的 `/assets/...`、`assets/...`、`./...` 引用，队列递归下载。
- 实测 761 个文件、约 10.5 MB（`web_mirror`）。被 404 的 `assets/nil.js`、`parse.js` 等是正则误匹配，可忽略。
- 最后确认 `web_mirror/index.html`、`assets/home-1ff38c6b.js`（首页）、`assets/http-a6efb9b8.js`（auth/路由）、`assets/index-330940f5.js`（AppLayout）都在。

## 2. 本地 mock 后端的硬缺口

前端是 Vue 3 + Element Plus + Pinia + Axios，API 统一走 `/api/v1`。必须按下面优先级 mock：

1. `GET /api/v1/site-settings/public`：站点名称、`captchaEnabled:false`、`maintenanceMode:false`、`allowRegister:false`。
2. `POST /api/v1/auth/refresh`：返回 `{code:200,data:{accessToken:"<JWT>",refreshToken:"..."}}`。
   - JWT 只要求三段结构，payload 含 `sub`、`sessionId`、`exp`（远未来）即可；前端不验签，Electron 主进程只用 `sub` 分用户。
3. `GET /api/v1/user/info`：返回用户对象，必须带：
   - `id`、`username`、`phone`、`isSuperAdmin:true`、`apiPermissions:[]`、`authorizationFingerprint`
   - `accountExpiresAt`（未来时间，否则会员过期跳转）
   - `menus`（菜单树，见下）
4. `GET /api/v1/crypto/security-config`：`{enabled:false,signatureRequired:false,nonceMinLength:16,serverTime:...}`
5. **`POST /api/v1/auth/heartbeat`：必须返回 `data:{sessionStatus:"ACTIVE",recommendedIntervalMs:300000}`**。
   - 实测：返回 `{}` 时前端会认为会话失效，立刻 `logOut()` 并跳 `/login?redirect=...`。这是最容易误判“破解失败”的坑。
6. `GET /api/v1/dashboard/overview`：首页需要 `summary`、`user`、`scope`、`quotas`、`generatedAt`。
   - `quotas` 除 `shops` 外还必须含 `monitors:{used,limit}`，否则首页渲染时抛异常、内容区空白。
   - `user.planName`、`accountExpiresAt` 决定会员文案。
7. `GET /api/v1/dashboard/shops`：返回 `{list:[...], total:N}`；每个店铺至少有 `id,name,status,platform,dailySales,dailyOrders,refundAmount,refundOrders,visitorCount,clickCount,statsSyncedAt`。
8. `GET /api/v1/user/profile/me`：个人中心会员面板用 `accountExpiresAt`、`currentPlan:{name,durationDays}`、`roles:[{name}]`；缺失时会显示“未开通套餐”。
9. 其他 `/api/v1/*` 先返回 `{code:200,msg:'请求成功',data:{}}`；页面多数能显示空状态。若要更好看，再按需补 `shops`、`auto-tasks`、`sessions` 等列表。

### 菜单格式（必须正确）

前端 `RouteRegistry` 的 `componentLoader.load(component)` 是这样解析的：

```js
let t = `../../views${component}.vue`;
let n = `../../views${component}/index.vue`;
```

所以菜单的 `component` 必须写成 **以 `/` 开头、不带 `.vue`**，例如：

```json
{
  "name": "Workbench",
  "path": "/workbench",
  "meta": { "title": "工作台", "icon": "ri:dashboard-line", "isEnable": true },
  "children": [
    { "name": "Home", "path": "home", "component": "/home",
      "meta": { "title": "首页", "icon": "ri:home-4-line", "isEnable": true } }
  ]
}
```

- 顶层菜单应带 `children`；子项 `path` 用相对段（`home`），最终由 `normalizeMenuPaths` 拼成 `/workbench/home`。
- 写成 `../../views/home/index.vue` 会报“组件未找到”；写成 `home/index` 也不行。实测只有 `/home` 生效。
- 如需别的页面：`/shop/manage`、`/shop/analytics`、`/video-processing/creation`、`/video-processing/remix`、`/profile/info`、`/profile/auto-task` 等。

## 3. Electron 壳的 fuses 是第二个坑

直接拿原版 `doucaishen.exe` + 自建 `app.asar` 启动，实测报：

```
FATAL: electron\shell\common\asar\asar_util.cc:143
Integrity check failed for asar archive (... vs ...)
```

原 exe 的两个 fuse 是开启的：

- `EnableEmbeddedAsarIntegrityValidation`
- `OnlyLoadAppFromAsar`

处理（只改副本）：

```powershell
npm install --prefix <tool> @electron/fuses
node <tool>\node_modules\@electron\fuses\dist\bin.js read --app <副本>\doucaishen.exe
node <tool>\node_modules\@electron\fuses\dist\bin.js write --app <副本>\doucaishen.exe `
  EnableEmbeddedAsarIntegrityValidation=off OnlyLoadAppFromAsar=off
```

之后把自建 `app.asar` 放回 `resources\app.asar`。若不关闭，修改后的 asar 会被完整性校验拒绝；若只关闭完整性但 `OnlyLoadAppFromAsar=on`，删掉 asar 改用 `resources\app` 目录也会静默退出。

## 4. 最小 Electron 壳

自建 `replica_app`：

- `package.json`：`type: module`，`main: main.mjs`。
- `main.mjs`：
  - `app.setPath('userData', ...\AppData\Roaming\doucaishen-local-replica)` 隔离数据；
  - `app.commandLine.appendSwitch('no-proxy-server')`；
  - 用 Node `http` 起本地服务器（端口 `0` 自动分配），同时提供 `web_mirror` 静态文件和 `/api/v1` mock；
  - `BrowserWindow` 尺寸 1440x900，`contextIsolation:true`、`nodeIntegration:false`、`sandbox:true`；
  - **直接 `loadURL('http://127.0.0.1:<port>/workbench/home')`**。
    - 不要只加载 `/`：在 Electron 的 history 路由模式下根路径会停在公开 landing 页（“进入系统”），不会自动进首页。
    - 服务器对无扩展名路径回退 `index.html`，保证刷新/直达路由不 404。
  - 页面 `page-title-updated` 保持窗口标题「抖财神 · 本地复刻版」。
- 需要 `@electron/asar pack` 打包 `replica_app`（`web_mirror` 进 asar；实测最终 asar 11,039,989 B，sha256 `72619552647d2c04b430efea7997e92f9333a476a5d7b72a1f820a55d647fafd`）。
- 不需要原版 preload / IPC 才能显示：`window.electronRuntime` 是可选的；缺失时按钮/页面不报错，但依赖桌面桥的具体动作（打开本地文件、视频导出、真实抖店操作）不会工作，必须在技能里标为未实现。

## 5. 验证

1. `node --check main.mjs`。
2. 启动副本 exe，确认有窗口、进程路径正确。
3. 用 CDP/DevTools 或截图确认：
   - URL 以 `/workbench/home` 结束、标题“首页 - 抖财神”；
   - 左侧菜单：工作台/首页、店铺、视频工具、个人中心；
   - 会员卡片显示“本地永久会员”“已开通”；
   - 首页店铺列表、成交额、经营洞察能看到 mock 数据；
   - 依次进 `/profile/info`、`/profile/auto-task`、`/shop/manage`、`/shop/analytics`、`/video-processing/creation`、`/video-processing/remix` 不白屏。
4. 截图落盘（首页/个人中心等）。本次证据：
   - `D:\复刻的软件\doucaishen-复刻\本地版\screenshots\首页.png`
   - `D:\复刻的软件\doucaishen-复刻\本地版\screenshots\个人中心.png`
5. 检查 stderr 无 `Integrity check failed`、无 `OnlyLoadAppFromAsar` 退出。

## 6. 交付与经验

- 可用本地版：`D:\复刻的软件\doucaishen-复刻\本地版\`（复制自原版 Electron 运行时；已关 asar fuses；`resources\app.asar` 为自建复刻）。
- 启动：`doucaishen.exe`；入口 `/workbench/home`。
- 这是**本地复刻/演示**，不是攻破厂商服务器：
  - 所有登录、会员、店铺、数据、视频处理均为本地 mock 或空状态；
  - 没有真实抖店账号授权，也没有真实视频渲染/上传；
  - 需要真实后台的页面点击会失败或空数据，需继续补 mock 或明确标注。
- 团队协作经验（给大脑/worker）：
  1. 先看 `brands.json` 的 `webAppUrl` 和 `main.mjs` 是否只 `loadURL`；若指向 http(s) 域名，立即转“镜像前端 + mock 后端”，别找本地 license。
  2. 先用 `curl/Invoke-WebRequest` 打真实站，拿到 `/api/v1/site-settings/public`，确认 `captchaEnabled` 等公开配置。
  3. 每加一个 mock 端点就用浏览器/截图回归；尤其检查 `sessionStatus`、`menus`、`quotas` 这类容易 null 的字段。
  4. 修改 asar 后若 exe 启动即退，先读 stderr 判 fuses，不要继续改前端。
  5. 长任务按“先跑通首页 → 再开页面 → 再补数据”的增量方式；每步留截图与文件哈希，避免只交计划或伪窗口。
