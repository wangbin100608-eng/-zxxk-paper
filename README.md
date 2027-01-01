# zxxk-paper

DSH 技能：抓取学科网（zxxk.com）试卷/资料页，并整理成可读版、书面公式版、手写版式、完整 Word（docx，Word 原生公式）。

## 内容

- `SKILL.md` — 技能说明：反爬处理、xkw-sign 签名、接口清单、公式还原步骤、Word/HTML/手写版输出、排版经验与坑
- `scripts/`
  - `zxxk_fetch.py` — 端到端抓取：过挑战 → signInfo → info/preview/text/html-preview-content → 其他版本 → 下载预览图
  - `build_docx.py` — 源文本（标记语法）→ `$...$` LaTeX → pandoc → 完整 .docx（OMML 原生公式、表格、标题）
  - `check_completeness.py` — 完整性验收：题号（含 ____36____）、答案覆盖（含分组答案）、解析覆盖、docx 公式数/表格数
  - `batch_extract.py` — 批量提取 xlsx「链接明细」：抓取→拆分→Word→PDF→batch_report.md
  - `check_pages.py` — 页数核对：每份文件拿到 X/共 Y 页、页码连续、重复内容
  - `split_text.py` — 把 text 接口的「原卷+解析」拼接文本拆成原卷.txt / 解析版.txt
  - `style_docx.py` — 按原卷 SVG 版式套 Word：A4、边距、宋体 10.5pt、标题 16pt 加粗、1.5 倍行距、着重号/下划线标记
  - `draw_figs_example.py` — 缺图时按题意用 matplotlib 重画（第 8 题解析图、韦恩图、椭圆图示例）
  - `zujuan_fetch.py` — 组卷网（zujuan.xkw.com）抓取：Playwright 过 WAF → __NUXT__ 取题目/答案/解析 → 图片 → paper.json/paper.html
  - `solve.js` — alicfw JS 挑战求 cookie
  - `waf_run.js` — acw_sc__v2 JS 挑战求 cookie
  - `signer.py` — xkw-sign 签名（AES 解密 + MD5）
  - `fetchlib.py` — 带挑战处理的请求封装

## 安装

```bash
git clone https://github.com/wangbin100608-eng/-zxxk-paper.git ~/.dsh/skills/zxxk-paper
```

## 依赖

- Node.js（跑 `solve.js` / `waf_run.js`）
- Python 3 + openssl（`signer.py` 用 openssl 做 AES-128-CBC 解密）
- `pandoc`（`build_docx.py` 生成 Word 用；`apt-get install -y pandoc`）
- 可选：`fonttools`、`brotli`、`pillow`（手写版式渲染）
- `python-docx`（`style_docx.py` 套 Word 版式用；`pip install python-docx`）

## 用法

```bash
python3 scripts/zxxk_fetch.py "https://www.zxxk.com/soft/<id>.html" out_dir
# 读 out_dir/text.json、text_<其他版本>.json、html_preview.json、images/，重写 readable_src.txt
python3 scripts/build_docx.py readable_src.txt docx_input.md 完整试卷.docx
```

## 标准试卷格式（Word）

- A4；页边距 上 2.5 / 下 2.3 / 左右 1.9cm；页脚「第 X 页 / 共 N 页」
- 标题三行居中（学校 / 学年+考试名+年级 / 学科+试卷），宋体加粗 16pt；命题行 12pt；说明 10.5pt
- 正文宋体 + Times New Roman 10.5pt、1.5 倍行距；大题标题加粗；题号加粗
- 选项：短选项一行，长选项两行（A/B、C/D）；表格黑色细边框；配图居中；公式为 Word 原生 OMML
- 原卷 docx 只放题目；解析 docx 放题目 +【答案】+【解析】+【分析】+【详解】
- 由 `build_docx.py` 自动调用 `style_docx.py` 实现

## 缺图补画（AI 补图）

预览页没覆盖到的图（解析后半页），可按题目条件用 matplotlib 精确重画：
`scripts/draw_figs_example.py`（第 8 题解析图、第 9 题韦恩图、第 16 题椭圆图），
并用 `scripts/verify_figs_example.py` 断言核验（弦长/中点/垂直/轨迹/切线/面积）。
交付说明里要注明哪些图是 AI 重画的。详见 SKILL.md 第 9 节。

## 验收

```bash
python3 scripts/check_completeness.py out/text.json readable_src.txt 完整试卷.docx
python3 scripts/check_pages.py out/manifest.json
```

## 组卷网（zujuan.xkw.com）

```bash
python3 scripts/zujuan_fetch.py "https://zujuan.xkw.com/<bankId>p<paperId>.html" zujuan_out
```

用 Playwright 无头 Chromium 过 alicfw + 阿里云 WAF，从 `window.__NUXT__` 的 `data[0].paper.quesList` 取
`quesBody`（题干 HTML）、`quesAnswer`（【答案】）、`quesParse`（【解析】），图片从 img.xkw.com 下载。
依赖：`pip install playwright && playwright install chromium`。详见 SKILL.md 第 16 节。

## 注意

仅用于抓取公开可访问的页面与预览内容；付费资源需要登录/购买，技能里说明了匿名访问的边界（download 接口 401，preview 只给预览页）。

## 网络与限速

- 用中国大陆可直连 zxxk.com 的网络（手机流量 / 国内宽带 / 国内机房直连）；不要用海外代理或国外 IP（会 403 / 超时 / 弹滑块）
- 串行请求、不要并发；`zxxk_fetch.py` 默认每个请求间隔 1.5 秒（`ZXXK_DELAY` 可调）
- 不要用代理池 / 换 IP 轮询；被滑块验证码拦住不要停，退避等待后重试（清 cookie 重走挑战）

## 试卷索引

学校 × 学年 × 学科 清单、复核日期与链接见 [`试卷索引.md`](试卷索引.md)。

## 试卷（只收 PDF）


本目录只收录**已确认完整**的试卷，不完整的不要上传。

**文件类型：只允许 `.pdf`**（不收 docx / 图片 / 源文本等；Word 版放在工作目录，不入库）。

## 上传前必须满足

1. 题目数 = text 接口题号 1..N 连续无缺；`【答案】` 数 = `【解析】` 数 = 题数（`check_completeness.py` 输出）
2. docx 里 `<m:oMath>` > 0（公式是 Word 原生 OMML，不是空白），`<w:tbl>` 与源表格数一致
3. 原卷 / 解析分开（原卷不含答案）
4. 图：原图优先；缺图必须按题意严谨补画并注明（`verify_figs_example.py` 断言通过），否则不完整
5. 页数：记录原卷 / 解析总页数（pageCount）与公开预览页数（previewCount）；html-preview 只给前段时不得当作完整
6. 交付说明写清：来源 URL、题号范围、公式 / 表格 / 图数量、哪些图是补画、已知缺项

## 已收录

| 目录 | 试卷 | 状态 |
| --- | --- | --- |
| `56373386_常州高级中学2025-2026高二上期末数学/` | 江苏省常州高级中学 2025-2026 高二上期末数学 | ✅ 完整：19 题 / 19 答案 / 19 解析，554 公式，2 表格，3 张补图；`完整试卷.pdf`（11 页；解答题题间空一题高度；解析另起一页） |
| `56364715_省常中_2025-2026_英语/` | 江苏省常州高级中学 2025-2026 高二上期末英语 | ✅ 文本完整：47 题 / 答案解析齐全（无公式、无图）；`完整试卷.pdf` |
| `56386051_省常中_2025-2026_政治/` | 江苏省常州高级中学 2025-2026 高二上期末政治 | ✅ 文本完整：21 题 / 21 答案 / 21 解析（无公式、无图）；`完整试卷.pdf` |
| `56456204_一中_2025-2026_英语/` | 常州市第一中学 2025-2026 高二上期末英语 | ✅ 文本完整：52 题 / 答案解析齐全（无公式、无图）；`完整试卷.pdf` |
| `18p2448262_省常中_2024-2025_地理/` | 江苏省常州高级中学 2024-2025 高二上期末地理（组卷网） | ✅ 完整：12 题组 / 12 答案 / 12 解析，17 张原图；`完整试卷.pdf`（14 页） |
| `56350858_省常中_2025-2026_语文/` | 江苏省常州高级中学 2025-2026 高二上期末语文 | ✅ 完整：24 题 / 答案解析齐全；第 1–5 题加点字着重号已按预览原图还原（80 处 w:em）；`完整试卷.pdf`（27 页） |

## 未收录（不完整）

- 56510862 地理：原卷 26 题文字齐全，但第 12–26 题图在公开预览之外（缺图）
- 59501527 物理：第 11–15 题图缺
- 2023-2024 学年 14 份：文字接口只返回约 2000 字、无答案（需付费/预览图）
- 2025-2026 数学/物理/化学（56362446、59503365、59505627、59510740、56773771、58674388 等）：公式为图片，文字接口丢失
- 详见 `提取报告.md`（30 条逐条状态）

## 已收录试卷说明

# 56373386 江苏省常州高级中学 2025-2026 高二上期末数学

- 来源：https://www.zxxk.com/soft/56373386.html
- 完整试卷.pdf（11 页，由 Word 版导出）：19 题（1–19）全，19 个答案，19 段解析；数学卷解答题题与题之间空出一题高度；原卷最后一页与解析第一页不在同一页
- 公式：554 个 Word 原生 OMML；表格：2 张
- 图：第 8 题解析图、第 9 题韦恩图、第 16 题(2) 椭圆图为按题意重画（原卷预览未覆盖），已用断言核验几何条件，非原卷图
- 版式：A4、页边距 2.5/2.3/1.9cm、宋体 10.5pt、1.5 倍行距、标题三行 16pt 加粗、页脚页码
- 验收（check_completeness.py）：题号 1–19 连续；【答案】19 =【解析】19 = 题数；oMath 554；表格 2
