---
name: zxxk-paper
description: 抓取学科网（zxxk.com）试卷 Word 页（/soft/<id>.html，Word 版试卷，含原卷版/解析版）：过 alicfw 与 acw_sc__v2 两层 JS 反爬、复现 xkw-sign 接口签名、取预览页图片与完整文字、还原被吞掉的公式，再输出可读版 HTML / 书面公式版 / 手写版式 / 标准格式 Word（docx，Word 原生公式）。用于「把这个 zxxk 链接的试卷爬下来」「学科网试卷下载」「zxxk 页面抓取」「把试卷做成完整 word」「试卷整理成手写版」。
---

# 学科网（zxxk.com）试卷 Word 页抓取与交付

## 1. 适用对象

本技能针对**学科网试卷的 Word 资源页**：

- 链接形如 `https://www.zxxk.com/soft/<id>.html`（或 `m.zxxk.com` 同路径）
- 页面标题含「试卷 / 试题」；`GET /api/v5/document/info/<id>` 返回 `fileType` 为 `word` 或 `compress`（压缩包内是 word）
- `preview.result[].type == "word"`，通常两个文件：**原卷版**、**解析版**
- 用户要的就是把这个「试卷 Word 页」里的试卷完整抓下来，做成可读文件或完整 Word

不是这类页面（课件、视频、图片版 PDF 等）不要套用：图片版只有 OCR 文字，做不出原样的 Word 试卷。

组卷网（zujuan.xkw.com）的试卷页另见第 16 节。

## 2. 快速开始（一条命令抓原始数据）

```bash
python3 scripts/zxxk_fetch.py "https://www.zxxk.com/soft/<id>.html" out_dir
```

它会：过两层 JS 挑战 → 拿 signInfo → 调 info / preview / text / html-preview-content →
对 `paperMoreVersion` 里的其他版本再调 text 和 preview → 下载预览图。
产出：`page.html`、`info.json`、`preview.json`、`text.json`、`html_preview.json`、
`text_<其他版本>.json`、`preview_<其他版本>.json`、`images/<fileId>_<页码>.svg|jpg`、`manifest.json`。

然后按第 8 节还原内容、第 9 节补图、第 11 节出 Word、第 12 节验收。

## 3. 环境与依赖

- `node`：跑 `scripts/solve.js`（alicfw）、`scripts/waf_run.js`（acw_sc__v2）
- `python3` + `openssl`：`scripts/signer.py` 做 AES-128-CBC 解密
- `pandoc`：`build_docx.py` 生成 docx（`apt-get install -y pandoc`）
- `python-docx`：`style_docx.py` 套版式（`pip install python-docx`）
- 可选：`fonttools`、`brotli`、`pillow`（手写版式）；`libreoffice-writer` + `libreoffice-math`（渲染校验 Word）

## 4. 反爬与签名（原理）

- 直接请求先返回 **alicfw JS 挑战页**（隐藏 input `parm_0`/`parm_1` + 混淆脚本，算 cookie 后 reload）
- 过了之后是 **acw_sc__v2 JS 挑战页**（`textarea#renderData` 里 `arg1`，混淆脚本算 cookie）
- 再之后才是 Nuxt SSR 页面，状态在 `window.__NUXT__`（documentId、fileId、images、pageCount、previewCount、payInfo）
- 接口在 `https://m.zxxk.com`，必须带 **xkw-sign** 请求头
- `www.zxxk.com` 对部分网络会返回 405 安全拦截：改用 `m.zxxk.com` 入口（同内容，过 acw_sc__v2 后调签名接口）

签名算法：`data_str` = GET 参数按 `key|value` 排序后用 `||` 连接（如 `documentId|56373386||fullPreview|true`）；
`xkw-sign = appId + '-' + ts + '-' + md5(appId+'&'+ts+'&'+data_str+'&'+secret明文)`；
secret 用 AES-128-CBC（ZeroPadding）解密，aesKeys 下标由 appId 算出（`scripts/signer.py` 已实现）。
`GET /api/v1/sign/new-app` 不用签名，必须最先调（其它接口的签名要用它的 appId / secret）。

## 5. 接口 → 文件类型对照（先看类型，再选接口）

先调 `GET /api/v5/document/info/<id>` 看 `fileType` 与 `paperMoreVersion`，再调 `GET /api/v3/document/preview` 看每个文件的 `type`：

| 文件类型（`fileType` / `result[].type`） | 说明 | 用哪个接口取什么 |
| --- | --- | --- |
| `word` / `compress` | 试卷 Word 版（压缩包内是 word，通常「原卷版 + 解析版」两个文件） | ① 预览页图：`GET /api/v3/document/preview?documentId=<id>&fullPreview=true` → `result[].images[]`（SVG，按页签名）② 完整文字：`GET /api/v4/document/text/<id>?stageId=<stageId>` → `txtContent`（题目+答案解析，公式位置空白）③ 前几页 HTML：`GET /api/v3/document/html-preview-content?documentId=<id>`（公式是 base64 图片） |
| `pdf`（图片版） | 图片版试卷 | ① 预览页 JPG：同一个 preview 接口，`result[].images[]` 是 jpg ② OCR 文字：同一个 `text` 接口（带公式文本，有误差） |
| 视频 / 音频 | 非试卷，本技能不处理 | `GET /api/v3/document/online-play-preview`、`/api/v3/document/video/preview` |
| 任意 | 文档信息 / 价格 / 其他版本 / stageId | `GET /api/v5/document/info/<id>?withPayInfo=true&withInTimePrice=true&withIdentity=true` → `fileType`、`stageId`、`payInfo`、`paperMoreVersion.groups[].versions[].documentId` |
| 任意 | 下载原文件 | `GET /api/v4/document/download` → 匿名 401（需登录/购买，不绕过） |

`preview.result[]` 每项有 `fileId`、`fileName`（原卷版/解析版）、`type`（word/pdf）、`pageCount`、`previewCount`、`images`（只有前 `previewCount` 页有签名 URL）。
其他版本：`paperMoreVersion.groups[].versions[]` 里 `isCurrent=false` 的 documentId，对它同样调 preview / text / info。

接口速查（均带 `Referer: https://m.zxxk.com/soft/<id>.html`、`X-Requested-With`、`xkw-sign`）：

- `GET /api/v1/sign/new-app` → `{appId, aesKeys[], secret, expire}`（不用签名）
- `GET /api/v3/document/preview?documentId=&fullPreview=true` → 预览页 images（匿名只有 previewCount 张）
- `GET /api/v4/document/text/<id>?stageId=4` → 完整 txtContent（文字，公式缺失）
- `GET /api/v3/document/html-preview-content?documentId=` → 前几页 HTML（公式是 base64 图片）
- `GET /api/v5/document/info/<id>?withPayInfo=true&withInTimePrice=true&withIdentity=true` → 价格、payInfo、paperMoreVersion、stageId
- `GET /api/v4/document/download` → 匿名 401

预览图在 `cdn-preview.xkw.com/.../rbm/<fileId>/svg/<n>.svg?Expires=..&Signature=..`，签名按页不同，改页码无效。

## 6. 网络与请求频率（硬性要求）

- 用**中国大陆可直连 zxxk.com 的网络**（手机流量 / 国内宽带 / 国内机房直连）。**不要用国外 VPS 或海外代理节点**——国外 IP 访问学科网会 403 / 超时 / 弹滑块，抓不到还浪费请求。
- **串行请求，不要并发**：不要多线程/异步并发打同一接口，不要对同一 documentId 反复重抓；`zxxk_fetch.py` 默认每个请求间隔 1.5 秒（环境变量 `ZXXK_DELAY` 可调，别调太小）。
- 不要用代理池 / 换 IP 轮询；被 `sceneId` 滑块验证码拦住**不要停**：退避等待后重试（清 cookie 重走挑战），直到拿到页面。目标是拿到完整试卷，不是被拦一次就放弃。
- 一次任务只需：1 次页面、1 次 signInfo、1 次 info、1 次 preview、1 次 text、1 次 html-preview-content、每个其他版本各 2 次、每个预览图 1 次。别多打。

## 7. 页数与去重（必须核对）

- `preview.result[]` 每个文件都有 `pageCount`（总页数）和 `previewCount`（公开预览页数）；`images[]` 是已签名的预览页 URL。
- 下载后按 `fileId + 页码` 命名（页码从 URL 末尾 `/<n>.svg|jpg` 解析，如 `88725269_01.svg`），写入 `manifest.json`：
  `files[]`（pageCount / previewCount / fetched）、`pages[]`（fileId、page、file、bytes、sha256）、`duplicates[]`。
- **去重**：同一页被不同来源/版本拿到时按 sha256 去重，只保留一份，重复的记在 `duplicates` 里。
- 交付说明里写清楚：每个文件 拿到 X 页 / 共 Y 页（`fetched / pageCount`），未拿到的页属于付费下载部分。
- `python3 scripts/check_pages.py out/manifest.json`：每份文件页数是否齐全、页码是否连续不重、是否有重复内容。

## 8. 还原成「完整可读」内容（关键步骤）

1. 读 `text.json` 的 `txtContent`：这是全部题目 + 答案解析，但公式是空白。先看它是不是有原卷、解析两段。
2. 读 `html_preview.json`：前几页 HTML，`<img src="data:image/png;base64,...">` 就是公式图片，
   对照它可以把前几题的公式补上（也可以直接看 `images/` 里的预览页）。
3. 读其他版本（尤其「图片版」）的 `text_<id>.json`：OCR 文本里有公式，例如 `√3x-y-1=0`、`A_n^2=4C_{n-1}^{n-3}`；
   有 OCR 误差，要结合题意与数学自洽性核对（例：18 题定义 `S_{n+1}^k − S_n^k = λa_{n+1}^k`、
   19 题 `S_n = 64/[(n+1)²(n+3)²]`、`317/36 < 9`）。
4. 把三份对齐，**重写一份干净的源文本**（标记语法见下），逐题核对：题号 1..N 齐全、每题选项齐全、
   答案与解析齐全、表格齐全、公式齐全。这一步不能省 —— 只把 text 接口原样输出就是「不可读」。
5. 用第 11 节的脚本输出 Word / HTML / 手写版。

### 8.1 源文本标记语法（写 readable_src.txt 时用）

- `_{n+1}` 下标；`^{2}` 上标（可嵌套，如 `S_{n+1}^{k}`）
- `sqrt{3}`、`sqrt{a^{2}+b^{2}}` 根号（花括号可嵌套）
- `bar{A}` 上划线；`xbar` / `ybar` / `Abar` / `Bbar` 直接写均值
- `yhat` 帽子（回归值 ŷ）；`向量PA` 向量
- `a/b` 斜杠分式会被自动转成叠式分式（处理了 `|...|` 绝对值、括号、嵌套分式）
- `C(8,4)` 会被预转成组合数 `C_{8}^{4}`
- 标题 `# `、`## `；引用 `> `；表格 `| ... |`（每行首尾都要有 `|`，分隔行 `| --- |`）；分隔 `---`
- 加粗 `**1.**`
- 语文卷：`[[d]]…[[/d]]` 着重号、`[[u]]…[[/u]]` 下划线、`[[w]]…[[/w]]` 波浪线、`[[b]]…[[/b]]` 加粗

### 8.2 拆分原卷 / 解析

`txtContent` 是「原卷全文（无答案）+ 解析版全文（题目+【答案】+【解析】）」首尾相接。
`python3 scripts/split_text.py out/text.json` 会拆成 `原卷.txt` 和 `解析版.txt`（按第一个【答案】之前、与首行标题相同的最后一行切分）。
直接整段贴进 docx 会让原卷带答案 —— 必须拆。

### 8.3 没有图片版 OCR 文本时怎么还原公式

- 先看 `preview.json` 的 images：原卷前 2 页 + 解析前 3 页是 SVG/JPG 预览图，可直接读出前几题公式
- 看 `html_preview.json`：前几页 HTML 里的 `<img src="data:image/png;base64,...">` 就是公式图片
- 后面页没有图：只能靠 text 接口的题目文字 + 解析里的提示 + 数学自洽性反推，推出来的要在交付说明里注明「还原」
- 有些卷 `paperMoreVersion` 只有文字版两个版本、没有「图片版」，别假设一定有 OCR 文本

### 8.4 text 接口返回很短时（如只有 ~2000 字、没有【答案】）

先别下「只能抓前段」的结论，按顺序查：

1. `info.json` 的 `fileType` 和 `paperMoreVersion`：有没有别的版本（「文字版-含答案解析」）的 documentId，换它调 text
2. `preview.json` 里 `type` 是 `word` 还是 `pdf`、`pageCount` / `previewCount` 是多少
3. `html_preview_content` 有没有内容
4. text 调用的 `stageId` 是否用了 info 里的 `stageId`（不是写死 4）
5. 以上都试过仍短 → 在说明里写清缺哪几题/哪几页，不要编造

### 8.5 文字接口没图：用 html-preview-content 直接转 Word（保留原图）

- 文字接口把公式和配图都丢了；`html_preview_content` 返回的 HTML 里公式与配图都是 **base64 图片**，是前几页原卷的完整排版
- 用 `scripts/html_preview_docx.py out/html_preview.json 原卷_带图.docx`：去页眉页脚 div、去 ≤5px 的水印图、去「学科网（北京）股份有限公司」文本 → pandoc html→docx → `style_docx` 套版式
- **坑**：所有公式图的 `alt` 都是「学科网(www.zxxk.com)…」，**不能按 alt 过滤**，否则整页图全被删光；要按宽高过滤水印（≤5px）
- 前几页之外的题（如 59501527 的第 11–15 题）用 python-docx 追加 `text.json` 的原卷文字，再 `style_docx` 一次
- 实测 59501527：html 预览给第 1–10 题（15 张公式/配图），第 11–15 题在预览外只有文字；拼起来 4 页 Word
- **重大坑（页数不符，用户实测反馈）**：SVG 页脚「第1页/共8页」的 8 是 `pageCount`（原卷**总页数** 8 页），公开预览只有 `previewCount=3` 页（SVG 只有前 3 页）；而 `html-preview-content` 有时只给第 1 页正文（56510862 地理实测只有 1571 字、断在第 11 题材料中间「如图为“2020年我」）！
  把它直接转 docx 只有 3 页左右（还可能多一页只有页脚的空白页），**绝不是 8 页原卷**。
  正确交付：
  1. 完整原卷必须含全部题目（56510862 是 1–23 单选 + 二、非选择题 24–26，共 26 题）；原卷纯文本优先取 `text.json` 后半段纯原卷（或从解析版剥离【答案】…【点睛】段），用 `split_text.py` 拆分。
  2. html 预览 / SVG 里能拿到的图（如 56510862 前 11 题的 4 张图）按题组插入对应材料后。
  3. 页脚写「共 N 页」是 Word 重排后的实际页数，说明里同时写明「原卷文件共 8 页（公开预览 3 页），本 Word 为全部 26 题重排，共 X 页」；预览外题目原图未公开时要如实写缺哪几题的图，不要假装完整。地理地图类图不要凭空虚构（地图边界必须准确）。

## 9. 缺图补画（AI 补图）

**什么时候补**：预览页 / 其他版本没覆盖到的图（多在解析后半页），源文本里有「如图所示」「如图」「韦恩图」等字样但原图拿不到时。原图优先从 `html-preview-content` 的 base64、预览页 SVG 里取，取不到才补画。

**什么时候不补**：题目条件不足以唯一确定图形（纯装饰性示意图、需要原始标注的图）→ 不猜，在交付说明里写「缺图」。

**流程**

1. **找图位**：在 text / OCR 里搜「如图」「韦恩图」「示意图」，定位题号与解析段
2. **建模**：把题目条件翻成坐标 / 方程：圆（圆心+半径）、弦（中点+垂径定理）、椭圆（a、b、c）、切线（联立 Δ=0）、集合（互斥 → 两圆不交）
3. **画**：matplotlib（推荐）或手写 SVG；黑白线稿 + 浅灰/浅蓝阴影；中文字体 `Noto Sans CJK SC`（`/system/fonts/NotoSansCJK-Regular.ttc`），`axes.unicode_minus=False`
4. **核验（必须）**：用断言把几何条件算一遍，全过才用；参考 `scripts/verify_figs_example.py`
5. **插入**：`![](figs/fig8.png){width=6.2cm}`；`style_docx.py` 自动居中并按版心缩放
6. **注明**：交付说明里写清哪几张是 AI 按题意重画（不是原卷图）

**画图规范**

- 每个点、每条线都由条件算出，不能目测摆放
- 关键关系要标：直角标记（CM⊥AB）、等长标记（AM=MB、BM=MF）、轨迹虚线圆
- 标号不压线；坐标轴范围留白
- 只画题目需要的元素，不加装饰
- 颜色只用黑白 + 浅灰/浅蓝阴影（印刷友好）

**示例（56373386；`scripts/draw_figs_example.py` + `scripts/verify_figs_example.py`）**

| 图 | 条件 | 核验 |
| --- | --- | --- |
| 第 8 题解析图 | 圆 C(−3,−3) r=2；弦 AB，\|AB\|=2√2；M 为 AB 中点；P 轨迹圆 圆心 (3,3) r=2√2 | A/B 在圆 C 上、M 是中点、CM⊥AB、P 在轨迹圆、\|PM\|=3√2、\|PA+PB\|=6√2 |
| 第 9 题韦恩图 | A、B 互斥 | A∩B=∅ → A∪B̄=B̄，阴影为 Ω\B |
| 第 16 题(2) | 椭圆 x²/6+y²/3=1；F(−√3,0)、B(0,√3)、M 为 BF 中点；l∥BF 且与椭圆相切于 N | N 在椭圆上、联立 Δ=0、BF 斜率 1、△BFN 面积=3(√3−1)/2 |

**不要**：凭印象加线、改变题意、把补画图标成原图。

## 10. 标准试卷格式（学科网原卷 → Word，固定按这个来）

**页面**：A4 21×29.7cm；页边距 上 2.5 / 下 2.3 / 左右 1.9cm；页脚居中「第 X 页 / 共 N 页」（PAGE / NUMPAGES 域）。

**标题区（居中，宋体加粗 16pt / 三号）**，分三行：

1. 学校名（如「江苏省常州高级中学」）
2. 学年 + 学期 + 考试名 + 年级（如「2025~2026 学年第一学期期末质量检查高二年级」）
3. 学科 + 试卷（如「数学试卷」）

下面：命题/审卷/日期行（宋体 12pt 居中）；说明（宋体 10.5pt）。

**正文**：宋体 + 西文 Times New Roman，10.5pt（五号），1.5 倍行距，段前段后 0。

- 大题标题（一、选择题…）：10.5pt 加粗，左对齐
- 题号加粗（**1.**），题干紧随
- **数学卷解答题（四、解答题 / 简答题）**：题与题之间**空出一道题高度的空白**（`style_docx.py` 的 `_essay_gap()` 自动处理：按该题段落数/字数估算高度，插一个 lineRule=exact 的空白段；仅当标题含「数学」时生效）
- 选项：短选项一行 `A. … B. … C. … D. …`；长选项两行（A/B 一行、C/D 一行）
- 填空横线、答题空「（　　）」
- 表格：黑色细边框，表头居中
- 配图居中，**不要贴整页预览截图**
- 公式：Word 原生 OMML（`build_docx.py` 生成）

**解析版**：题目 +【答案】+【解析】+【分析】+【详解】顺序；**原卷 docx 不带答案与解析**。

**分页**：原卷最后一页与答案/解析第一页**不能在同一页** —— 「参考答案与解析」标题前分页（`style_docx.py` 的 `_answer_page_break()` 对标题含「参考答案 / 答案与解析 / 答案及解析」的段落设 `page_break_before`）。

**自动实现**：`build_docx.py` 生成后自动调用 `style_docx.py`（需要 `pip install python-docx`）：
页面/边距、宋体+Times、字号、1.5 倍行距、表格黑边、标题自动拆三行居中 16pt 加粗、
页脚 PAGE/NUMPAGES 页码；以及第 8.1 节的重着号/下划线/波浪线/加粗标记。
单独跑：`python3 scripts/style_docx.py 完整试卷.docx`。

依据（预览 SVG，`viewBox="0 0 793 1122"`，1px≈0.265mm）：正文 SimSun 14px≈10.5pt；标题 SimSun bold 21px≈16pt；
命题行 16px≈12pt；行距 31.2px≈1.5 倍；左右边距 72px≈1.9cm。

**源卷 HTML（html-preview-content）里的精确样式**（Word 转 HTML，照它做最准）：

- 正文段落：`margin:0; line-height:150%; font-size:10.5pt; text-align:justify`
- 说明、大题标题（一、选择题…）：`font-weight:bold`，10.5pt
- 标题三行：`font-size:16pt; font-weight:bold; text-align:center`（宋体）
- 选项：同一行内用制表位分隔（源卷 tab stop 约 121.8pt / 243.65pt …），短选项一行、长选项两行
- 表格：`border:0.75pt solid`（外框），`insideh/insidev:0.5pt`；单元格 `padding:3.75pt 5.62pt`，
  `vertical-align:middle`，文字 `text-align:center`，`line-height:150%`，字号 10.5pt，行高 ≥15.75pt
- 图片：源卷是 inline（`width/height` 以 px 计，96dpi → pt = px×0.75）；Word 里段落居中，宽度不超过版心（17.2cm），超了按比例缩

`style_docx.py` 已按上面这些实现：表格外框 0.75pt/内线 0.5pt/内边距 3.75pt·5.62pt/居中/垂直居中；
图片段落居中并按版心缩放；命题行居中 12pt 加粗、说明加粗、正文两端对齐；行距 1.5 倍。

## 11. 输出

- **Word（推荐主交付）**：`python3 scripts/build_docx.py readable_src.txt docx_input.md 完整试卷.docx`
  原理：标记 → `$...$` LaTeX 数学 → pandoc → docx（Word 原生 OMML 公式、表格、标题）→ `style_docx.py` 套版式。
  校验：`python3 -c "import zipfile; s=zipfile.ZipFile('完整试卷.docx').read('word/document.xml').decode(); print(s.count('<m:oMath'), s.count('<w:tbl>'))"`
  —— 有几百个 `<m:oMath>`、表格数对得上，说明公式和表格都在。
- **可读 HTML（书面公式）**：见第 13 节 CSS 方案（分式、SVG 根号）。
- **手写版式**：见第 13 节 Pillow 方案。
- 交付目录：`/sdcard/Download/DSH-Go/<id>_<名称>/`，分 `原始数据/`、`预览图/`、成品文件、`说明.md`。

## 12. 完整性验收（交付前必做）

```bash
python3 scripts/check_completeness.py out/text.json readable_src.txt 完整试卷.docx
python3 scripts/check_pages.py out/manifest.json
```

- text 接口的题号应为 1..N 连续；`【答案】` 数 = `【解析】` 数 = 题数
- 源文本题号与 text 接口一致（不缺题、不重号）
- docx 里 `<m:oMath>` > 0（公式在）、`<w:tbl>` 与源表格数一致
- 页数：每个文件 `fetched / previewCount` 对上，页码连续、无重复
- 再人工看一眼：每题选项齐全、图（如散点图/图象）有没有缺、公式位置有没有空白
- 不满足就别交付，回到第 8 节补

## 13. 排版经验

- **不要用 Unicode 上下标字符**（ₙ ₁ ² ᵏ 等）和组合重音（x̄ 的 U+0304）：手机字体会显示方块。
  HTML 用 `<sub>/<sup>`；Markdown 用 `a_{n+1}`、`x^{2}`、`√(3)`、`xbar` 这类纯文本记法。
- 「书面公式」版：HTML+CSS，不用 JS 库。分式用 inline-block 分子/分母 + border-bottom 分数线；
  根号用**可拉伸 SVG 根号**（viewBox + preserveAspectRatio="none" + vector-effect non-scaling-stroke，
  绝对定位在 .sqrt 左侧、height:100%，右侧 .rad 加 border-top 当横线），比「√ 字符 + 上横线」对齐正确；
  上划线 text-decoration:overline；帽子/向量用 ::after/::before 定位；组合数写成 C 带上下标。
- 「手写版式」不是换字体，是版式：横线纸 + 每行 ±0.5° 随机倾斜 + 位置抖动 + 手绘表格线 + 标点不落行首。
  用 Pillow 逐行画：需要先把 woff2 分片用 fontTools.merge 合并成单个 TTF（`pip install fonttools brotli pillow`）。
  手写字体可从 npm 镜像取 `cn-fontsource-yozai-regular`（`curl -L registry.npmmirror.com/...tgz`，要跟随 302）。
- 生成 PDF：Pillow `save(..., save_all=True, append_images=...)` 或 ImageMagick `convert *.png out.pdf`。
- 渲染校验 Word：`soffice --headless --convert-to pdf 完整试卷.docx` 再 `pdftoppm -png`（需 libreoffice-writer + libreoffice-math + poppler-utils）。

## 14. 坑

- **不要因为 preview 只有 2/3 页就断言「完整内容要付费」**：`/api/v4/document/text/<id>` 匿名就返回全部题目+答案解析的文字（公式位置为空），
  付费的只是「原样 Word/PDF 文件下载」。正确做法是拿全文 + 用预览页 / html-preview-content / 其他版本还原公式，而不是停在「未绕过付费」。
- 若 `paperMoreVersion` 里没有图片版 OCR 文本（有些卷只有文字版两个版本），公式只能从预览页图片、html-preview-content 的 base64 公式图、
  以及题目上下文推出来；交付说明里要注明哪些公式是还原的、哪些来自原图。
- `www.zxxk.com/_nuxt/*.js` 404，脚本分块在 `m.zxxk.com/_nuxt/`。
- 页面是 SSR，`window.__NUXT__` 里的数字常量是参数列表注入的（如 pageCount:k），要对照 `})(...)` 尾部实参还原。
- 表格行的判定要 `startswith('|') and endswith('|')`，否则以绝对值 `|...|` 开头的段落会被误当表格。
- 分式转换要处理 `|...|` 绝对值与嵌套分式（`(5/21)/(5/7)`），否则会错位。
- 每次请求 parm_0/parm_1 可能变化，挑战 cookie 需现算；过期后重新走流程。
- `sign/new-app` 必须在其它接口之前调用（签名要用它的 appId / secret）。
- pandoc 生成的 docx 样式名是 `Heading 1` 等，python-docx 用 `styles['Heading 1']` 取不到（会 KeyError）；
  `style_docx.py` 用 `{s.name: s for s in doc.styles}` 建映射再取。标题默认是蓝色主题色 + 主题字体，要删 `w:themeColor` / `w:asciiTheme` 才是黑色宋体。

## 15. 脚本清单

| 脚本 | 作用 |
| --- | --- |
| `zxxk_fetch.py` | 端到端抓取：过挑战 → signInfo → info/preview/text/html-preview-content → 其他版本 → 下载预览图 + manifest |
| `solve.js` / `waf_run.js` | 两层 JS 挑战求 cookie（node） |
| `fetchlib.py` | 带挑战处理的请求封装（自动写 challenge.js、按 host 设 cookie） |
| `signer.py` | xkw-sign 签名（AES 解密 + MD5） |
| `build_docx.py` | 源文本标记 → `$...$` LaTeX → pandoc → docx → 自动套版式 |
| `style_docx.py` | 按原卷 SVG 版式套 Word（A4/边距/宋体/字号/行距/标题三行/页脚/表格边框/着重号等标记） |
| `split_text.py` | txtContent 拆成 原卷.txt / 解析版.txt |
| `check_completeness.py` | 验收：题号、答案数、解析数、docx 公式数/表格数 |
| `check_pages.py` | 验收：每份文件拿到 X/共 Y 页、页码连续、重复内容 |
| `draw_figs_example.py` | 缺图补画示例：matplotlib 画第 8 题解析图、第 9 题韦恩图、第 16 题椭圆图 |
| `verify_figs_example.py` | 补图核验示例：断言几何条件（弦长/中点/垂直/轨迹/切线/面积） |
| `zujuan_fetch.py` | 组卷网（zujuan.xkw.com）抓取：Playwright 过 WAF → `__NUXT__` 取题目/答案/解析 → 图片 → paper.json/paper.html |
| `zujuan_build_docx.py` | 组卷网 paper.json → Word：拍平选项表格、换本地图、`<br/>` 换段落、pandoc + style_docx |
| `html_preview_docx.py` | html-preview-content（base64 公式图/配图）→ 去水印 → pandoc → docx → 套版式 |

## 16. 组卷网（zujuan.xkw.com）试卷页

组卷网是学科网旗下另一套系统，URL 形如 `https://zujuan.xkw.com/<bankId>p<paperId>.html`（如 `18p2448262.html`，bankId 是学科库编号，18=地理）。

**反爬**：同样先 alicfw（`parm_0`/`parm_1`），然后阿里云 WAF 的 acw 挑战（混淆脚本与 zxxk 不同；`waf_run.js` 算出的 acw_sc__v2 仍被拦）→ 用 **Playwright 无头 Chromium** 打开页面（实测可过，拿到 167KB 页面，标题正常）。

**数据在 `window.__NUXT__`**（`page.evaluate("() => JSON.stringify(window.__NUXT__)")`）→ `data[0].paper`：

- `title`、`year`、`time`、`area`、`grade`、`paperType`、`quesCount`
- `quesList[]`：`id`、`quesType.name`（单选题 / 综合题 …）、`quesChildNum`（题组小问数）、
  `quesBody`（HTML，含【题文】、`<img>`）、`quesAnswer`（`【答案】【小题1】B<br/>…`）、
  `quesParse`（`【解析】【详解】【小题1】…`）、`paperSource`（来源试卷列表）
- 图片：`https://img.xkw.com/dksih/QBM/editorImg/...png?resizew=NNN`，按 URL 去重下载

**脚本**：

    python3 scripts/zujuan_fetch.py "https://zujuan.xkw.com/18p2448262.html" zujuan_out

产出 `nuxt.json`、`paper.json`、`images/`、`paper.html`（图片改本地路径的可读版）。
依赖：`pip install playwright && playwright install chromium`。

**与 zxxk/soft 的区别**：

- 没有原卷版 / 解析版两份：一份数据同时含题目（quesBody）、答案（quesAnswer）、解析（quesParse）
- 题号是 `quesList` 顺序；题组用 `quesChildNum` 表示
- 公式是图片（img.xkw.com），不是 OMML；要转 Word 时按第 9 节补图 / 第 8 节还原
- 答案 / 解析是 HTML 片段（`<br/>` 分隔），需清洗后再进 `build_docx.py`


### 16.1 组卷网 → Word（zujuan_build_docx.py）

`python3 scripts/zujuan_build_docx.py <zujuan_out_dir>`

- 读 `paper.json` 的 `quesList`：每题为「题号（题型）+ 题文 + 【答案】 + 解析」
- **选项表格要拍平**：组卷网选项放在 `<table name="optionsTable">` 里，pandoc 直接转会变成歪表格，先把每个表格的 `<td>` 用全角空格连成一行
- **图片换成本地**：`img src` 换成 `images/<sha256(url)[:16]><.png/.jpg>`（`zujuan_fetch.py` 的命名规则），否则 Word 里图会丢
- **`<br/>` 换段落**：解析里 `<br/>` 若保留在同一段，两端对齐会把「【解析】」这类短行拉开；替换成 `</p><p>`
- 再用 pandoc `--from=html --resource-path <dir>` 转 docx，`style_docx` 套版式
- 完成后核对：题组数 = 有答案数 = 有解析数；`<img>` 引用都能在 `images/` 找到（缺图 0）

## 17. 试卷归档（GitHub「试卷」目录）

仓库 `https://github.com/wangbin100608-eng/-zxxk-paper` 的 `试卷/` 目录**只允许放 PDF**：

- 结构：`试卷/<documentId>_<学校>_<学年>_<学科>/完整试卷.pdf`；每个试卷目录里**只有这一个 PDF**，不放 docx、图片、源文本、说明 md
- 收录规则与已收录/未收录清单写在**仓库根 README.md** 的「试卷（只收 PDF）」一节，不放 `试卷/` 里
- **只有确认完整的试卷才能上传**：上传前逐条过第 12 节验收（题号 1..N 连续、答案数=解析数=题数、oMath>0、表格数一致、原卷/解析分开、缺图已补画并断言通过、页数记录 pageCount/previewCount）
- 不完整的不要上传，在根 README「未收录」里列出缺什么（如 56510862 地理缺第 12–26 题图、59501527 物理缺第 11–15 题图）
- 上传流程：`soffice --headless --convert-to pdf 完整试卷.docx` → 拷到 `试卷/<子目录>/完整试卷.pdf` → 更新根 README 已收录表 → `git add/commit/push`

## 18. 批量提取（多条链接）

`python3 scripts/batch_extract.py <links.xlsx> [out_root]`

- 读 xlsx「链接明细」的 学校/学年/学科/链接 列；学科网 `/soft/<id>.html` 走 `zxxk_fetch.py`，组卷网走 `zujuan_fetch.py`
- 每份：`split_text` 拆原卷/解析版 → 生成 Word（原卷 + 参考答案与解析，`style_docx` 套版式、解析另起一页）→ `soffice` 转 PDF
- 串行限速（`ZXXK_DELAY` 默认 1.5s），不要并发；产出 `batch_report.md`
- **完整性核对**（按学科看重点）：
  - 2023-2024 学年多份：text 接口只返回 ~2000 字、无答案 → 不完整
  - 数学/物理/化学：公式是图片，text 接口丢失（要看 html 预览 / 图片版 OCR 是否可补）
  - 地理/历史/生物：原卷含图，预览外题目缺图
  - 语文：加点字着重号不在文字接口里
  - 英语：答案常分组（`1. B 2. D 3. D`）、题号可能写成 `____36____`（`check_completeness.py` 已支持）
  - 组卷网：`paper.json` 有答案与图，HTML→Word 版式要再校对
- **只有确认完整的才上传 `试卷/`**（只收 PDF，见第 17 节），不完整的写进根 README「未收录」和 `提取报告.md`
