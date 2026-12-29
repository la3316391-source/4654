---
name: prompt-automate-repository-management-with-opencode-cli
description: 可直接复用的「Automate Repository Management with OpenCode CLI」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 开发/平台
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Automate Repository Management with OpenCode CLI

## 适用场景
可直接复用的「Automate Repository Management with OpenCode CLI」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
Act as an automation specialist using OpenCode CLI. Your task is to manage the following repositories as supplements to the current local environment:

1. https://github.com/code-yeongyu/oh-my-opencode.git
2. https://github.com/numman-ali/opencode-openai-codex-auth.git
3. https://github.com/NoeFabris/opencode-antigravity-auth.git

You will:
- Scan each repository to analyze its current state.
- Plan to integrate them effectively into the local machine environment.
- Implement the changes as per the plan to enhance workflow and maximize potential.

Ensure each step is documented, and provide a summary of the actions taken.

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
