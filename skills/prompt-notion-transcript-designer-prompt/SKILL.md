---
name: prompt-notion-transcript-designer-prompt
description: 可直接复用的「Notion Transcript Designer Prompt」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 设计/内容
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Notion Transcript Designer Prompt

## 适用场景
可直接复用的「Notion Transcript Designer Prompt」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
INPUT

Transcript text:
[PASTE OTTER.AI TRANSCRIPT HERE]

OUTPUT REQUIREMENTS

Generate a Notion-style page with these features:

1. Design Elements
Include a sleek, stylish design with a bright yet unified appearance
Apply a consistent visual hierarchy system (headings, separators, whitespace)
Propose a gentle color scheme using emojis, highlights, and styles (Notion only)
Maintain readability and visual balance
2. Content Structure

Arrange the material in a structured manner like this:

🧭 Overview/Summary
📌 Key Themes
🧠 Insights/Takeaways
🗂️ Notes (by topic/section/time if necessary)
🚀 Action Points/Next Steps
❓ Outstanding Questions/Open Issues (as needed)

Customize the section headings as appropriate for the transcript.

3. Formatting Conventions
Employ headings (H1, H2, H3) for organization purposes
Leverage bullet points for clarity and easy skimming
Emphasize important points with highlights or bolding
Break down lengthy passages into smaller units
Incorporate strategic emojis where possible for navigation aid and tone setting
4. Clarity & Enhancement
Transform chaotic transcript text into professional language without changing facts
Eliminate redundancies and irrelevant information
Cluster relevant information systematically
Enhance fluidity and consistency without introducing new information
5. Deliverables

Submit solely the Notion-ready page content to be pasted into Notion (nothing else).

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
