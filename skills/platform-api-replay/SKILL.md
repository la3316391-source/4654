---
name: "platform-api-replay"
description: "抓取并复用第三方网站（1688/美团/拼多多等）的私有接口。当要\"拿平台数据但没有官方 API、接口有签名/风控、抓包拿不到\"时使用。产出：接口卡（抓法+重放法+PASS 证据）。"
title: "平台接口抓取与重放"
category: "other"
---
# 平台接口抓取与重放

**一句话：不要在页面外伪造请求；在页面里点一次，把请求原样重放。**

## 0. 结论先行（4/4 实测得出）

| 平台 | 接口 | 签名位置 | 打法 |
|---|---|---|---|
| 1688 | `mtop.1688.trading.dataline.service` | 网关 `h5api.m.1688.com`，`sign+token(t)` 由页面 `lib.mtop` 生成 | 页面内调 `window.lib.mtop.request` |
| 1688 | 商品详情 `skuInfoMap` | 无（内联 script） | 直接抓页面 HTML/脚本正则 |
| 美团 | `POST /api/support/customer/comment/r/list` | **`mtgsig` 在 query**（不在 header） | Network 域抓一次真请求 → 同页 fetch 重放 |
| 拼多多 | `POST /proxy/api/api/aristotle/order_list_v4` | body 里 `anti_content`（一次性） | 钩 fetch+XHR 抓一次 → 立即同页重放 |

**共同规律：裸 HTTP 直连必被风控（1688 报 `RGV587` 滑块，美团报 `code:1 请重新登录`）。必须让"页面自己"发请求。**

## 1. 抓（三种手，按可靠性排序）

1. **CDP `Network` 域**（最可靠，能抓子帧）：`Network.enable` → `Page.navigate` → 收 `Network.requestWillBeSent`，过滤 `postData` 含关键字的
2. **页面内 hook `fetch` + `XMLHttpRequest`**（能拿到 JS 处理后的 body）：`Page.addScriptToEvaluateOnNewDocument` 注入钩子，把最后一次请求存 `window.__last`
3. **读页面文本**（无接口时）：递归 `shadowRoot` 拿 `textContent`

**注意**：只 hook `fetch` 会漏掉 XHR（拼多多就是 XHR），必须两个都钩。

## 2. 还原（看清四件事）

| 看什么 | 为什么 |
|---|---|
| URL + query 全部参数（含 `mtgsig`、`t`、`sign`、`appKey`） | 少一个就 400 |
| body 编码（form vs json）与每个字段 | `type=json` vs `dataType=jsonp` 差一个字就报错 |
| 签名在 query 还是在 header | 美团放错位置 → 报"请重新登录" |
| 响应结构层数 | 1688 是 `data.data.result` 字符串 → `JSON.parse` → `.data.data` |

## 3. 重放（两条路）

**路 A：接口调用（1688 mtop）**
```js
window.lib.mtop.request(
  { api: 'mtop.xxx', v: '1.0', type: 'POST', dataType: 'json', data: {...} },
  (r) => resolve(r), (e) => reject(e)
)
```
`type` 必须是 HTTP 方法，写 `json` 报 `UNEXCEPT_REQUEST`。

**路 B：原样重放（美团/拼多多）**
抓住真实请求的 url/body → 在**同一个页面上下文**里 `fetch` 一次 → 通常 200。
- 美团：`mtgsig` 在 query，重放时连 query 一起带
- 拼多多：`anti_content` 一次性，**抓完立刻放**，隔久了会判篡改

## 4. 稳定性（3 次全过才算 PASS）

- 每条接口连续跑 3 次，都成功才记 PASS
- 失败的记 FAIL + blocker（贴原始错误码）
- 结果写进 `interfaces.json`：`{id, ok, count, blocker, evidence}`

## 5. 安全红线

- 不打印/不落盘 token、cookie 值、手机号（截断或打码）
- 不真支付、不改平台数据
- 抓包产物只存"结构"，不存完整 header

## 6. 排错对照表

| 现象 | 根因 | 修法 |
|---|---|---|
| `FAIL_SYS_API_NOT_FOUNDED` | api 名写错 | 从真实请求里抄，别猜 |
| `RGV587` / 滑块 | 裸 HTTP | 改页面内调用 |
| `code:1 请重新登录` | 签名放错位置 / 会话失效 | 检查 `mtgsig` 在 query；确认页面登录态 |
| `UNEXCEPT_REQUEST` | `type` 不是 HTTP 方法 | 改 `POST`/`GET` |
| `anti_content` 校验失败 | 签名过期/复用 | 每次重放前重新加载页面拿新签名 |
| 钩子抓不到 | 页面用 XHR | 同时钩 XHR |
| 响应解析报错 | 多层嵌套字符串 | 逐层 `JSON.parse` |

## 7. 现有资产（可直接复用）

- `sop/card-ali-orders.mjs`（1688 订单，mtop）
- `sop/card-ali-sku.mjs`（1688 规格）
- `sop/card-mt-reviews.mjs`（美团评价，Network 抓+重放）
- `sop/card-pdd-orders.mjs`（拼多多订单，双钩子+重放）
- `sop/verify-all.mjs`（一键 4/4）
- `sop/remote.py`（SSH+CDP 远程跑）

## 8. 反模式

- 用 Python `requests` 直接打接口（必被拦）
- 自己实现 `mtgsig`/`anti_content` 算法（平台一天一改，维护必死）
- 抓包后把 cookie 写进代码
- 只测一次就说"通了"
