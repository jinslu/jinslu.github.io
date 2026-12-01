---
name: deploy-lab-site
description: >-
  Dual-platform deployment workflow for the Integrated and Meta Photonics Lab website
  (Wuhan University), publishing updates together to GitHub Pages (https://metaphotonics.cn)
  and Wuhan University Boda CMS (https://lu.whu.edu.cn). Use whenever the user asks to
  deploy, publish, sync, or update the lab website, push changes to GitHub and Boda,
  or upload pages, styles, images, or PDFs to the Boda platform.
---

# Deploy Lab Site (GitHub Pages + WHU Boda CMS)

## Overview

This workspace maintains the **Integrated and Meta Photonics Lab (Wuhan University)** Jekyll website across two live platforms:

1. **GitHub Pages** (`https://metaphotonics.cn`) — built and deployed automatically by `.github/workflows/deploy.yml` whenever commits are pushed to `main` (`_config.yml`, default English).
2. **Wuhan University Boda CMS v12** (`https://lu.whu.edu.cn`) — admin portal at `http://zq.whu.edu.cn:8080/system/ddlogin.jsp`, built with `_config.yml,_config.boda.yml` into `_boda/` (default English, flattened `/*.html` links), updated in the built-in browser (`browser` subagent, plugin-free), and published with **`刷新云文件库`**.

**Default rule**: Unless the user explicitly asks for only one platform, always run **both** GitHub push and Boda CMS deployment together in a single workflow.

---

## Step 1: Identify Changes & Build `_boda/`

1. Inspect workspace changes with `git status -sb` and `git diff --summary`.
   - Ignore Windows/OneDrive filemode-only diffs (`mode change 100755 => 100644`) on untouched files such as `scripts/build-boda.sh` or binaries in `user_data/`.
2. Rebuild `_boda/`:
   - **If Ruby/Bundler + Bash are available** (e.g., macOS/Linux):
     ```bash
     bash scripts/build-boda.sh
     ```
     This builds Jekyll with `_config.yml,_config.boda.yml` into `_boda/`, rewrites `/<page>/` links to `/<page>.html`, and flattens `<page>/index.html` into `<page>.html`.
   - **If running on Windows without Ruby/Jekyll installed**:
     - Check timestamps and diffs of `_boda/` (synced via OneDrive from macOS).
     - For pure static asset updates (`assets/css/`, `assets/js/`, `user_data/images/`, `user_data/pdf/`) or direct `_config.boda.yml` flag changes (`default_lang`), mirror the exact change into `_boda/` and verify with `Compare-Object` / `Select-String`.
     - If Liquid templates, `_data/publications.json`, `_data/slides.yml`, or page HTML changed and `_boda/` has not been rebuilt with Jekyll yet, warn the user before uploading stale `_boda/*.html` files.
3. Map every changed or newly added file to its Boda destination under `集成与超构光子实验室`:
   - `_boda/index.html` → template **`首页(首页)`** (`index.jsp`)
   - `_boda/{research,publications,members,news,contact,join}.html` → **site root** (`集成与超构光子实验室`)
   - `_boda/assets/css/*` → `assets/css/`
   - `_boda/assets/js/*` → `assets/js/`
   - `user_data/images/<subdir>/*` → `user_data/images/<subdir>/` (`members`, `news`, `pub_thumbs`, `research`, `slides`, or `user_data/images/` root)
   - `user_data/pdf/*.pdf` → `user_data/pdf/`

---

## Step 2: Commit & Push to GitHub (`https://metaphotonics.cn`)

1. Stage only the intentional source/content changes (never commit accidental filemode-only changes or ignored directories like `_boda/`, `_site/`, `user_data/_backup/`).
2. Verify staged changes with `git diff --cached --stat`.
3. Commit with a clear message and push to `origin main`:
   ```bash
   git commit -m "<concise description>"
   git push origin main
   ```
   - Note: `git push` requires network/SSH access; if blocked in the terminal sandbox, re-run only the `git push origin main` command with `BypassSandbox: true`.
   - GitHub Actions deploys `https://metaphotonics.cn` automatically in ~2 minutes.

---

## Step 3: Sign In to Boda CMS (`http://zq.whu.edu.cn:8080`)

1. Use the `browser` subagent (`Model: "flash"`) to open `http://zq.whu.edu.cn:8080/system/ddlogin.jsp`.
2. Boda redirects to Wuhan University Unified Identity Authentication (`https://cas.whu.edu.cn`) when unauthenticated, or shows **`登录失效,请重新登录。`** after idle timeout.
   - If login is required, **stop and ask the user to sign in manually** in the built-in browser pane. Never attempt to enter credentials or solve CAPTCHAs.
   - Once the user confirms login, resume the **same** browser subagent conversation via `send_message`.
3. **CRITICAL staging rule**: Only copy files into `<Artifact Directory Path>/browser_sandbox/uploads/` **after** the browser is already logged in on `http://zq.whu.edu.cn:8080`. Cross-domain navigation (`cas.whu.edu.cn` → `zq.whu.edu.cn:8080` or `lu.whu.edu.cn` → `zq.whu.edu.cn:8080`) automatically wipes `browser_sandbox/uploads/`.

---

## Step 4: Upload Changed Files & Update `index.jsp` in Boda

### 4.1 Stage Files
- Copy every file to be uploaded into `<Artifact Directory Path>/browser_sandbox/uploads/<filename>` (single-segment filenames; if uploading files from different folders that share a basename, upload in separate turns).
- If `index.jsp` needs updating, copy `_boda/index.html` into `<Artifact Directory Path>/browser_sandbox/references/boda_index.html` so the browser subagent can read it via `read_file`.

### 4.2 Navigate Inside Boda CMS v12
- Top bar (`topmenu` frame): click **`建设中心`**.
- Verify active site pill is **`集成与超构光子实验室`** and left panel tab is **`文件|模板`**.
- Note: Boda's main workspace uses a legacy `<frameset>` inside `iframe#mainframe`, whereas modals (`上传文件`, `站点发布`, `敏感信息检测结果`) open as top-level `<iframe>` overlays (`#iframe_obj_*`).

### 4.3 Upload Non-Index Pages & Static Resources (Plugin-Free)
For each destination directory with changed files (root, `assets/css`, `assets/js`, `user_data/images/...`, `user_data/pdf`):
1. Select the target directory in the left directory tree and confirm the right file list (`/system/site/foldercontent.jsp`) shows that directory.
2. Click toolbar button **`上传文件`** (`/system/site/newfile.jsp`).
   - Do **NOT** click `批量上传文件` (requires the `VSBBrowserHelper` desktop extension).
3. Verify checkbox **`覆盖已有的重名的文件`** (`#overwritelabel`) is checked.
4. Add each file using `setInputFiles` with the **bare staged filename** on `<input type="file" name="selectfile">`.
   - **Multi-file DOM quirk**: `doadd(this)` retains each previous `<input type="file" name="selectfile">` in the DOM and appends a fresh one. When queueing multiple files in one modal, always target the **`.last()`** `<input type="file" name="selectfile">`!
   - Confirm `#filenum` matches the expected file count in `#filelist`.
5. Click **`上传`** (`doupload()`).
6. **Handle `敏感信息检测结果` modal (if triggered)**:
   - Boda's scanner frequently flags legitimate public academic content (e.g., `jinslu@whu.edu.cn`, `"Meta@WHU"`, author info in PDFs/HTML).
   - For verified public site files, click **`忽略`** (or **`忽略并继续`**) → choose **`正常公开内容，不做处理`** → click **`确认`**.
7. Verify every uploaded file appears in the folder listing with an updated timestamp.

### 4.4 Update Homepage Template `首页(首页)` / `index.jsp` (Plugin-Free)
When `index.html` or `_layouts/default.html` / `_data/slides.yml` / `_config.boda.yml` changes:
1. Do **NOT** delete `首页(首页)` or use `新建模板` → `选用本地 HTML 源文件` — that flow requires the `VSBBrowserHelper` plugin, which is unavailable in the built-in browser.
2. In the **left directory tree** under `集成与超构光子实验室`, click **`首页(首页)`** to open the template editor (clicking the row in the right-hand table only toggles its checkbox).
3. Switch to the **`代码`** tab (pure web editor, no plugin needed; preserves the template's `首页 / 二级栏目页 / 内容页` bindings and version history).
4. Update the source code:
   - For targeted edits (e.g., changing a single line or link), use the editor's **`查找/替换`** tool.
   - For broader homepage content changes, compare against `browser_sandbox/references/boda_index.html` and replace the HTML content cleanly (check first whether Boda added any `<%@ ... %>` or `<!--# ... -->` directives and preserve them if present; currently `index.jsp` has none).
5. Click **`保存`**.
6. If **`敏感信息检测结果`** pops up (commonly flagging `"Meta@WHU"` / `"jinslu@whu.edu.cn"`), clear it via **`忽略并继续`** → **`正常公开内容，不做处理`** → **`确认`**.
7. Verify persistence (re-check the editor or root list timestamp on `index.jsp`).

---

## Step 5: Publish on Boda CMS

1. Click **`发布网站`** at the bottom of the far-left dark sidebar (`建设中心` → `电脑屏`), opening the **`站点发布`** modal (`/system/site/publish/releasecommon.jsp`).
2. Confirm **`发布范围`** is `整个网站`.
3. **Check `刷新云文件库`** (unchecked by default — mandatory so Boda's cloud/CDN cache updates CSS, JS, images, PDFs, and HTML immediately).
4. Click **`发布`**, then confirm **`提示信息`** (`您确认发布吗？` → **`确定`**).
5. Wait until **`发布状态`** shows **`发布文件已经全部生成`**.

---

## Step 6: Live Verification

Only **after** Steps 4 and 5 are completely finished (so cross-domain navigation does not clear staged upload files):

1. Open `https://lu.whu.edu.cn/` in a fresh tab / with cleared `sessionStorage` (`imp-lab-session-lang`) and verify:
   - HTTP 200 and default English (`data-lang="en"`).
   - Visual/content changes render properly (capture screenshot when layout or CSS changed).
   - Any newly uploaded page, image, or PDF URL (e.g., `https://lu.whu.edu.cn/user_data/pdf/<file>.pdf`) returns HTTP 200 (not 404).
2. Report both deployment outcomes clearly to the user:
   - GitHub commit hash pushed to `main` (`https://metaphotonics.cn` auto-updates in ~2 min).
   - Boda files uploaded, `index.jsp` saved (if changed), `刷新云文件库` published, and `https://lu.whu.edu.cn` verified.

---

## Common Pitfalls

1. **Cross-domain upload wipe**: Never stage files into `browser_sandbox/uploads/` while the browser is on `cas.whu.edu.cn` or `lu.whu.edu.cn` — navigate to `http://zq.whu.edu.cn:8080` and confirm an active session first.
2. **Missing `VSBBrowserHelper` plugin**: Avoid `批量上传文件` and `新建模板 → 选用本地 HTML 源文件`. Always use `上传文件` (standard file input) and `首页(首页) → 代码` tab.
3. **Multi-file upload input shadowing**: In `/system/site/newfile.jsp`, always attach subsequent files to the `.last()` `input[name="selectfile"]` element.
4. **Silent omission by `敏感信息检测结果`**: If a file triggers sensitive-info detection and is not explicitly ignored (`正常公开内容，不做处理`), it may fail to publish and return 404 live.
5. **Forgetting `刷新云文件库`**: Without checking `刷新云文件库` in `站点发布`, updated CSS, PDFs, or images may serve stale cached versions or 404 on `https://lu.whu.edu.cn`.
