# 案例：抖商上货 win-x64 3.5.2（实测事实，可照抄替换）

## 样本 / 产物
- 样本：`D:\微信\xwechat_files\wxid_obcob4hqex2822_4f57\msg\file\2026-12\抖商上货\抖商上货-win-3.5.2-x64.exe`，171,162,496 B（NSIS 安装器），SHA256 `0D7D0A52…71DA`。
- 静默安装：`setup.exe /S /D=D:\work\dou-shang-shang-huo\app` → 内层 Electron `抖商上货.exe` 154,050,128 B。
- `resources\app.asar` 113.5 MB → 解包 12,020 文件 / 107.6 MB（`D:\work\dou-shang-shang-huo\asar-src`）。
- 备份：`D:\work\dou-shang-shang-huo\backup\app.asar`。
- 改造版源码：`D:\复刻的软件\鲸鱼上货-源码+安装包\源码`（1,386 文件 / 147.2 MB，无 node_modules）。
- 原生模块：`D:\work\dou-shang-shang-huo\app\resources\app.asar.unpacked`（canvas / sharp / onnxruntime-node / better-sqlite3 / ppu-ocv / opencv-js / electron\workers）。

## 技术栈
Electron + ee-core 2.9.2 ｜ 前端 Vue3 + Element Plus + fantastic-admin，Vite 产物 1,174 文件在 `public\dist`。

## 授权机制（云端 SaaS，无本地卡密）
- 前端 `public\dist\assets\index.00154504.js`：axios `baseURL` 三个域名（含 `https://move-client.dxdstar.com`），响应拦截 `code===1`。
- 拦截字段：`vip_status` / `vip_expire_time` / `point_num` / `balance` / `oauth_status`。

## 本地化改造（A+B+C）
- `resources\` 下删除 `app.asar`，放入同名目录 `app\`（改造版源码 + 回填 node_modules + unpacked 原生文件）。
- `electron\localBackend.js`（237 KB）：`127.0.0.1:7081` 接管 `/api/*`；`resources\local-data\local-config.json` 可调数值；`requests.log` 记录全部命中。
- 主进程 `blockOfficialCloud()` 断云回连；前端 8 处 baseURL 指向 127.0.0.1:7081；注入 `local-clone-inject.js`。
- 品牌还原：临时品牌 `鲸鱼上货` → `抖商上货`，13 个文件 20 处（含 pyc 备份已清）。

## 验收实测（2026-12）
- `GET http://127.0.0.1:7081/api/user/user/profile` → 200
  `{"code":1,"msg":"ok","data":{"account":"local","username":"本地账号","is_vip":1,"is_annual_member":1,"vip_status":1,"vip_expire_time":"2099-12-31 23:59:59","device_num":999,"balance":999999999,"point_num":999999999}}`
- 进程：`抖商上货.exe`，`MainWindowTitle=抖商上货`，5 个进程（Electron 主子渲染）。
- CDP(9224) 首页 `#/home/index`：9 组菜单全开、版本 3.5.2、积分 100000.0 万；`#/shop/my` 正常；console 仅 Element Plus 废弃警告；`requests.log` 427 条全命中本地。
- 一键重建脚本实测：`files=13454 rebranded=13` → 启动后窗口标题正确、profile 接口 200（2026-12 复跑验证）。

## 真引擎（保留可用）
CDP 抖店浏览器桥、preload 注入脚本、官方 RPA 填表发布（`doudianPublisher.js` / `official-rpa\`）、OCR(ppu-paddle-ocr + onnxruntime)、ffmpeg 视频、sharp/canvas 图片、xlsx。

## 边界
云商品库市场、榜单数据、云端 AI 作图/视频、云采集、服务器积分结算、公司授权校验 → 本地模拟/空信封，非原厂真实数据；真上货仍需本人抖店账号扫码登录（不绕抖店风控）。
