---
name: zxxk-paper
description: 抓取学科网（zxxk.com）试卷/资料页并整理交付：过 alicfw 与 acw_sc__v2 两层 JS 反爬、复现 xkw-sign 接口签名、取预览页图片与文字全文，再整理成可读版 / 书面公式版 / 手写版式。用于「把这个 zxxk 链接的试卷爬下来」「学科网试卷下载」「zxxk 页面抓取」「试卷整理成手写版」。
---

# 学科网（zxxk.com）试卷抓取

## 适用

用户给 `https://www.zxxk.com/soft/<id>.html`（或 m.zxxk.com 同路径），要求把试卷抓下来、整理成可读文件。

## 事实

- 直接请求先返回 **alicfw JS 挑战页**（隐藏 input `parm_0`/`parm_1` + 混淆脚本，算 cookie 后 reload）；
  过了之后是 **acw_sc__v2 JS 挑战页**（`textarea#renderData` 里 `arg1`，混淆脚本算 cookie）；
  再之后才是 Nuxt SSR 页面，状态在 `window.__NUXT__`（documentId、fileId、images、pageCount、previewCount、payInfo）。
- 接口在 `https://m.zxxk.com`，带 **xkw-sign** 请求头（appId + 时间戳 + MD5）。
- 付费资源（`payInfo.isFree=false`）匿名只能看预览页：preview 接口 `isFullPreview=false`，download 接口 401。
  但 `/api/v4/document/text/<id>` 会返回**完整文字**（原文档公式是图片，文字里公式位置为空）。
- `paperMoreVersion` 里常有同卷其他版本（文字版-仅含答案、图片版-仅含答案）：图片版的 text 接口常带 OCR 公式，可补公式。
- 预览图在 `cdn-preview.xkw.com/.../rbm/<fileId>/svg/<n>.svg?Expires=..&Signature=..`，签名按页不同，改页码无效。

## 步骤

1. 取页面：用 `scripts/fetchlib.py` 的 `get(url)`（自动处理两种 JS 挑战）。
   解析 `parm_0/parm_1` 用 `scripts/solve.js`，解析 acw 用 `scripts/waf_run.js`（node 跑 DOM mock）。
   若出现 `sceneId` + `aliyun_waf` 的滑块验证码页，说明被风控拦住，停止并如实说明。
2. 从页面 `__NUXT__` 取 `previewData.result[]`（fileId、images、pageCount、previewCount、type）。
3. 签名：`GET /api/v1/sign/new-app` 得 `{appId, aesKeys[], secret, expire}`；
   `scripts/signer.py` 的 `make_sign(signinfo, data_str)` 算 `xkw-sign`。
   `data_str` = GET 参数按 `key|value` 排序后用 `||` 连接（如 `documentId|56373386||fullPreview|true`）。
   secret 用 AES-128-CBC（ZeroPadding）解密；aesKeys 下标由 appId 算出（signer.py 已实现）。
4. 常用接口（均带 Referer: https://m.zxxk.com/soft/<id>.html、X-Requested-With、xkw-sign）：
   - `/api/v3/document/preview?documentId=&fullPreview=true` → 预览页 images（匿名只有 previewCount 张）
   - `/api/v4/document/text/<id>?stageId=4` → 完整 txtContent（文字）
   - `/api/v3/document/html-preview-content?documentId=` → 前几页 HTML，公式是 base64 图片
   - `/api/v5/document/info/<id>?withPayInfo=true&withInTimePrice=true&withIdentity=true` → 价格、payInfo、paperMoreVersion
   - `/api/v4/document/download` → 匿名 401（拿不到）
5. 其他版本：对 `paperMoreVersion` 里的 documentId 再调 preview / text，补页或补 OCR 公式。
6. 预览图下载：`cdn-preview.xkw.com` 带签名的 SVG（有的版本是 JPG），`rsvg-convert -w 1400` 转 PNG。

## 交付与排版经验

- 文字版不可读的原因：数学公式在原文档是图片，text 接口只剩空白；OCR 版有公式但有误差。
  做法：**预览页高清图 + 解析文字 + OCR 文本** 人工校对，重写成可读版。
- 输出到 `/sdcard/Download/DSH-Go/<id>_<名称>/`，分 `原始数据/`、`预览图/`、可读版文件、说明.md。
- **不要用 Unicode 上下标字符**（ₙ ₁ ² ᵏ 等）和组合重音（x̄ 的 U+0304）：手机字体会显示方块。
  用 HTML `<sub>/<sup>`；Markdown 用 `a_{n+1}`、`x^{2}`、`√(3)`、`xbar` 这类纯文本记法。
- 「书面公式」版：HTML+CSS，不用 JS 库。分式用 inline-block 分子/分母 + border-bottom 分数线；
  根号用**可拉伸 SVG 根号**（viewBox + preserveAspectRatio="none" + vector-effect non-scaling-stroke，
  绝对定位在 .sqrt 左侧、height:100%，右侧 .rad 加 border-top 当横线），比「√ 字符 + 上横线」对齐正确；
  上划线 text-decoration:overline；帽子/向量用 ::after/::before 定位；组合数写成 C 带上下标。
- 「手写版式」不是换字体，是版式：横线纸 + 每行 ±0.5° 随机倾斜 + 位置抖动 + 手绘表格线 + 标点不落行首。
  用 Pillow 逐行画：需要先把 woff2 分片用 fontTools.merge 合并成单个 TTF（`pip install fonttools brotli pillow`）。
  手写字体可从 npm 镜像取 `cn-fontsource-yozai-regular`（`curl -L registry.npmmirror.com/...tgz`，要跟随 302）。
- 生成 PDF：Pillow `save(..., save_all=True, append_images=...)` 或 ImageMagick `convert *.png out.pdf`。

## 坑

- `www.zxxk.com/_nuxt/*.js` 404，脚本分块在 `m.zxxk.com/_nuxt/`。
- 页面是 SSR，`window.__NUXT__` 里的数字常量是参数列表注入的（如 pageCount:k），要对照 `})(...)` 尾部实参还原。
- 表格行的判定要 `startswith('|') and endswith('|')`，否则以绝对值 `|...|` 开头的段落会被误当表格。
- 分式转换要处理 `|...|` 绝对值与嵌套分式（`(5/21)/(5/7)`），否则会错位。
- 每次请求 parm_0/parm_1 可能变化，挑战 cookie 需现算；过期后重新走流程。
