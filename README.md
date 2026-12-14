# Lit Radar

定时检索文献，按关键词打分筛选，用你自己的 AI API 生成中文摘要，并推送到微信（Server酱）。

## 对谁有用

- 研究生 / 博士后 / PI：想每周自动看领域新文献
- 不会写代码，但会和 AI 对话的人

## 5 分钟上手

1. 打开 `web/index.html`
2. 填写研究方向（<=200字），复制提示词，交给任意 AI
3. 把 AI 返回的 JSON 粘回网页，下载 `config.json`
4. 在 GitHub 对本仓库点 **Use this template**（或 Fork），得到你自己的仓库副本
5. 上传 `config.json`；Secrets 填 `AI_API_KEY`、`SERVERCHAN_SENDKEY`；用 cron-job.org 定时触发 Actions

## 为什么要有自己的仓库副本？

不能让所有人共用同一个仓库跑任务：

- 每个人的 `AI_API_KEY` 不能公开共享
- 每个人的推送结果（`output/`）不能互相覆盖

因此最佳体验是：你把仓库设为 **Template**，用户一键生成自己的副本（不用从零搭）。

## AI API

默认支持 OpenAI 兼容接口（OpenAI / DeepSeek / 多数国内兼容服务）。

```json
{
  "ai": {
    "provider": "openai_compatible",
    "api_base": "https://api.openai.com/v1",
    "api_key_env": "AI_API_KEY",
    "model": "gpt-4o-mini"
  }
}
```

## 输出

- `output/Digest-YYYY-MM-DD.md`
- `output/seen.json`（90 天内已推送不重复）

## 说明

- GitHub 自带定时不稳，建议外部 cron 触发 `workflow_dispatch`
- EasyScholar 默认关闭

