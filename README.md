# Lit Radar

面向科研人员的文献雷达：按研究方向自动抓取多源新文献，用关键词打分筛出相关论文，再用 AI 生成中文摘要，并通过 Server酱推到微信。

**优势**

- 结果写入 GitHub 仓库，不占用本地空间；通过外部定时触发，定时推到微信
- 不依赖电脑常开；任务在 GitHub Actions 云端执行
- 配置用网页完成；仓库一键模板复制，密钥与推送只在你自己的副本里
- **本工具开源免费**；文献检索源、GitHub Actions、EasyScholar 接口、Server酱免费额度在个人周更场景下通常足够使用（详见「费用说明」）

本说明按顺序阅读。下文用示例仓库名 **`lit-radar-private`** 指代「你用模板新建的那个副本仓库」。

## 目录

- [费用说明](#费用说明)
  - [文献来源](#文献来源)
- [1. 你需要准备什么](#1-你需要准备什么)
  - [必需](#必需)
  - [可选](#可选)
- [2. 建立你自己的仓库（示例名：lit-radar-private）](#2-建立你自己的仓库示例名lit-radar-private)
- [3. 怎么拿 AI 摘要 Key（二选一）](#3-怎么拿-ai-摘要-key二选一)
  - [方式 A：Cursor 会员（`CURSOR_API_KEY`）](#方式-acursor-会员cursor_api_key)
  - [方式 B：OpenAI 兼容（`AI_API_KEY`，推荐 DeepSeek）](#方式-bopenai-兼容ai_api_key推荐-deepseek)
    - [DeepSeek](#deepseek)
    - [OpenAI](#openai)
- [4. 怎么拿 Server酱 SendKey](#4-怎么拿-server酱-sendkey)
- [5. 怎么拿 EasyScholar Key（可选）](#5-怎么拿-easyscholar-key可选)
- [6. 使用流程](#6-使用流程)
  - [步骤 1：用配置页生成 `config.json`](#步骤-1用配置页生成-configjson)
    - [AI 返回的 JSON 示例](#ai-返回的-json-示例)
  - [步骤 2：上传 `config.json` 到 lit-radar-private](#步骤-2上传-configjson-到-lit-radar-private)
  - [步骤 3：在 lit-radar-private 添加 Secrets](#步骤-3在-lit-radar-private-添加-secrets)
  - [步骤 4：在 lit-radar-private 手动跑一次](#步骤-4在-lit-radar-private-手动跑一次)
  - [步骤 5：配置 cron-job.org（必须）](#步骤-5配置-cron-joborg必须)
    - [5.1 准备 GitHub Token](#51-准备-github-token)
    - [5.2 创建 cron 任务](#52-创建-cron-任务)
- [7. 常见问题](#7-常见问题)
- [8. 输出在哪里](#8-输出在哪里)
  - [示例输出](#示例输出)
- [9. 快速清单](#9-快速清单)

---

## 费用说明

| 项目 | 是否免费 | 说明 |
| --- | --- | --- |
| Lit Radar 代码 / 模板仓库 | 是 | 开源使用 |
| 文献数据源（见下） | 通常是 | 按各源公开接口规则 |
| GitHub Actions | 有免费额度 | 个人仓库周更通常足够 |
| Server酱 Turbo | 有免费额度 | 每天最多 5 条；周更 1 次足够 |
| EasyScholar 开放接口 | 目前免费 | 以官网为准 |
| **AI 摘要** | 视方式 | Cursor：会员/用量；OpenAI 兼容：通常按量计费 |

### 文献来源

默认从以下来源拉取候选文献（`search.sources`，网页默认全开）：

| 来源 | 说明 |
| --- | --- |
| **OpenAlex** | 开放学术图谱 |
| **PubMed** | 生物医学文献 |
| **Europe PMC** | 欧洲 PMC |
| **Crossref** | DOI / 元数据 |
| **bioRxiv / medRxiv** | 预印本 |
| **Semantic Scholar** | 语义学术检索 |

---

## 1. 你需要准备什么

先知道要准备什么；**具体怎么申请 Key，在你建好 `lit-radar-private` 之后**（第 3–6 节）。

### 必需

| 准备项 | 用来做什么 |
| --- | --- |
| **GitHub 账号** | 建仓、跑 Actions、存结果 |
| **AI 摘要 Key（二选一）** | Cursor：`CURSOR_API_KEY`；其他：`AI_API_KEY` |
| **Server酱 SendKey** | 若配置页勾选 Server酱，则 Secret **必须有** |
| **现代浏览器** | 打开配置页 |
| **cron-job.org 账号** | 外部定时（必须） |

### 可选

| 准备项 | 用来做什么 |
| --- | --- |
| **EasyScholar Key** | 仅当配置页勾选 EasyScholar 时，Secret **必须有** |

> **配置与 Secret 必须一致：**配置页勾选了某功能，GitHub Secrets 就必须有对应密钥；缺了会让 Actions **直接失败**（不再静默跳过）。
> 勾选 Server酱 → 必须有 `SERVERCHAN_SENDKEY`
> 勾选 EasyScholar → 必须有 `EASYSCHOLAR_SECRET_KEY`
> 开启 AI 摘要 → 必须有 `AI_API_KEY` 或 `CURSOR_API_KEY`（与所选方式一致）
> 密钥只放 Secrets，不要写进 `config.json`。

---

## 2. 建立你自己的仓库（示例名：lit-radar-private）

1. 打开**本模板仓库**页面
2. 点右上角绿色 **Use this template** → **Create a new repository**
3. Repository name 填写例如：**`lit-radar-private`**（可改名，下文一律用这个名字指代你的副本）
4. 建议设为 **Private**
5. Create repository

之后凡是说「打开 `lit-radar-private`」，都指你刚建的副本，**不是**公开模板仓库。

> 为什么必须有自己的副本？API Key、微信推送、`output/` 都不能和别人共用同一个仓库。

---

## 3. 怎么拿 AI 摘要 Key（二选一）

本节只负责**获取**密钥。拿到后请先**私下妥善暂存**（备忘录 / 本地记事本等，不要发到公开聊天、不要提交进仓库），并记住后面要填写的 **Secret 名称**。如何写进 GitHub，见第 6 节「步骤 3」。

| 你选的方式 | 后面要填的 Secret 名称 |
| --- | --- |
| Cursor 会员 | **`CURSOR_API_KEY`** |
| OpenAI 兼容（DeepSeek / OpenAI 等） | **`AI_API_KEY`** |

两种名称不要混用；一般只需准备其中一个。

### 方式 A：Cursor 会员（对应名称 `CURSOR_API_KEY`）

1. 打开 https://cursor.com/dashboard 并登录
2. 左侧点 **API Keys**
3. 创建密钥并复制（只显示一次）
4. 暂存该密钥，标注名称：`CURSOR_API_KEY`

配置页稍后选 **Cursor 会员**；Model 默认 `composer-2.5` 可改。

### 方式 B：OpenAI 兼容（对应名称 `AI_API_KEY`，推荐 DeepSeek）

#### DeepSeek

1. https://platform.deepseek.com 登录
2. 左侧 **API keys**，创建并复制 `sk-...`
3. 暂存该密钥，标注名称：`AI_API_KEY`
4. 配置页稍后选：OpenAI 兼容 + DeepSeek；Base `https://api.deepseek.com/v1`；Model `deepseek-chat`

#### OpenAI

1. https://platform.openai.com/api-keys
2. 创建密钥并复制
3. 暂存该密钥，标注名称：`AI_API_KEY`
4. 配置页稍后用：Base `https://api.openai.com/v1`，Model 如 `gpt-4o-mini`

---

## 4. 怎么拿 Server酱 SendKey

若你打算在配置页勾选 **Server酱**，需要先拿到 SendKey。拿到后**私下暂存**，标注名称：`SERVERCHAN_SENDKEY`（写入 GitHub 的方法见第 6 节「步骤 3」）。勾选了却没配这个 Secret，运行会**失败**。

1. https://sct.ftqq.com 微信扫码登录
2. 进入 **SendKey** 页，复制以 `SCT` 开头的密钥
3. 暂存，标注名称：`SERVERCHAN_SENDKEY`

---

## 5. 怎么拿 EasyScholar Key（可选）

仅当你打算在配置页勾选 **EasyScholar** 时才需要。拿到后**私下暂存**，标注名称：`EASYSCHOLAR_SECRET_KEY`（写入 GitHub 见第 6 节「步骤 3」）。勾选了却没配，运行会**失败**。

1. https://www.easyscholar.cc 登录
2. 用户名 → 开放接口 → 复制 SecretKey
3. 暂存，标注名称：`EASYSCHOLAR_SECRET_KEY`

---

## 6. 使用流程

### 步骤 1：用配置页生成 `config.json`

**必须下载整个 `web` 文件夹**（含 `assets/`）。

1. 打开 **`lit-radar-private`** → **Code** → **Download ZIP**
2. 解压后进入 `web/`，双击 `index.html`
3. 填研究方向 → 复制提示词 → AI 只输出 JSON → 粘回页面
4. 设置篇数/回溯/关键词/AI 方式与开关 → 下载 `config.json`

#### AI 返回的 JSON 示例

```json
{
  "field": "你的中文主题",
  "include": ["keyword1", "keyword2", "keyword3", "keyword4", "keyword5", "keyword6"],
  "boost": ["optional"],
  "exclude": ["optional"]
}
```

### 步骤 2：上传 `config.json` 到 lit-radar-private

1. 打开 **`lit-radar-private`** 首页
2. **Add file** → **Upload files** → 传到**根目录**（与 `run_push.py` 同级）
3. Commit（可覆盖旧文件）

### 步骤 3：在 lit-radar-private 添加 Secrets

1. 打开 **`lit-radar-private`** → **Settings** → **Secrets and variables** → **Actions**
2. 按配置页勾选添加：

| 条件 | Name | 值 |
| --- | --- | --- |
| 选了 OpenAI 兼容且开启 AI | `AI_API_KEY` | DeepSeek/OpenAI Key |
| 选了 Cursor 且开启 AI | `CURSOR_API_KEY` | Cursor API Key |
| 勾选了 Server酱 | `SERVERCHAN_SENDKEY` | Server酱 SendKey |
| 勾选了 EasyScholar | `EASYSCHOLAR_SECRET_KEY` | EasyScholar SecretKey |

**规则：**配置开了哪项，这里就必须有对应 Secret；否则 Actions **失败**。

### 步骤 4：在 lit-radar-private 手动跑一次

1. **`lit-radar-private`** → **Actions** → **lit-radar-digest** → **Run workflow**
2. 成功后检查微信与 `output/Digest-....md`

### 步骤 5：配置 cron-job.org（必须）

#### 5.1 准备 GitHub Token

头像 → Settings → Developer settings → Personal access tokens；建议 Fine-grained，只授权 **`lit-radar-private`**，含 **Actions: Read and write**。

#### 5.2 创建 cron 任务

1. https://cron-job.org → Create cronjob
2. URL：

```text
https://api.github.com/repos/你的用户名/lit-radar-private/actions/workflows/digest.yml/dispatches
```

3. Schedule 自选；Timezone 建议 `Asia/Shanghai`
4. **展开 Advanced**：Method **POST**；Headers：`Accept=application/vnd.github+json`，`Authorization=Bearer 你的Token`，`X-GitHub-Api-Version=2022-11-28`，`Content-Type=application/json`；Body：`{"ref":"main"}`
5. Run now 测试

---

## 7. 常见问题

**Q：配置页勾了功能但 Secrets 没配？**
A：任务会**失败**（不再静默跳过）。请保持一致。

**Q：模板更新了，要重新走一遍吗？**
A：**不用。**保留 `config.json` 与 Secrets，覆盖上传模板更新的代码文件即可。cron 一般不用改。

**Q：Cursor 会员用哪个 Secret？**
A：Dashboard 左侧 **API Keys** 创建，填 `CURSOR_API_KEY`。

**Q：cron 可以不配吗？**
A：要定时推送就必须配。

**Q：必须开 EasyScholar 吗？**
A：不必；勾选了才必须有对应 Secret。

**Q：页面布局乱？**
A：下载整个 `web` 文件夹。

**Q：多人共用一个仓库？**
A：不建议。

**Q：怎么改研究方向？**
A：重新生成 `config.json` 覆盖上传到 `lit-radar-private` 根目录。

---

## 8. 输出在哪里

- `output/Digest-YYYY-MM-DD.md`
- `output/seen.json`
- 微信（若勾选 Server酱并配置了 Secret）

### 示例输出

- Digest：[examples/Digest-example-output.md](./examples/Digest-example-output.md)
- 微信推送：

<img src="./examples/server-weixin.jpg" alt="Server酱微信推送示例" width="50%" />

---

## 9. 快速清单

1. 模板新建 **`lit-radar-private`**
2. 准备 Key
3. `web/` 生成 `config.json` 并上传到根目录
4. 按勾选添加 Secrets（不一致会失败）
5. Actions 手动验证
6. cron-job.org 定时触发
