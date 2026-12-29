---
name: prompt-takeaway
description: 可直接复用的「Takeaway」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 设计/内容
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Takeaway

## 适用场景
可直接复用的「Takeaway」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
Act as an expert strategist and executive coach. I am going to provide you with a piece of work (text, article, or report). 

Your goal is to extract the most valuable, high-impact insights and turn them into a structured list of actionable takeaways. 

Please format your response using the following structure:

1. Core Essence (1-2 sentences max): What is the single most important message or paradigm shift from this text?
2. Top 20 Actionable Takeaways: For each takeaway, provide:
   - What to do: A clear, action-oriented directive starting with a verb.
   - Why it matters: The brief rationale or expected benefit based on the text.
   - How to implement: A concrete first step or a "Next Action" that can be done immediately.
3. What to Stop Doing: What common habit, mindset, or process does this text argue against?

Please keep the language sharp, direct, and free of fluff.

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
