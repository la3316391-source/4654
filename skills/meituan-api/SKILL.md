---
name: "meituan-api"
description: "美团闪购/外卖 接口与数据模型全套（316 条接口、上架链路、SKU 字段、评分口径、订单状态机、排序因子研究）。当需要抓美团数据、做商品上架、算店铺评分、或排查美团接口报错时使用。"
title: "美团接口与数据模型"
category: "other"
---
# 美团接口与数据模型

## 什么时候用我

- 要抓美团的订单 / 商品 / 评价 / 经营数据
- 要做"一键上架"（新建或编辑商品）
- 要解释店铺评分为什么掉了
- 要判断某个美团接口为什么 403 / 415 / 返回 null

## 三条铁律（血泪换来的，别重犯）

1. **mtgsig 在 query，不在 header**。放 header 会返回 `code:1 请重新登录`。
2. **不要伪造请求**。页面内 `fetch` 自己拼参数一律 403（openresty WAF 校验指纹+cookie 全集）。**必须抓页面真实请求 → 同页原样重放 → 只换 body 字段**。
3. **GET 参数在 URL，POST 分两种**：`form-urlencoded`（retail/* 老接口）和 `application/json`（uniapi/* 新接口），别混。

## 快速定位

| 想干的事 | 去看 | 关键接口 |
|---|---|---|
| 抓订单/商品/评价 | `references/merchant-contract.md` | `/api/support/customer/comment/r/list`、`/gw/api/unified/r/order/list/interval` |
| 做商品上架 | `references/publish.md` | `/reuse/sc/product/uniapi/product/uniSaveOrUpdate` |
| 解释评分 | `references/data-model.md` §10 | `/api/support/customer/commentSummary` |
| 看订单状态 | `references/data-model.md` §8 | 28 个 `order_*_count` |
| 顾客端搜索 | `references/customer-api.md` | `/openh5/search/globalpage` |
| 排序机制 | `references/ranking.md` | `log_field.table_trace_info` |
| 全部接口 | `data/merchant-endpoints.json`（475 条，实测重扫）<br>`data/endpoints.json`（232 条，旧版） | — |

## 上架四步（最常用）

```
1. listCategoryByParentId      → 选类目，拿 categoryId
2. getCateAttrRequiredByProductInfo → 拿该类目必填属性
3. 组装 uniProductVo           → name/pics/categoryAttr/saleAttr/skus/minPrice/totalStock
4. uniPreValidate → uniSaveOrUpdate → sellStatus=1 上架
```

**SKU 三个坑**：price 单位是**分**；`availableTime` 是 **JSON 字符串**；顶层 `minPrice/totalStock` 是**派生字段**必须重算。

## 数据模型的硬事实

- 订单状态 **28 个计数器**（12 主流程 + 7 售后 + 4 赔付 + 退款）
- 增量同步：`dateAndSeq` 游标 + `intervalSec`；退款轮询 **480 秒**
- 评分：五维（口味/质量/包装/配送/综合）+ `levelRate [0,25,50,70,90,100]` → 较差/一般/良好/优秀/极好
- 官方待办：`/api/uni/todo/pc/home` → `todoId/todoName/totalCount/jumpUrl`
- 财务：接口存在但**需财务权限**，裸调 `{"msg":"非法请求参数","code":1}`

## 排序机制的结论（别被忽悠）

- 平台明写排序输入：`star_score / delivery_time / distance / min_total / delivery_fee`（在 `table_trace_info`）
- 132 样本实测：**R² 仅 0.21**，可观测因子只解释两成
- **八成排名差异来自不可观测因子**（点击率/转化/画像/运力）
- 谁声称能拿到精确权重，都是骗子

## 环境

- 三台机：本机（指挥）、笔记本 `192.168.1.5`（zk/Zk2026abc12345，有 1688+美团登录态）、台式 `192.168.1.117`（zkssh/同密码，有美团商家登录态）
- 台式 Edge CDP：`9223`；笔记本：`9222`（需 `schtasks /Run /TN ZkEdgeUI` 拉起，Session 2 才可见）
- 抓包套路：CDP `Network.enable` → `Page.reload` → `Network.getResponseBody`

## 脚本（已实测）

- `scripts/scan-endpoints.mjs` —— 扫前端 bundle 提取接口（实测：30 个 bundle / 12.6MB → **475 条**）
- `scripts/capture-bodies.mjs` —— 抓响应体（含 page fetch 方式）
- `scripts/replay.mjs` —— 抓真请求后同页重放（**唯一能过 WAF 的方式**）

## 三份速查（2026-11-25 新增）

- `references/美团接口目录.md` —— 480 条接口按 12 类分组，含参数分类（动态/业务/无 body）
- `references/美团错误码字典.md` —— HTTP/业务/mtop 三层错误码 + 5 条真实踩坑
- `references/美团订单状态机.md` —— 28 个计数器、售后/取消/退款、增量同步协议、1688 状态映射
