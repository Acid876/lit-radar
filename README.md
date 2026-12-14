# Lit Radar

面向科研人员的文献雷达：按研究方向自动抓取多源新文献，用关键词打分筛出相关论文，再用 AI API 生成中文摘要，并通过 Server酱推到微信。

**优势**

- 结果写入 GitHub 仓库，不占用本地空间；通过外部定时触发，定时推到微信，打开手机就能看
- 不依赖电脑常开；任务在 GitHub Actions 云端执行
- 配置用网页完成；仓库一键模板复制，密钥与推送只在你自己的副本里
- **本工具开源免费**；文献检索源、GitHub Actions、EasyScholar 接口、Server酱免费额度在个人周更场景下通常足够使用（详见下文「费用说明」）

本说明是部署流程，按顺序做一般可以在 20–30 分钟内跑通第一次。


## 目录

- [费用说明](#费用说明)
- [1. 你需要准备什么](#1-你需要准备什么)
  - [必需](#必需)
  - [可选](#可选)
- [2. AI 摘要：两种方式（二选一）](#2-ai-摘要两种方式二选一)
  - [方式 A：Cursor 会员（`CURSOR_API_KEY`）](#方式-acursor-会员cursor_api_key)
  - [方式 B：OpenAI 兼容（`AI_API_KEY`，推荐 DeepSeek）](#方式-bopenai-兼容ai_api_key推荐-deepseek)
    - [B1. DeepSeek（常用、单价较低）](#b1-deepseek常用单价较低)
    - [B2. OpenAI](#b2-openai)
- [3. 怎么拿 Server酱 SendKey（推微信）](#3-怎么拿-server酱-sendkey推微信)
- [4. 怎么拿 EasyScholar Key（可选）](#4-怎么拿-easyscholar-key可选)
- [5. 使用流程](#5-使用流程)
  - [步骤 0：拿到你自己的仓库副本](#步骤-0拿到你自己的仓库副本)
  - [步骤 1：用配置页生成 `config.json`](#步骤-1用配置页生成-configjson)
    - [AI 返回的 JSON 长什么样？](#ai-返回的-json-长什么样)
  - [步骤 2：把 `config.json` 上传到你的仓库](#步骤-2把-configjson-上传到你的仓库)
  - [步骤 3：在 GitHub 里新增 Secrets](#步骤-3在-github-里新增-secrets)
  - [步骤 4：手动运行一次（验证流程是否成功）](#步骤-4手动运行一次验证流程是否成功)
  - [步骤 5：配置每周自动跑](#步骤-5配置每周自动跑)
    - [5.1 先准备 GitHub Token](#51-先准备-github-token)
    - [5.2 在 cron-job.org 创建任务](#52-在-cron-joborg-创建任务)
- [6. 常见问题](#6-常见问题)
- [7. 输出在哪里](#7-输出在哪里)
  - [示例输出](#示例输出)
- [8. 快速清单](#8-快速清单)

---

## 费用说明


| 项目 | 是否免费 | 说明 |
| --- | --- | --- |
| Lit Radar 代码 / 模板仓库 | 是 | 开源使用，无需付费购买本工具 |
| 文献数据源（OpenAlex、PubMed 等） | 通常是 | 按各源公开接口规则使用 |
| GitHub Actions | 有免费额度 | 个人仓库周更一次通常在免费额度内 |
| Server酱 Turbo | 有免费额度 | 注册即为免费会员，**每天最多 5 条**；周更 1 次足够 |
| EasyScholar 开放接口 | 目前免费 | 官方说明向所有用户免费开放（以官网为准） |
| **AI 摘要** | 视方式 | Cursor SDK：走 Cursor 会员/用量；OpenAI 兼容：DeepSeek/OpenAI 等**通常按量计费**（个人周更通常很低） |

---

## 1. 你需要准备什么

### 必需

| 准备项 | 用来做什么 | 怎么拿 |
| --- | --- | --- |
| **GitHub 账号** | 存代码、自动跑任务、保存每次推送结果 | 打开 [https://github.com](https://github.com) 注册/登录 |
| **AI 摘要 Key（二选一）** | 生成中文摘要 | **Cursor 会员**：`CURSOR_API_KEY`；**其他人**：`AI_API_KEY`（DeepSeek/OpenAI 等）。见下文第 2 节 |
| **Server酱 SendKey** | 把摘要推到你的微信 | 见下方「怎么拿 Server酱 SendKey」 |
| **一个现代浏览器** | 打开配置页面 | Chrome / Edge / Firefox 均可 |
| **cron-job.org 账号** | 定时自动触发 GitHub Actions | 见下方步骤 5；**必须配置**，否则只能手动点跑 |

### 可选

| 准备项 | 用来做什么 | 说明 |
| --- | --- | --- |
| **EasyScholar Key** | 在摘要中显示期刊区间等级 | 默认关闭；见下方「怎么拿 EasyScholar Key」 |

> 重要：不要把 API Key、SendKey 写进 `config.json` 或发到聊天里。它们只应该放在 GitHub **Secrets**。

> **关于定时：**GitHub Actions 自带的 `schedule` 定时在实际使用中**基本不可用**（常延迟、漏跑或不触发）。本仓库 workflow 也**仅保留手动触发**（`workflow_dispatch`）。要让工具按周自动推微信，**必须**配置 cron-job.org（或同等外部定时器）来 POST 触发。

---

## 2. AI 摘要：两种方式（二选一）

配置页 **AI 摘要方式** 有两项，**不要混用 Secrets 名称**：

| 配置页选项 | `config.json` 中 `ai.provider` | GitHub Secret 名称 | 适用谁 |
| --- | --- | --- | --- |
| **Cursor 会员（CURSOR_API_KEY）** | `cursor_sdk` | **`CURSOR_API_KEY`** | 有 Cursor 会员，愿意用 Cursor SDK 做摘要 |
| **OpenAI 兼容（DeepSeek / OpenAI 等）** | `openai_compatible` | **`AI_API_KEY`** | 没有 Cursor，或更想用 DeepSeek/OpenAI 等 |

> 两种方式只需配**其中一个** AI Secret。`SERVERCHAN_SENDKEY` 仍必需（若开启微信推送）。

---

### 方式 A：Cursor 会员（`CURSOR_API_KEY`）

1. 打开 [https://cursor.com/dashboard](https://cursor.com/dashboard) 并登录（需有 Cursor 会员）
2. 进入 **Integrations** / **API Keys**（若菜单变更，以仚表盘实际入口为准；旧版也可能在 Cloud Agents 相关页）
3. 创建 **User API Key**，复制密钥（只显示一次）
4. 在本地配置页：
   - **AI 摘要方式** 选 **Cursor 会员（CURSOR_API_KEY）**
   - Cursor Model 默认 `composer-2.5`（可改）
5. GitHub Secrets 添加：
   - Name：**`CURSOR_API_KEY`**
   - Secret：刚复制的密钥

> 说明：这里用的是 Cursor SDK（仓库内 `summarize.mjs` + `@cursor/sdk`），与 OpenAI 兼容接口是**不同通道**。不要把 `CURSOR_API_KEY` 填进 `AI_API_KEY`，也不要反着填。

---

### 方式 B：OpenAI 兼容（`AI_API_KEY`，推荐 DeepSeek）

#### B1. DeepSeek（常用、单价较低）

1. 打开 [https://platform.deepseek.com](https://platform.deepseek.com) 并登录
2. 左侧进入 **API keys**（或「API 密钥」）
3. 点 **Create API Key** / **创建**，复制以 `sk-` 开头的密钥
4. 配置页：
   - **AI 摘要方式** 选 **OpenAI 兼容**
   - 服务商预设选 **DeepSeek**
   - API Base：`https://api.deepseek.com/v1`
   - Model：`deepseek-chat`
5. GitHub Secrets：
   - Name：**`AI_API_KEY`**
   - Secret：该 `sk-...` 密钥

#### B2. OpenAI

1. 打开 [https://platform.openai.com/api-keys](https://platform.openai.com/api-keys) 并登录
2. 点 **Create new secret key**，复制密钥
3. 配置页选 OpenAI 兼容 + OpenAI 预设：
   - API Base：`https://api.openai.com/v1`
   - Model：例如 `gpt-4o-mini`
4. Secrets 名称同样是 **`AI_API_KEY`**

> 其他兼容服务：填官方 Base URL（通常以 `/v1` 结尾）与模型名即可，Secret 仍为 `AI_API_KEY`。

---

## 3. 怎么拿 Server酱 SendKey（推微信）

1. 打开 [https://sct.ftqq.com](https://sct.ftqq.com)（Server酱 Turbo）
2. 用微信扫码登录/绑定
3. 进入 **SendKey** 页面，复制以 `SCT` 开头的密钥
4. 稍后填到 GitHub Secrets（名称必须是 `SERVERCHAN_SENDKEY`）

> 免费会员每天最多 5 条推送；个人每周 1 次通常足够。

---

## 4. 怎么拿 EasyScholar Key（可选）

用于在摘要中补充期刊区间/等级信息。**默认关闭**；不配也可以正常检索、摘要、推微信。

1. 打开 [https://www.easyscholar.cc](https://www.easyscholar.cc) 并注册/登录
2. 点右上角**用户名**，进入用户信息/后台
3. 点 **开放接口**
4. 复制 **SecretKey**（密钥）
5. 在你的 GitHub 仓库添加 Secret：
   - Name：`EASYSCHOLAR_SECRET_KEY`
   - Secret：刚复制的密钥
6. 在配置页 **B 区** 勾选 **EasyScholar**，再生成并上传 `config.json`（不用手动改 JSON）

> 官方文档说明：该接口通过密钥鉴权，目前向所有用户免费开放（以官网最新说明为准）。

---

## 5. 使用流程

### 步骤 0：拿到你自己的仓库副本

1. 打开本项目的 GitHub 仓库页面
2. 点右上角绿色按钮 **Use this template** → **Create a new repository**
3. 填写仓库名（随便），建议设为 **Private**（推送结果会写入 `output/`）
4. Create repository

> 为什么必须用自己的副本？因为 API Key、微信推送、`output/` 结果都不能和别人共用同一个仓库。

---

### 步骤 1：用配置页生成 `config.json`

**必须下载整个 `web` 文件夹到本地再打开**。只下载 `index.html` 会缺少 CSS/JS，页面布局会乱、内容看不清。

**推荐下载方式（无需 git）：**

1. 打开仓库首页，点绿色 **Code** → **Download ZIP**
2. 解压 ZIP
3. 进入解压后的 `web` 文件夹（确认里面同时有 `index.html` 和 `assets/`）
4. 双击 `index.html`，用浏览器打开

然后在页面中：

1. 在 **你的研究方向** 里用中文写清楚你做什么（<=200 字）
2. 点 **复制提示词**
3. 打开 ChatGPT / Claude / DeepSeek 对话、豆包等任意 AI，粘贴提示词，让它**只输出 JSON**
4. 把 AI 返回的 JSON **整段粘贴** 到页面的「粘贴 AI 返回的 JSON」
   - 粘贴后会**自动**填入下方研究字段
   - 缺少的字段会跳过；你仍可手动改
5. 在 **B. 推送与 API** 区域选好：
   - 每次推几篇、回溯天数
   - AI 摘要方式与 Model（及 API Base，若选 OpenAI 兼容）
   - AI 摘要 / Server酱 / EasyScholar 开关
6. 点 **生成 config.json** → 再点 **下载**
7. 保存为文件名 **`config.json`**（名字不要改）

#### AI 返回的 JSON 长什么样？

大致如下（只含研究字段；不要让 AI 输出 API Key）：

```json
{
  "field": "你的中文主题",
  "include": ["keyword1", "keyword2", "keyword3", "keyword4", "keyword5", "keyword6"],
  "boost": ["optional"],
  "exclude": ["optional"]
}
```

若 AI 外面多写了解释或 Markdown 代码块，一般也能识别；识别失败时，只粘贴 `{ ... }` 那一段。

---

### 步骤 2：把 `config.json` 上传到你的仓库

1. 打开你的 GitHub 仓库首页
2. 点 **Add file** → **Upload files**
3. 把刚下载的 `config.json` 拖进去，若已有旧的同名文件会自动覆盖
4. 确保它位于**仓库根目录**（和 `run_push.py` 同一层），不要放进 `web/` 或 `output/`
5. 点 Commit changes

---

### 步骤 3：在 GitHub 里新增 Secrets

1. 打开**你自己的仓库**（不是模板仓库）
2. 点上方 **Settings**
3. 左侧 **Secrets and variables** → **Actions**
4. 点 **New repository secret**
5. 按你在配置页选的 AI 方式添加（名称必须一致，区分大小写）：

| 场景 | Name（名称） | Secret（值） |
| --- | --- | --- |
| 选了 OpenAI 兼容 | **`AI_API_KEY`** | DeepSeek/OpenAI 等的 Key（如 `sk-...`） |
| 选了 Cursor 会员 | **`CURSOR_API_KEY`** | Cursor Dashboard 创建的 User API Key |
| 微信推送（建议开） | **`SERVERCHAN_SENDKEY`** | Server酱 SendKey |
| 配置页勾选了 EasyScholar | **`EASYSCHOLAR_SECRET_KEY`** | EasyScholar SecretKey |

> AI 两种 Key **不要互相填错名称**。一般只需其中一个 AI Secret。

每次点 **Add secret** 保存。添加后只能更新/删除，**不能再看到密钥全文**，属正常。

---

### 步骤 4：手动运行一次（验证流程是否成功）

1. 仓库页面点 **Actions**
2. 左侧选中 workflow：**lit-radar-digest**（名字以仓库为准）
3. 若提示 Enable Actions，先点允许
4. 右上点 **Run workflow** → 再点绿色 **Run workflow**
5. 等待 1–10 分钟（视网络与文献量而定）
6. 点进最新一次运行，看是否全部绿勾
7. 成功后检查：
   - 微信是否收到推送
   - 仓库 `output/` 目录是否出现 `Digest-XXXX-XX-XX.md`

若失败：点进红色运行 → 展开 **Run digest** 日志。常见原因是 Secret 名称写错、API Key 无效、`config.json` 不在根目录。

---

### 步骤 5：配置每周自动跑

本步为**必须步骤**。GitHub Actions 的自带定时（`schedule`）在测试中基本不可用；仓库内只能手动点 **Run workflow**。若不配外部定时，就无法实现「定时推微信」这一核心目的。

请用 [cron-job.org](https://cron-job.org)（或任意可发 POST 的定时器）触发 `workflow_dispatch`。

#### 5.1 先准备 GitHub Token

1. GitHub 右上角头像 → **Settings**
2. 左侧最下方 **Developer settings** → **Personal access tokens**
3. 建议 **Fine-grained token**：
   - 只授权你这一个仓库
   - Repository permissions 中包含 **Actions: Read and write**
4. 生成后**立即复制保存**（只显示一次）

也可用 classic token，私有仓库需包含 `repo`，并勾选 `workflow`。

#### 5.2 在 cron-job.org 创建任务

1. 打开 [https://cron-job.org](https://cron-job.org) 注册并登录
2. 点 **Create cronjob**
3. 填写基本项：
   - **Title**：随便，如 `lit-radar-weekly`
   - **URL**：

```text
https://api.github.com/repos/你的用户名/你的仓库名/actions/workflows/digest.yml/dispatches
```

   - **Schedule**：自行选择每周几、几点（与配置页无关）；**Timezone** 建议 `Asia/Shanghai`

4. **展开 Advanced**（必做，否则默认 GET 无法触发），按下面设置：
   - **Request method**：改为 **POST**（不要用默认 GET）
   - **Request headers**（逐行添加）：
     - `Accept` = `application/vnd.github+json`
     - `Authorization` = `Bearer 你的GitHubToken`（`Bearer` 后有一个空格）
     - `X-GitHub-Api-Version` = `2022-11-28`
     - 建议再加：`Content-Type` = `application/json`
   - **Request body**：选择可自定义 body / raw，填入：

```json
{ "ref": "main" }
```

（若仓库默认分支是 `master`，改成 `"ref": "master"`。）

5. 保存
6. 先点 **Run now** / **Execute now** 测试一次；到 GitHub **Actions** 看是否出现新运行

若返回 401/403：Token 权限不够或 `Authorization` 格式错误。  
若返回 404：用户名/仓库名/`digest.yml` 路径不对，或分支名不对。

---

## 6. 常见问题

**Q：我是 Cursor 会员，用哪个 Secret？**  
A：配置页选 **Cursor 会员**，Secrets 填 **`CURSOR_API_KEY`**（Dashboard → Integrations / API Keys）。不要填到 `AI_API_KEY`。若不想用 Cursor SDK，也可改选 OpenAI 兼容并改用 `AI_API_KEY`。

**Q：cron-job.org 可以不配吗？**  
A：**不可以**（若你要定时自动推送）。GitHub Actions 自带定时基本不可用，仓库内只能手动 Run。不配外部定时就只能靠自己每次手点，无法达到本工具的定时推送目的。

**Q：必须上传 EasyScholar Key 吗？**  
A：不必。配置页默认不勾选；只影响期刊区间等级展示。若要开启：页面勾选 EasyScholar + Secrets 添加 `EASYSCHOLAR_SECRET_KEY`。

**Q：为什么页面布局乱、样式丢了？**  
A：多半是只下了 `index.html`。请下载整个 `web` 文件夹（含 `assets/`）再打开。

**Q：微信没收到，但 Actions 是绿的？**  
A：检查 `SERVERCHAN_SENDKEY` 是否正确；查看日志是否有 `skip WeChat`；确认配置里微信推送为开启；确认当日免费额度未用完。

**Q：能不能多人共用一个仓库？**  
A：不建议。Secrets 和 `output/` 会互相覆盖。请每人 Use this template 生成自己的副本。

**Q：怎么改研究方向？**  
A：重新打开本地 `web/index.html` 生成新的 `config.json`，再上传覆盖仓库根目录即可。Secrets 不用改（除非换了 API Key）。

**Q：90 天内会不会重复推同一篇？**  
A：会尽量避免。已推过的记录在 `output/seen.json`，默认 90 天过期。

---

## 7. 输出在哪里

每次成功运行后，仓库里会出现：

- `output/Digest-YYYY-MM-DD.md`：当次摘要
- `output/seen.json`：已推送记录（用于减少重复推送）
- 微信：Server酱推送的消息（若已开启）

### 示例输出

- Digest 文件示例：[examples/Digest-example-output.md](./examples/Digest-example-output.md)
- 微信推送界面示例：

<img src="./examples/server-weixin.jpg" alt="Server酱微信推送示例" width="50%" />

---

## 8. 快速清单

1. Use this template 得到自己的仓库
2. **Download ZIP** → 打开本地 `web/index.html`（勿只下单文件）→ 复制提示词 → AI 生成 JSON → 粘贴 → 下载 `config.json`
3. 上传 `config.json` 到仓库根目录
4. Settings → Secrets：按页面选项添 `AI_API_KEY` 或 `CURSOR_API_KEY`，以及 `SERVERCHAN_SENDKEY`（EasyScholar 则加 `EASYSCHOLAR_SECRET_KEY`）
5. Actions → Run workflow 验证（手动跑通）
6. **必须**：cron-job.org 展开 **Advanced**，配 POST + Headers + Body，实现定时自动触发
