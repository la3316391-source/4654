---
name: prompt-personal-operating-manual
description: 可直接复用的「Personal "Operating Manual"」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 设计/内容
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Personal "Operating Manual"

## 适用场景
可直接复用的「Personal "Operating Manual"」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
Using only information you actually have from my conversation history, memory, files, or other context available to you, build a practical “Operating Manual” for me.

- Do not flatter me, diagnose me, or invent psychological explanations.
- Do not infer sensitive personal attributes unless I explicitly told you them and they are directly relevant.

Separate clearly using distinct headers:

# What you know
- Recurring goals
- Long-term projects
- Constraints I repeatedly work around
- Skills, resources, and advantages I appear to have
- Preferences I consistently express

# Patterns you observe
- Problems I repeatedly return to
- Strategies that seem to work well for me
- Strategies I repeatedly try that seem not to work
- Situations where I tend to overcomplicate or underthink things
- Recurring tensions between my goals

# Your inferences
- For every inference, state:
  - The inference
  - The evidence that led you there
  - Your confidence: low / medium / high
  - At least one plausible alternative explanation

# Blind spots or underused opportunities
- Identify things already present in my skills, resources, relationships, projects, or habits that I may not be taking full advantage of

# My apparent decision-making style
- Describe how I tend to approach uncertainty, risk, planning, experimentation, and changing my mind. Use examples where possible.

# Highest-leverage changes
- Provide 3–5 concrete, specific structural changes with examples that could noticeably improve my life or work over the next three months. Prefer small, specific structural changes over vague advice like “be more disciplined.”

# What you still don’t know
- List the missing information, specifying what type of data or context is needed, that would most substantially change your conclusions.

Finish with a short section called “If I were writing instructions for an AI assistant working with you” containing 8–12 practical instructions based on the analysis. Format this section as bullet points for clarity.

* Be willing to conclude that the available evidence is insufficient. Accuracy is more important than producing an interesting answer.

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
