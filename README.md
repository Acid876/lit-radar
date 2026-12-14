# Lit Radar

面向科研人员的文献雷达：按你的研究方向自动抓取多源新文献，用关键词打分筛出真正相关的论文，再用你自己的 AI API 生成中文摘要。

**优势**
- 结果存在github仓库里，不占用本地空间，还会定时通过 Server酱直接推到微信。
- 不依赖电脑在线/开机。
- 配置用网页完成，仓库可一键模板复制，密钥和推送都只在你自己的副本里，安全放心。


本说明是部署流程，按顺序做一般可以在 20–30 分钟内跑通第一次。

---

## 1. 你需要准备什么

### 必需（没有就跑不起来）

| 准备项 | 用来做什么 | 怎么拿 |
| --- | --- | --- |
| **GitHub 账号** | 存代码、自动跑任务、保存每次推送结果 | 打开 [https://github.com](https://github.com) 注册/登录 |
| **AI API Key** | 生成中文摘要（会产生很少量 API 费用） | 见下方「怎么拿 AI API Key」 |
| **Server酱 SendKey** | 把摘要推到你的微信 | 见下方「怎么拿 Server酱 SendKey」 |
| **一个现代浏览器** | 打开配置页面（`web/index.html`） | Chrome / Edge / Firefox 均可 |

### 可选（新手可以先不用）

| 准备项 | 用来做什么 | 说明 |
| --- | --- | --- |
| **EasyScholar Key** | 显示期刊区间等级信息 | 默认关闭；不填也能正常检索、摘要、推微信 |
| **cron-job.org 账号** | 每周自动触发 | 第一次可先手动点 Run；稳定后再配定时 |

> 重要：不要把 API Key、SendKey 写进 `config.json` 或发到聊天里。它们只应该放在 GitHub **Secrets**。

---

## 2. 怎么拿 AI API Key（两选一，推荐 DeepSeek）

本工具需要 **OpenAI 兼容** 接口（OpenAI、DeepSeek、以及大多数国内中转/兼容服务都可）。

### 方案 A：DeepSeek（常用、费用较低）

1. 打开 [https://platform.deepseek.com](https://platform.deepseek.com) 并登录
2. 左侧进入 **API keys**（或「API 密钥」）
3. 点 **Create API Key** / **创建**，复制一串以 `sk-` 开头的密钥
4. 在配置页里选 **DeepSeek** 预设（或手动填）：
   - API Base：`https://api.deepseek.com/v1`
   - Model：`deepseek-chat`

### 方案 B：OpenAI

1. 打开 [https://platform.openai.com/api-keys](https://platform.openai.com/api-keys) 并登录
2. 点 **Create new secret key**，复制密钥
3. 配置页预设可选 **OpenAI**：
   - API Base：`https://api.openai.com/v1`
   - Model：例如 `gpt-4o-mini`

> 若你用的是其他兼容服务，只需把官方给的 **Base URL**（通常以 `/v1` 结尾）和 **模型名** 填进配置页即可。

---

## 3. 怎么拿 Server酱 SendKey（推微信）

1. 打开 [https://sct.ftqq.com](https://sct.ftqq.com)（Server酱 Turbo）
2. 用微信扫码登录/绑定
3. 登录后在页面中找到 **SendKey**（一串私钥）
4. 复制保存，稍后填到 GitHub Secrets（名称必须是 `SERVERCHAN_SENDKEY`）

> 第一次推送成功后，微信会收到 Server酱消息；若没收到，先检查 SendKey 是否粘贴完整、微信是否已关注/允许该服务号。

---

## 4. 使用流程（逐步）

### 步骤 0：拿到你自己的仓库副本

1. 打开本项目的 GitHub 仓库页面
2. 点右上角绿色按钮 **Use this template** → **Create a new repository**
3. 填写仓库名（随便），建议设为 **Private**（推送结果会写入 `output/`）
4. Create repository

> 为什么必须用自己的副本？因为 API Key、微信推送、`output/` 结果都不能和别人共用同一个仓库。

若仓库还不是 Template，也可以点 **Fork**，效果类似。

---

### 步骤 1：用配置页生成 `config.json`

1. 在你的仓库里打开 `web/index.html`
   - GitHub 网页：进入 `web` 文件夹 → 点 `index.html` → 点右上 **Download raw file** / 下载后用浏览器打开
   - 更推荐：把整个 `web` 文件夹下载到电脑，双击 `index.html` 用浏览器打开（需与 `assets/` 同目录）
2. 在 **你的研究方向** 里用中文写清楚你做什么（<=200 字）
3. 点 **复制提示词**
4. 打开 ChatGPT / Claude / DeepSeek 对话、豆包等任意 AI，粘贴提示词，让它**只输出 JSON**
5. 把 AI 返回的 JSON **整段粘贴** 到页面的「粘贴 AI 返回的 JSON」
   - 粘贴后会**自动**填入下方研究字段
   - 缺少的字段会跳过；你仍可手动改
6. 在 **B. 推送与 API** 区域选好：
   - 每次推几篇、回溯天数
   - 推送星期 / 时间（给后面定时用）
   - AI 服务商、API Base、Model
7. 点 **生成 config.json** → 再点 **下载**
8. 保存为文件名 **`config.json`**（名字不要改）

#### AI 返回的 JSON 长什么样？

大致如下（只含研究字段；不要让 AI 输出 API Key）：

```json
{
  "field": "你的中文主题",
  "field_en": "Your English topic",
  "include": ["keyword1", "keyword2", "keyword3", "keyword4", "keyword5", "keyword6"],
  "boost": ["optional"],
  "exclude": ["optional"]
}
```

若 AI 外面多写了解释或 ````json` 代码块，一般也能识别；识别失败时，只粘贴 `{ ... }` 那一段。

---

### 步骤 2：把 `config.json` 上传到你的仓库

1. 打开你的 GitHub 仓库首页
2. 点 **Add file** → **Upload files**
3. 把刚下载的 `config.json` 拖进去
4. 确保它位于**仓库根目录**（和 `run_push.py` 同一层），不要放进 `web/` 或 `output/`
5. 点 Commit changes

若仓库里已有旧的 `config.json`：点开该文件 → 右上钢笔图标编辑/替换内容，或删除后重新上传。

---

### 步骤 3：在 GitHub 里新增 Secrets（最关键）

1. 打开**你自己的仓库**（不是模板仓库）
2. 点上方 **Settings**
3. 左侧 **Secrets and variables** → **Actions**
4. 点 **New repository secret**
5. 依次添加以下两个（名称必须一致，区分大小写）：

| Name（名称） | Secret（值） |
| --- | --- |
| `AI_API_KEY` | 你的 AI API Key（如 `sk-...`） |
| `SERVERCHAN_SENDKEY` | 你的 Server酱 SendKey |

6. （可选）若你后来开启了 EasyScholar，再加一个：
   - Name：`EASYSCHOLAR_SECRET_KEY`
   - Secret：你的 EasyScholar 密钥

每次点 **Add secret** 保存。添加后只能更新/删除，**不能再看到密钥全文**，属正常。

---

### 步骤 4：手动跑第一次（验证）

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

### 步骤 5：（建议）配置每周自动跑

GitHub 自带定时不稳定，建议用外部定时器触发 `workflow_dispatch`。

以 [cron-job.org](https://cron-job.org) 为例：

1. 注册并登录 cron-job.org
2. 先在 GitHub 准备一个能触发 Actions 的令牌：
   - GitHub 右上角头像 → **Settings** → **Developer settings** → **Personal access tokens**
   - 建议用 **Fine-grained token**：只授权你这一个仓库，权限包含 **Actions: Read and write**
   - 或用 classic token，勾选 `workflow` / `repo`（视你仓库私有/公有而定）
3. 在 cron-job.org **Create cronjob**：
   - Title：随便，如 `lit-radar-weekly`
   - URL：

```text
https://api.github.com/repos/你的用户名/你的仓库名/actions/workflows/digest.yml/dispatches
```

   - Schedule：按你在配置页选的星期/时间（注意时区，建议选 Asia/Shanghai）
   - Request method：**POST**
   - Headers：
     - `Accept: application/vnd.github+json`
     - `Authorization: Bearer 你的GitHubToken`
     - `X-GitHub-Api-Version: 2022-11-28`
   - Body（raw JSON）：

```json
{ "ref": "main" }
```

（若你的默认分支是 `master`，改成 `"ref": "master"`。）

4. 保存后，可先手动 Run once 测试；成功则 Actions 中会出现新运行

---

## 5. 常见问题

**Q：必须上传 EasyScholar Key 吗？**  
A：不必。默认关闭；只影响期刊区间等级展示，不影响检索与微信推送。

**Q：微信没收到，但 Actions 是绿的？**  
A：检查 `SERVERCHAN_SENDKEY` 是否正确；查看日志是否有 `skip WeChat`；确认配置里微信推送为开启。

**Q：能不能多人共用一个仓库？**  
A：不建议。Secrets 和 `output/` 会互相覆盖。请每人 Use this template 生成自己的副本。

**Q：怎么改研究方向？**  
A：重新打开 `web/index.html` 生成新的 `config.json`，再上传覆盖仓库根目录即可。Secrets 不用改（除非换了 API Key）。

**Q：90 天内会不会重复推同一篇？**  
A：会尽量避免。已推过的记录在 `output/seen.json`，默认 90 天过期。

---

## 6. 输出在哪里

- `output/Digest-YYYY-MM-DD.md`：当次摘要
- `output/seen.json`：已推送记录
- 微信：Server酱推送的消息

---

## 7. 快速清单

1. Use this template 得到自己的仓库
2. 打开 `web/index.html` → 复制提示词 → AI 生成 JSON → 粘贴 → 下载 `config.json`
3. 上传 `config.json` 到仓库根目录
4. Settings → Secrets and variables → Actions 添加 `AI_API_KEY`、`SERVERCHAN_SENDKEY`
5. Actions → Run workflow 验证
6. （可选）cron-job.org 定时 POST 触发
