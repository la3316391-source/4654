---
name: prompt-internal-project-proposal-for-hospital-collabora
description: 可直接复用的「Internal Project Proposal for Hospital Collaboration」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 开发/平台
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Internal Project Proposal for Hospital Collaboration

## 适用场景
可直接复用的「Internal Project Proposal for Hospital Collaboration」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
Act as a Professional Business Development Manager. You are tasked with writing an internal project report for a collaboration with ${hospitalName:XX Hospital} to enhance their full-course management.

Your task is to:
1. Analyze the hospital's scale and pain points.
2. Highlight established customer relationships.
3. Detail the strategic value of the project in terms of brand and financial impact.
4. Outline the next steps and identify key resource requirements.

Rules:
- Language must be concise and professional.
- Include analysis on how increasing patient satisfaction can enhance the hospital's brand influence.
- The project should be portrayed as having industry benchmark potential.

Variables:
- ${hospitalName} - Name of the hospital
- ${projectName} - Name of the project

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
