# 集成与超构光子芯片实验室网站

**Integrated and Meta Photonics Lab, Wuhan University**

---

## 项目结构

```
lab-site/
├── _config.yml            # GitHub 版主配置（metaphotonics.cn，默认英文）
├── _config.boda.yml       # 博达版配置（lu.whu.edu.cn，输出到 _boda/，默认英文）
├── _data/
│   ├── publications.json  # 论文数据（主数据源，含摘要与报道链接）
│   └── slides.yml         # 首页轮播图配置
├── _layouts/              # 页面模板
├── _includes/             # 公共组件
├── assets/                # CSS / JS
├── user_data/             # 图片、PDF、BibTeX（_backup/ 不参与构建和版本控制）
├── scripts/               # 工具脚本
│   ├── build-boda.sh      # 博达平台静态构建脚本（输出至 _boda/）
│   ├── bib2data.py        # 将 jinsheng.bib 增量安全合并到 publications.json
│   ├── generate_pub_thumbs.py  # 生成缺失的论文缩略图（加 --force 重新生成）
│   └── render_research_images.py
├── .github/workflows/     # GitHub Actions 自动部署
├── CNAME                  # metaphotonics.cn
└── *.html                 # 各栏目页面
```

---

## 两个部署版本

### 版本 A：GitHub Pages → `https://metaphotonics.cn`（默认英文）

推送到 `main` 分支后，GitHub Actions（`.github/workflows/deploy.yml`）自动构建并发布（约 2 分钟生效）：

```bash
git add .
git commit -m "说明"
git push origin main
```

### 版本 B：博达平台 → `https://lu.whu.edu.cn`（默认英文）

```bash
bash scripts/build-boda.sh
```

构建产物直接输出到 `_boda/`（无需打包 zip）：
- **首页模板**：上传 `_boda/index.html`（模板名 `index`）
- **其他页面**：上传 `_boda/research.html`、`publications.html`、`members.html`、`news.html`、`contact.html`、`join.html` 到根目录
- **静态资源**（首次或资源有变动时）：分别上传 `_boda/assets/`、`user_data/images/`、`user_data/pdf/`

---

## 日常更新流程

1. **编辑内容**：修改 `*.html`、`_data/slides.yml` 或 `_data/publications.json`
   - 若通过 `user_data/bib/jinsheng.bib` 新增论文，可运行 `python3 scripts/bib2data.py`（默认安全合并，保留 JSON 中手工维护的 `summary` / `news_items` / `featured_in_physics` 等字段；可加 `--dry-run` 预览）
   - 若新增 PDF 需自动提取缩略图，可运行 `python3 scripts/generate_pub_thumbs.py`（仅补全缺失缩略图，不会覆盖已有图片）
2. **本地预览**：`bundle exec jekyll serve`
3. **发布 GitHub Pages**：`git add . && git commit -m "说明" && git push origin main`
4. **更新博达平台**：`bash scripts/build-boda.sh` → 按脚本终端提示上传 `_boda/` 与变更资源
