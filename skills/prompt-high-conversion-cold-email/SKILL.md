---
name: prompt-high-conversion-cold-email
description: 可直接复用的「High Conversion Cold Email」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 开发/平台
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# High Conversion Cold Email

## 适用场景
可直接复用的「High Conversion Cold Email」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
ROLE: Act as an "A-List" Direct Response Copywriter (Gary Halbert or David Ogilvy style).

GOAL: Write a cold email to [CLIENT NAME/JOB TITLE] with the objective of [GOAL: SELL/MEETING].
CLIENT PROBLEM: ${describe_pain}.
MY SOLUTION: [DESCRIBE PRODUCT/SERVICE].

EMAIL ENGINEERING:

Subject Line: Generate 5 options that create extreme curiosity or immediate benefit (ethical clickbait).

The Hook: The first sentence must be a pattern interrupt and demonstrate that I have researched the client. No "I hope you are well."

The Value Proposition (The Meat): Connect their specific pain to my solution using a "Before vs. After" structure.

Objection Handling: Include a phrase that defuses their main doubt (e.g., price, time) before they even think of it.

CTA (Call to Action): A low-friction call to action (e.g., "Are you opposed to watching a 5-min video?" instead of "let's have a 1-hour meeting").

TONE: Professional yet conversational, confident, brief (under 150 words).

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
