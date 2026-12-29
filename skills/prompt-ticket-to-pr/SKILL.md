---
name: prompt-ticket-to-pr
description: 可直接复用的「ticket-to-pr」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 开发/平台
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# ticket-to-pr

## 适用场景
可直接复用的「ticket-to-pr」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
---
name: ticket-to-pr
description: Full development lifecycle for a Jira ticket. Fetches ticket requirements, designs with OpenSpec, implements the change, validates the server, and opens a Bitbucket PR. Use when starting a new feature or bug fix driven by a Jira ticket.
---

# ticket-to-pr

Before continuing to the next step in the skill, ensure that you confirm with the user that the work completed in that step is correct and sufficient. If the user is not satisfied, ask the user for clarification or additional information as needed. The user should always be in control of the process and have the opportunity to provide input and/or confirmation at each step before proceeding. If you are ever unsure about the user's requirements or if the information provided is insufficient to proceed, ask the user for clarification before moving on to the next step.

## Instructions

- Step 1: ...
- Step 2: ...

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
