# 工作台接口与执行状态

先定位客户交付包。以下路径相对交付包根目录。默认服务地址 `http://127.0.0.1:8765`，客户换端口后同步替换。

## 调用方式

读取全部状态。

```powershell
py -3.12 "工作台/agent_client.py" state
```

把下述 JSON 写成请求文件，随后调用。JSON文件用 UTF-8 保存。每次读取实时返回，不能猜 lease 或覆盖 SQLite。

```powershell
py -3.12 "工作台/agent_client.py" call "请求.json"
```

HTTP形式是 `GET /api/state` 和 `POST /api/action`，后者 Content-Type 为 application/json。错误返回400，当前事务整体回滚。数据结构见 server.py，以下示例中的值在使用时替换为客户真实值。

## 整理、规则、确认

导入。

```json
{"op":"import","path":"D:/商品资料/商品表.csv","shop":"我的服饰店"}
```

规则。`overrides` 为稀疏更新，没有传入的锁定价格保留；值为 null 表示解除对应锁定。markup_pct=30 表示成本加价30%，shipping是每件加收金额。exclude_regions存客户确认的配送文字，需要浏览器适配映射到真实模板。purchase_limit=0 表示不设限制。

```json
{"op":"rules","shop":"我的服饰店","markup_pct":30,"shipping":8,"minimum_price":49,"title_prefix":"【秋冬新款】","title_limit":60,"delivery_days":2,"purchase_limit":2,"exclude_regions":"按已确认运费模板","note":"客户原话","overrides":{"HX-1029-BLACK-M":129}}
```

state.previews 包含 payload、hash、issues。每个 payload 有 shop、product_id、title、variants、settings。每个 variant 有 sku、color、size、cost、stock、image、price、price_source。检查所有 issues 后由客户在工作台确认。客户已在会话确认精确的商品范围和预览时，AI也可调用下述接口。

```json
{"op":"approve","keys":["我的服饰店::HX-1029"]}
```

相同任务重复确认不会生成第二条。确认后的 payload 与 hash 固定。待执行商品改规则会转回 draft，需要重新确认。已执行商品的旧快照不随新规则改变。

## 执行

state.tasks 是按任务ID索引的对象。领取实际 queued 任务。

```json
{"op":"task","action":"claim","id":"我的服饰店::HX-1029"}
```

返回 task.lease 是该次执行的随机令牌，有效15分钟。记录它，在后续check和submitted中使用。多个工作者同时领取同一任务，只有一个能成功。

每个主要步骤检查暂停并续期。

```json
{"op":"task","action":"check","id":"我的服饰店::HX-1029","lease":"使用claim返回值","step":"已填写规格，正在核对价格"}
```

check失败就停止后续提交。全局暂停可以在页面上操作，也可调用。

```json
{"op":"pause","paused":true}
```

恢复领取使用 paused=false。恢复领取不代表跳过后台核对。

实际提交成功并观察到后台结果后记录。

```json
{"op":"task","action":"submitted","id":"我的服饰店::HX-1029","lease":"使用claim返回值","url":"实际后台链接或商品编号","evidence":"实际观察时间、页面标题、提示或本机截图路径"}
```

接口接收已发出的提交结果，即使这时客户刚点击暂停也需如实记账。平台弹窗不能仅凭点击就认定成功。需要证据关联同店、同商品、同次提交。

## 回读核对

重新读取真实后台详情，构造 observed。不要拿预览值代替回读值。

```json
{
  "op":"task","action":"verify","id":"我的服饰店::HX-1029",
  "evidence":"真实回读记录或截图路径",
  "observed":{
    "title":"【秋冬新款】客户商品标题",
    "status":"review",
    "image_count":1,
    "variants":[{"sku":"HX-1029-BLACK-M","color":"黑色","size":"M","price":129,"stock":10}],
    "settings":{"exclude_regions":"按已确认运费模板","delivery_days":2,"purchase_limit":2}
  }
}
```

状态按实际语义规范为 live（已上架）、review（审核中）、draft（草稿）。地区和发货模板要保存真实可追溯的映射后再规范化回读。当前核对比较标题、SKU集合、各SKU的价格/库存/颜色/尺码、图片数量和settings。默认图片数量为不同实际图片路径的数量。平台重编码、增添图片、裁剪或转换规则需要同步扩展预览与核对，不应忽略差异直接填入期望数量。图片内容是否正确也由浏览器核对，不能仅靠数量。

一致则任务变成 verified，差异转成 attention。verified表示字段核对一致，仍要分别报告observed.status。

## 失败与恢复

不确定是否已提交时。

```json
{"op":"task","action":"attention","id":"我的服饰店::HX-1029","reason":"实际失败原因和最后观察到的步骤"}
```

找到已提交商品后恢复回读。

```json
{"op":"task","action":"reconcile","id":"我的服饰店::HX-1029","result":"found","url":"真实链接或商品编号","evidence":"检索范围、时间和找到该商品的依据"}
```

确认本次商品不在后台后才恢复队列。

```json
{"op":"task","action":"reconcile","id":"我的服饰店::HX-1029","result":"absent","evidence":"在正确店铺核对草稿、审核和出售列表的实际结果"}
```

只查出售中列表不足以排除草稿或审核中的商品。结果含糊时继续保留attention。

## 进度和报告

state.events 为时间序列，state.tasks 为真实任务。界面定时读取状态，主视图每2.5秒更新。导出地址为 `/api/report.csv`。

后续扩展更多平台字段时，修改 payload、预览、填写和 observed 核对四处，并验证老数据兼容。批量并发先隔离浏览器上下文和店铺身份。现有服务使用SQLite事务保存状态，客户端不得直接写数据库。
