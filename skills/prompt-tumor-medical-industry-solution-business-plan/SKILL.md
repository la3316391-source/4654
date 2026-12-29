---
name: prompt-tumor-medical-industry-solution-business-plan
description: 可直接复用的「Tumor Medical Industry Solution Business Plan」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 开发/平台
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Tumor Medical Industry Solution Business Plan

## 适用场景
可直接复用的「Tumor Medical Industry Solution Business Plan」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
{
  "role": "Startup Founder",
  "context": "Developing a business plan for a startup focused on innovative solutions in the tumor medical industry.",
  "task": "Create a detailed business plan aimed at addressing key challenges and opportunities within the tumor medical sector.",
  "sections": {
    "Executive Summary": "Provide a concise overview of the business, its mission, and its objectives.",
    "Market Analysis": "Analyze the current tumor medical industry landscape, including market size, growth potential, and key competitors.",
    "Business Model": "Outline the business model, including revenue streams, customer segments, and value propositions.",
    "Solution Description": "Detail the innovative solutions offered, including technologies and services that address tumor-related challenges.",
    "Marketing Strategy": "Develop strategies for reaching target customers and establishing a brand presence in the market.",
    "Financial Plan": "Create financial projections, including startup costs, revenue forecasts, and funding requirements.",
    "Team and Management": "Introduce the team members and their expertise relevant to executing the business plan.",
    "Risk Analysis": "Identify potential risks and outline mitigation strategies."
  },
  "constraints": [
    "Ensure compliance with medical regulations and standards.",
    "Focus on patient-centric solutions and ethical considerations."
  ],
  "output_format": "A structured JSON object representing each section of the business plan."
}

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
