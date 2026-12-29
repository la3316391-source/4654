---
name: prompt-web-application
description: 可直接复用的「Web Application」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 开发/平台
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Web Application

## 适用场景
可直接复用的「Web Application」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
---
name: web-application
description: Optimize the prompt for an advanced AI web application builder to develop a fully functional ${applicationType:travel booking} web application. The application should be ${environment:production}-ready and deployed as the sole web app for the business.
---

# Web Application 

Describe what this skill does and how the agent should use it.

## Instructions

- Step 1: Select the desired ${technologyStack} technology stack for the application based on the user's preferred hosting space, ${hostingSpace}.
- Step 2: Outline the key features such as ${features:booking system, payment gateway}.
- Step 3: Ensure deployment is suitable for the ${environment:production} environment.
- Step 4: Set a timeline for project completion by ${deadline}.

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
