# F01 Web 接口清单 v1（第一阶段）

2026-12-19 · 主审：DeepSeek Flash（代主审）· 状态：**F01 实现基线**（接口内容未改）；2026-12-20 F02/F03 外部回包未到，主审按本文件兜底完成报告与静态前端，F04 独立验收待做，第一阶段未签发。

适用形态：**本机浏览器**（`http://127.0.0.1:<port>/`），输出 **HTML**。第一阶段只做选桩、单次验算输入、结果页、可打印 HTML 报告与 JSON 下载；不做 N–M 曲线、批量、历史、账号或云端。计算范围仍是 G5 限制签发的 23G409 PHC 首期图集复现版，不是工程设计许可。

示例响应用实际适配层生成，见 [`examples/`](examples/)：`meta.json`、`catalog_excerpt.json`、`select_ambiguous.json`、`check_pass.json`、`check_missing_gates.json`、`check_fail.json`、`check_out_of_domain.json`、`check_ambiguous.json`。

## 1. 启动与职责

- 项目根目录运行 `python -B -m foundation.web [--port 8765] [--inputs PATH] [--no-browser]`；只监听 `127.0.0.1`，默认端口 8765，`--port 0` 由系统选端口并打印实际地址。启动后自动打开浏览器（`--no-browser` 关闭）。端口占用或桩库装载失败：终端报错，退出码 2。
- 仅标准库，无 Node 构建、无 CDN、无外部网络请求。
- 分层：`core → main.service / atlas_catalog.select_pile → foundation.web 适配层 → 浏览器`。**前端和 HTML 报告只显示 `view` 里的冻结文本，不重新计算、不重新舍入、不改变 status/conclusion。**
- 现有命令行入口与 `report.py` 原有输出不变；Web 只新增展示与请求适配。

## 2. HTTP 路由

| 方法 | 路径 | 输入 | 成功响应 |
|---|---|---|---|
| GET | `/` | 无 | `200 text/html`：静态应用外壳 `static/index.html` |
| GET | `/static/<name>` | 文件名（只允许 `static/` 下直接文件） | `200`：`app.css`、`app.js` 等；不得路径穿越 |
| GET | `/api/meta` | 无 | `200 application/json`：范围、枚举、图例，见 §3 |
| GET | `/api/catalog` | 无 | `200 application/json`：全部有效桩键及显示字段，见 §4 |
| POST | `/api/select` | `{"query": "PHC400AB95"}` | `200`：选桩结果，见 §5 |
| POST | `/api/check` | 验算请求，见 §6 | `200`：`snapshot` + 原始 `result` + `view`，见 §7 |
| POST | `/api/report.html` | 与 `/api/check` **完全相同**的请求体 | `200 text/html; charset=utf-8`：可打印的独立 HTML 报告 |

- 方法不对：`405`，JSON 错误包 `METHOD_NOT_ALLOWED`；未知 `/api/*`：`404` `NOT_FOUND`。
- 请求体必须是 UTF-8 JSON，`Content-Length` 必填；超过 64 KiB → `413 BODY_TOO_LARGE`。JSON 中的 `NaN`、`Infinity` 一律非法（`400 INVALID_JSON`）。
- 错误包统一为：
  ```json
  {"error": {"code": "INVALID_REQUEST", "message": "options.process 须为 hammer、side_press 或 top_press 之一", "fields": ["options.process"]}}
  ```
  `code` 取值：`INVALID_REQUEST`(400)、`INVALID_JSON`(400)、`BODY_TOO_LARGE`(413)、`NOT_FOUND`(404)、`METHOD_NOT_ALLOWED`(405)、`REPORT_RENDERER_MISSING`(503，仅 F02 未安装时)、`INTERNAL_ERROR`(500)。
- **关键区分**：请求格式不合法（缺 `options.process`、类型错误、非有限数、未知字段等）才返回 `400`。请求格式合法但业务结果不是 OK（如 `AMBIGUOUS`、`INVALID_INPUT`、`UNVERIFIED`、`OUT_OF_DOMAIN`）属于正常结果，HTTP 仍为 `200`，由 `result`/`view` 呈现，不得吞成 500 或伪装成 PASS。

## 3. `GET /api/meta`

返回 `schema`、`app`、`method`（`PHC-23G409-R1`）、`scope`、`limitations[]`、`inputs_label`、`total_keys`(69)、`rejected_keys`、`processes[{value,label}]`、`environments[]`（二a/二b/三类/三a/三b/中腐蚀/强腐蚀；与 core 的 `_CRACK_LEVEL` 键一致）、`section_regions[{value,label}]`（仅 `pile_body`）、`moment_bases[{value,label}]`（仅 `first_order_untreated`）、`eta_note`、`legend[]`。

前端用 `/api/meta` 的枚举和限制文本，不自行写死；`environments` 是可接受值清单，环境类别是自由文本（可用 datalist），不在清单内的值仍可提交，由 service 返回未验。

## 4. `GET /api/catalog`

```json
{"schema":"phc-web-v1","total":69,"rejected":0,"piles":[
  {"key":"PHC400AB95/7x10.7","pile_type":"PHC400AB95","pile_line":"…",
   "pile":{"key":"PHC400AB95/7x10.7","series":"PHC","kind":"AB","d_mm":400,"t_mm":95,
           "dp_mm":308,"bars":7,"diam_mm":"10.7","bar_area_mm2":90,"as_mm2":0}}
]}
```
`pile` 字段来自 `report.pile_fields`（只读，不推导）；`pile_line` 来自 `report.pile_line`。第一阶段列表只列有效键，`rejected` 为被拒绝键数量。

## 5. `POST /api/select`

请求：`{"query": "<非空字符串>"}`；`query` 缺失/非字符串/未知字段 → `400`，`fields` 指出 `query`。

响应：`schema`、`query`、`status`、`key`、`pile_type`、`variant`、`pile`(对象或 null)、`pile_line`、`candidates[{key,pile,pile_line}]`、`reason`。`status` 原样来自 `atlas_catalog.select_pile`：

- 完整键且存在 → `OK`，`pile` 非空，`candidates=[]`；
- 仅桩型（如 `PHC400AB95`）→ `AMBIGUOUS`，`pile=null`，`candidates` 为同桩型全部配筋键（两项并列，**不默认选第一项**）；
- 未知/非法 → `INVALID_INPUT`，`reason` 说明。

## 6. `POST /api/check` 请求

```json
{
  "key": "PHC400AB95/7x10.7",
  "options": {
    "process": "hammer",
    "environment": "二b",
    "section_region": "pile_body",
    "needs_buckling": false,
    "eta": 1.0,
    "eta_source": "示例",
    "moment_basis": "first_order_untreated"
  },
  "design": {"n_kn": 800, "m_knm": 100},
  "standard": {"n_kn": -300, "m_knm": 60},
  "quasi_permanent": null
}
```

| 字段 | 规则 |
|---|---|
| `key` | 必填非空字符串；完整配筋键或桩型。桩型会得到 `AMBIGUOUS` 结果（200），不自动选桩。 |
| `options.process` | 必填，`hammer` / `side_press` / `top_press` 之一。 |
| `options.environment` | 字符串或 null；缺省为 null，**不得由前端补默认值**；可为任意字符串，支持清单见 `/api/meta`。 |
| `options.section_region` | 字符串或 null；第一阶段只接受 `pile_body`，其他值提交后由 service 判 UNVERIFIED。 |
| `options.needs_buckling` | JSON 布尔或 null；缺省 null。不得用字符串 `"false"` 或 0/1 代替。 |
| `options.eta` | 有限 JSON 数值或 null；首期只接受 `1.0`，其他值由 service 判 UNVERIFIED。布尔不是数值。 |
| `options.eta_source` | 字符串或 null；空白字符串由 service 判缺项。 |
| `options.moment_basis` | 字符串或 null；首期只接受 `first_order_untreated`。 |
| `design` / `standard` / `quasi_permanent` | 可省略或 null（=未提供）；若为对象必须**同时**含有限数值 `n_kn`、`m_knm`，单位 kN、kN·m，轴力压正拉负。空输入框转 null，不能转 0。 |

- 顶层允许键仅 `key`、`options`、`design`、`standard`、`quasi_permanent`；`options` 允许键仅上表 7 个。**出现未知字段 → 400**（防拼写错误静默生效）。`mode` 不接受客户端传入，由适配层固定 `atlas`。
- 数值必须是 JSON number（非 bool、非字符串、有限）；类型或未知字段错误 → `400 INVALID_REQUEST`，`fields` 用 `options.eta`、`design.m_knm` 这类路径。
- **门限条件不做请求级拒绝**：缺 `section_region`/`needs_buckling`/`eta`/`eta_source`/`moment_basis` 或缺设计/标准组合，都是合法请求，由 `service.check_load` 返回 `UNDETERMINED` 与 `missing`，页面必须原样显示。缺省值一律为 null，不替用户填“一阶/η=1/不计压屈”。
- 服务调用：`service.check_load(inputs_path, key, CalculationOptions(process=..., mode="atlas", ...), design=LoadCase(...), standard=..., quasi_permanent=...)`。

## 7. `POST /api/check` 响应

顶层：`schema`（`phc-web-v1`）、`snapshot`（本次提交的回显：`key`、`options`（含 `mode:"atlas"` 与 7 个选项，缺省为 null）、`design`/`standard`/`quasi_permanent`（对象或 null））、`result`（`service.check_load` 返回的**原始字典，不改字段**）、`view`（展示模型，见 §8）。

### 7.1 `view`（`schema = phc-web-view-v1`）

| 字段 | 说明 |
|---|---|
| `schema` | `phc-web-view-v1` |
| `title`、`notice` | 报告标题与范围声明（固定文本，来自适配层） |
| `meta` | `{method, generated_at(ISO 带时区), inputs_label, schema}` |
| `snapshot` | `{key, pile_line, pile(对象或 null), options[{name,label,value,text}], loads[{name,label,present,n_kn,m_knm,text}]}`。`options` 固定 7 行；`loads` 固定 design/standard/quasi_permanent 三行；未提供时 `present=false`、数值 null、`text="未提供"` |
| `verdict` | `{status, conclusion, tone, headline, detail}`；`tone` ∈ `pass`/`fail`/`undetermined`。`status=OK + conclusion=PASS` → pass；`OK + FAIL` → fail；其余（含 OK+UNDETERMINED、status≠OK）→ undetermined。**颜色/图标必须同时带文字** |
| `sections` | `[{id,title,checks:[{id,title,status,clause,reason,details:[{name,text}]}]}]`。按 `result.checks` 的 `category` 分组：`bearing`→「一、承载力（设计组合）」，`serviceability`→「二、抗裂（标准组合）」；其他类别→「其他检查（…）」；`checks=[]`（如 AMBIGUOUS）→ `sections=[]`。`details` 是 `name`+已格式化 `text`（如 `{"name":"capacity_m_knm","text":"142.335 kN·m"}`），只来自 `report.detail_value_text` |
| `diagnostics` | `[{id,title,rows:[{name,text}]}]`；诊断量单独区块，**不参与 PASS/FAIL** |
| `missing` | `[{field,label}]`；`label` 为中文名（如 `standard`→标准组合、`quasi_permanent`→准永久组合） |
| `warnings` | `[{code,text}]`；至少含 `ATLAS_ONLY`、`G4_LIMITED_CANDIDATE`、`NOT_DESIGN_APPROVAL` |
| `candidates` | `[{key,pile_line}]`；仅 AMBIGUOUS 结果非空（同桩型全部候选） |
| `legend` | 状态说明 4 条（`report.LEGEND`） |

`view.verdict` 只是展示；**判定以 `result.status` 和 `result.conclusion` 为准**。示例 `check_missing_gates.json` 中 `status=OK` 而 `conclusion=UNDETERMINED`，页面必须同时显示两者，不得把 `status=OK` 写成“通过”。

## 8. `/api/report.html` 与导出

- 请求体与 `/api/check` 相同；服务端调用同一 `check_payload` 后把 `view` 交给 `report_html.render_report_html(view)`，返回完整独立 HTML 文档（`<!DOCTYPE html>`、`<html lang="zh-CN">`、UTF-8）。F02 交付该纯函数：`render_report_html(view: Mapping[str, Any]) -> str`，只依赖标准库，**不重新计算、不重新舍入**，所有动态文本 HTML 转义，无脚本、无外部资源、带打印 CSS。
- 前端“下载 JSON”由浏览器对最近一次 `/api/check` 响应做 Blob 下载；“打印/下载 HTML 报告”用同一请求体 POST `/api/report.html`，新标签页打开供打印，或 Blob 下载 `.html`。第一阶段服务端不写任何用户指定路径，不提供覆盖选项。
- 文件名建议：`phc-check-<桩键安全化>-<YYYYMMDD-HHMMSS>.html` / `.json`。

## 9. 静态前端契约（F03）

`foundation/web/static/` 下交付 `index.html`、`app.css`、`app.js`（可加无外部依赖的本地资源）。`/` 返回 `index.html`；页面通过 `/static/app.css`、`/static/app.js` 引用。要求：

1. 首屏加载 `/api/meta` 与 `/api/catalog`；始终显示 `scope` 与 `limitations`；**不预选** process、环境、门限、荷载或桩键。
2. 选桩：按桩键/桩型搜索、按 `pile.series/kind/d_mm/t_mm` 筛选。仅桩型时调用 `/api/select`，把 `AMBIGUOUS` 的全部 `candidates` 并列显示，用户点击完整键后才进入验算表单；`OK` 才带入该键；`INVALID_INPUT` 显示 `reason`。不得把 `AMBIGUOUS` 当失败或默认选第一项。
3. 验算表单字段与 §6 一一对应。`environment` 用 `<input list>` + `/api/meta.environments`；`section_region`、`moment_basis` 下拉首项为空；`needs_buckling` 为空/否/是（null/false/true）；`eta` 数字框无默认值；`eta_source` 文本框。三组荷载各有 N、M 两框，空→null；只填一个或非有限/非数字：前端就地报错，不发送。提交期间禁用按钮，显示“验算中…”。单位与符号（N 压正拉负 kN；M kN·m）常显。
4. 结果：直接渲染 `view`（verdict、snapshot、sections、diagnostics、missing、warnings、candidates、legend）。`verdict.tone` 同时用颜色和文字/图标；UNDETERMINED/FAIL/未执行不得套用 PASS 样式；缺失与警告不得折叠隐藏；诊断量单独标注“不参与 PASS/FAIL”；显示 `result.status`、`result.conclusion`、`view.meta.method/generated_at`。
5. 结果页提供“返回修改”（保留已填内容）、“打印 / 下载 HTML 报告”、“下载 JSON”。导出内容必须与本次 `snapshot` 一致。
6. 错误：`fetch` 非 2xx 时显示 `error.message`（及 `fields`），不得静默；网络失败有可见提示。
7. 无框架、无 CDN、无内联事件处理器；用户/服务文本用 `textContent` 写入，禁止把未转义字符串拼进 `innerHTML`；支持键盘操作与 360～1440 px 宽度。

## 10. 验收反例（必须全部成立）

| # | 反例 | 期望 |
|---|---|---|
| A1 | 首屏不选工艺直接点验算 | 有可见提示，不发出 `/api/check`；不得用 hammer 等默认值 |
| A2 | 选桩搜索 `PHC400AB95` | `AMBIGUOUS`，并列 `7x10.7` 与 `10x9.0` 两项，未自动选中；点击其一才进入表单且 `key` 为完整键 |
| A3 | 只填 `process=hammer, environment=二b` + design/standard，其余门限空 | 200；`conclusion=UNDETERMINED`；missing 含 `section_region/needs_buckling/eta/eta_source/moment_basis`；`status=OK` 照显；页面不是 PASS 样式 |
| A4 | 不填标准组合 | `UNDETERMINED`，missing 含标准组合，`service_standard` 为 UNVERIFIED，不显示 PASS |
| A5 | `environment=二a` 不填准永久组合 | `UNDETERMINED`，missing 含准永久组合，另两项 Q06 检查为 UNVERIFIED |
| A6 | `environment=三类` + 例值（`check_fail.json`） | `conclusion=FAIL`，`service_bending=FAIL`，页面红色 FAIL 且非 PASS |
| A7 | `top_press`, design N=2500 M=0 | `design_bearing=OUT_OF_DOMAIN`，`conclusion=UNDETERMINED`，`design_pure_compression=PASS` 单列 |
| A8 | `/api/check` 用桩型 `PHC400AB95` | `status=AMBIGUOUS`，`conclusion=UNDETERMINED`，`view.candidates` 两项，`sections=[]` |
| A9 | 输入 `eta="1.0"`、`needs_buckling="false"`、`eta=true`、缺 `options.process`、未知字段、荷载缺 M、NaN/Infinity | 400 `INVALID_REQUEST`/`INVALID_JSON`，带 `fields`；不得进入计算或当成 0 |
| A10 | 载荷框填 `abc`/`NaN`/`Infinity`/只填 N | 前端拦截并提示，不发送；不把空当 0 |
| A11 | `eta_source` 或 `key`/reason 文本含 `<img src=x onerror=...>`、`<script>`、`&`、引号 | 页面与 HTML 报告都按纯文本显示（HTML 源中已转义），不执行脚本 |
| A12 | 缺省 `section_region`/`needs_buckling`/`eta`/`eta_source`/`moment_basis` 的 API 响应 | `snapshot.options` 对应值为 null，`view.snapshot.options[].text="未提供"`；无任何隐式默认 |
| A13 | `GET /api/check`、`POST /api/meta`、未知 `/api/x`、`GET /static/../web/api.py`、超大请求体 | 405/405/404/404/413，错误包有 `code`；不泄露文件或堆栈 |
| A14 | 打开 `/api/report.html` 得到的 HTML 与页面同一请求 | 标题、结论、missing、warnings、所有检查状态与数值和 `view` 一致；无脚本/外部资源；打印预览 A4 不截断表格 |
| A15 | 断网后使用 | 页面、CSS、JS、报告全部本机资源，无外部请求 |

## 11. 文件与责任

2026-12-20 状态：F02/F03 原计划外发、外部回包未到，正式目录下的报告与静态前端已由主审兜底实现；若外部再交付，按本表独立复核。F04 尚未交付。以下责任归属为原派单与现状说明，不改变接口契约。

| 路径 | 责任 |
|---|---|
| `foundation/web/{__init__,__main__,api,viewmodel,server}.py`、`foundation/test/test_web_api.py`、`foundation/test/test_web_integration.py` | F01 主审 |
| `foundation/web/report_html.py`、`foundation/test/test_web_report_html.py` | 原 F02 外发；外部回包未到，主审兜底实现（可独立复核） |
| `foundation/web/static/{index.html,app.css,app.js}` | 原 F03 外发；外部回包未到，主审兜底实现（可独立复核） |
| `foundation/test/test_web_acceptance.py`、`foundation/协作/使用说明-Web.md` | F04 外发（尚未交付；主审复核） |

接口变更只由主审改本文件并重跑 `test_web_api.py`；外部任务不得改 `core/`、`main/`、本清单或已冻结示例的期望值。外部回包只写 `foundation/incoming/<任务号>/`，不改正式目录、不切分支、不提交、不推送。
