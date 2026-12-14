# Lit Radar

面向科研人员的文献雷达：按研究方向自动抓取多源新文献，用关键词打分筛出相关论文，再用 AI 生成中文摘要，并通过 Server酱推到微信。

**优势**

- 结果写入 GitHub 仓库，不占用本地空间；通过外部定时触发，定时推到微信
- 不依赖电脑常开；任务在 GitHub Actions 云端执行
- 配置用网页完成；仓库一键模板复制，密钥与推送只在你自己的副本里
- **本工具开源免费**；文献检索源、GitHub Actions、EasyScholar 接口、Server酱免费额度在个人周更场景下通常足够使用（详见「费用说明」）

本说明按顺序阅读。下文用示例仓库名 **`lit-radar-private`** 指代「你用模板新建的那个副本仓库」。

## 目录

- [一、费用说明与文献来源](#一费用说明与文献来源)
  - [费用说明](#费用说明)
  - [文献来源](#文献来源)
- [二、快速开始](#二快速开始)
  - [1. 拥有一个 GitHub 账号](#1-拥有一个-github-账号)
  - [2. 建立自己的仓库（示例名：lit-radar-private）](#2-建立自己的仓库示例名lit-radar-private)
  - [3. 用配置页生成 config.json](#3-用配置页生成-configjson)
  - [4. 上传 config.json 到 lit-radar-private](#4-上传-configjson-到-lit-radar-private)
  - [5. 在 lit-radar-private 添加 Secrets](#5-在-lit-radar-private-添加-secrets)
  - [6. 在 lit-radar-private 手动跑一次测试](#6-在-lit-radar-private-手动跑一次测试)
  - [7. 配置 cron-job.org 进行按时推送](#7-配置-cron-joborg-进行按时推送)
  - [8. 输出位置与示例](#8-输出位置与示例)
- [三、常见问题](#三常见问题)

---

## 一、费用说明与文献来源

### 费用说明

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

## 二、快速开始

### 1. 拥有一个 GitHub 账号

没有账号先到 https://github.com 注册。后续建仓、Actions、存结果都依赖它。

### 2. 建立自己的仓库（示例名：lit-radar-private）

1. 打开**本模板仓库**页面
2. 点右上角绿色 **Use this template** → **Create a new repository**
3. Repository name 填写例如：**`lit-radar-private`**（可改名，下文一律用这个名字指代你的副本）
4. 建议设为 **Private**
5. Create repository

之后凡是说「打开 `lit-radar-private`」，都指你刚建的副本，**不是**公开模板仓库。

> 为什么必须有自己的副本？API Key、微信推送、`output/` 都不能和别人共用同一个仓库。

### 3. 用配置页生成 config.json

**必须下载整个 `web` 文件夹**（含 `assets/`）。

1. 打开 **`lit-radar-private`** → **Code** → **Download ZIP**
2. 解压后进入 `web/`，双击 `index.html`
3. 填研究方向 → 复制提示词 → AI 只输出 JSON → 粘回页面
4. 设置篇数/回溯/关键词/AI 方式与开关 → 下载 `config.json`

AI 返回的 JSON 示例：

```json
{
  "field": "你的中文主题",
  "include": ["keyword1", "keyword2", "keyword3", "keyword4", "keyword5", "keyword6"],
  "boost": ["optional"],
  "exclude": ["optional"]
}
```

### 4. 上传 config.json 到 lit-radar-private

1. 打开 **`lit-radar-private`** 首页
2. **Add file** → **Upload files** → 传到**根目录**（与 `run_push.py` 同级）
3. Commit（可覆盖旧文件）

### 5. 在 lit-radar-private 添加 Secrets

按你在配置页勾选的功能，**获得一个 Key，就立刻添加一个 Secret**。不要把密钥写进 `config.json`。

> **配置与 Secret 必须一致：**配置页勾选了某功能，这里就必须有对应 Secret；缺了会让 Actions **直接失败**（不再静默跳过）。
> - 开启 AI 摘要 → 必须有 `AI_API_KEY` 或 `CURSOR_API_KEY`（与所选方式一致）
> - 勾选 Server酱 → 必须有 `SERVERCHAN_SENDKEY`
> - 勾选 EasyScholar → 必须有 `EASYSCHOLAR_SECRET_KEY`

添加入口：打开 **`lit-radar-private`** → **Settings** → **Secrets and variables** → **Actions** → **New repository secret**。

#### 5.1 AI 摘要 Key（二选一）

| 你选的方式 | Secret 名称 |
| --- | --- |
| Cursor 会员 | **`CURSOR_API_KEY`** |
| OpenAI 兼容（DeepSeek / OpenAI 等） | **`AI_API_KEY`** |

两种名称不要混用；一般只需准备其中一个。

**方式 A：Cursor 会员（`CURSOR_API_KEY`）**

1. 打开 https://cursor.com/dashboard 并登录
2. 左侧点 **API Keys**
3. 创建密钥并复制（只显示一次）
4. 在 Secrets 中添加：Name = `CURSOR_API_KEY`，Value = 刚获得的密钥

配置页选 **Cursor 会员**；Model 默认 `composer-2.5` 可改。

**方式 B：OpenAI 兼容（`AI_API_KEY`，推荐 DeepSeek）**

DeepSeek：

1. https://platform.deepseek.com 登录
2. 左侧 **API keys**，创建并复制 `sk-...`
3. 在 Secrets 中添加：Name = `AI_API_KEY`，Value = 刚获得的密钥
4. 配置页选：OpenAI 兼容 + DeepSeek；Base `https://api.deepseek.com/v1`；Model `deepseek-chat`

OpenAI：

1. https://platform.openai.com/api-keys
2. 创建密钥并复制
3. 在 Secrets 中添加：Name = `AI_API_KEY`，Value = 刚获得的密钥
4. 配置页用：Base `https://api.openai.com/v1`，Model 如 `gpt-4o-mini`

#### 5.2 Server酱 SendKey（勾选了才需要）

1. https://sct.ftqq.com 微信扫码登录
2. 进入 **SendKey** 页，复制以 `SCT` 开头的密钥
3. 在 Secrets 中添加：Name = `SERVERCHAN_SENDKEY`，Value = 刚获得的密钥

勾选了 Server酱却没配这个 Secret，运行会**失败**。

#### 5.3 EasyScholar Key（可选；勾选了才需要）

1. https://www.easyscholar.cc 登录
2. 用户名 → 开放接口 → 复制 SecretKey
3. 在 Secrets 中添加：Name = `EASYSCHOLAR_SECRET_KEY`，Value = 刚获得的密钥

勾选了 EasyScholar 却没配，运行会**失败**。

### 6. 在 lit-radar-private 手动跑一次测试

1. **`lit-radar-private`** → **Actions** → **lit-radar-digest** → **Run workflow**
2. 成功后检查微信与 `output/Digest-....md`

### 7. 配置 cron-job.org 进行按时推送

#### 7.1 准备 GitHub Token

头像 → Settings → Developer settings → Personal access tokens；建议 Fine-grained，只授权 **`lit-radar-private`**，含 **Actions: Read and write**。

#### 7.2 创建 cron 任务

1. https://cron-job.org → Create cronjob
2. URL：

```text
https://api.github.com/repos/你的用户名/lit-radar-private/actions/workflows/digest.yml/dispatches
```

3. Schedule 自选；Timezone 建议 `Asia/Shanghai`
4. **展开 Advanced**：Method **POST**；Headers：`Accept=application/vnd.github+json`，`Authorization=Bearer 你的Token`，`X-GitHub-Api-Version=2022-11-28`，`Content-Type=application/json`；Body：`{"ref":"main"}`
5. Run now 测试

### 8. 输出位置与示例

- `output/Digest-YYYY-MM-DD.md`
- `output/seen.json`
- 微信（若勾选 Server酱并配置了 Secret）

示例：

- Digest：[examples/Digest-example-output.md](./examples/Digest-example-output.md)
- 微信推送：

<img src="./examples/server-weixin.jpg" alt="Server酱微信推送示例" width="50%" />

---

## 三、常见问题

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
