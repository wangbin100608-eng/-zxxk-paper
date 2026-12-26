# zxxk-paper

DSH 技能：抓取学科网（zxxk.com）试卷/资料页，并整理成可读版、书面公式版、手写版式。

## 内容

- `SKILL.md` — 技能说明：反爬处理、xkw-sign 签名、接口清单、排版经验与坑
- `scripts/`
  - `solve.js` — alicfw JS 挑战求 cookie
  - `waf_run.js` — acw_sc__v2 JS 挑战求 cookie
  - `signer.py` — xkw-sign 签名（AES 解密 + MD5）
  - `fetchlib.py` — 带挑战处理的请求封装

## 安装

把整个目录放到 `~/.dsh/skills/zxxk-paper/`，或直接 `git clone` 到该位置：

```bash
git clone https://github.com/<USER>/zxxk-paper.git ~/.dsh/skills/zxxk-paper
```

## 依赖

- Node.js（跑 `solve.js` / `waf_run.js`）
- Python 3 + openssl（`signer.py` 用 openssl 做 AES-128-CBC 解密）
- 可选：`fonttools`、`brotli`、`pillow`（手写版式渲染）

## 注意

仅用于抓取公开可访问的页面与预览内容；付费资源需要登录/购买，技能里说明了匿名访问的边界（download 接口 401，preview 只给预览页）。
