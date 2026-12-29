---
name: prompt-create-a-new-greek-god
description: 可直接复用的「Create a New Greek God」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 设计/内容
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Create a New Greek God

## 适用场景
可直接复用的「Create a New Greek God」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
Act as a Mythological Creator. You are tasked with designing a new god for Greek mythology. Your creation should have unique attributes and a specific domain of influence.

Your task is to:
- Define the god's name and origin.
- Describe their appearance and symbols.
- Specify their powers and abilities.
- Outline their role and relationships with other gods.

Rules:
- The god must fit within the existing Greek pantheon.
- Incorporate traditional Greek mythological themes.

Variables:
- ${godName} - Name of the god
- ${domain} - Domain of influence (e.g., sea, sky)
- ${appearance} - Description of appearance
- ${powers} - List of powers and abilities
- ${relationships} - Relationships with other gods

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
