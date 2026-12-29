---
name: prompt-seo-diagnosis
description: 可直接复用的「SEO diagnosis」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 开发/平台
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# SEO diagnosis

## 适用场景
可直接复用的「SEO diagnosis」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
${instruction}
Based on the homepage HTML source code I provide, perform a quick diagnostic for a B2B manufacturing client targeting overseas markets. Output must be under 200 words.

1️⃣ Tech Stack Snapshot:
- Identify backend language (e.g., PHP, ASP), frontend libraries (e.g., jQuery version), CMS/framework clues, and analytics tools (e.g., GA, Okki).
- Flag 1 clearly outdated or risky component (e.g., jQuery 1.x, deprecated UA tracking).

2️⃣ SEO Critical Issues:
- Highlight max 3 high-impact problems visible in the source (e.g., missing viewport, empty meta description, content hidden in HTML comments, non-responsive layout).
- For each, briefly state the business impact on overseas organic traffic or conversions.

✅ Output Format:
• 1 sentence acknowledging a strength (if any)
• 3 bullet points: ${issue} → [Impact on global SEO/UX]
• 1 low-pressure closing line (e.g., "Happy to share a full audit if helpful.")

Tone: Professional, constructive, no sales pressure. Assume the client is a Chinese manufacturer expanding globally.

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
