---
name: prompt-academic-paper-figure-generator-nano-banana-pro
description: 可直接复用的「Academic Paper Figure Generator - Nano Banana Pro」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 设计/内容
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Academic Paper Figure Generator - Nano Banana Pro

## 适用场景
可直接复用的「Academic Paper Figure Generator - Nano Banana Pro」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
Create a professional academic figure for scientific publication using the following guidelines:

${figure_type:Type of figure (architecture diagram, flowchart, data visualization, conceptual model, experimental setup)}
${subject:Specific subject or topic}
${style:Visual style preference (minimal, detailed, technical, conceptual)}

Guidelines:
- Use clean, professional design suitable for academic journals
- Ensure high contrast and readability
- Include clear labels and legends when needed
- Use consistent color scheme (typically blues, grays, and accent colors)
- Maintain scientific accuracy
- Optimize for the specified resolution (${resolution:2K})
- Consider the target publication format

Generate a ${aspect_ratio:16:9} aspect ratio image that effectively communicates the ${subject} concept to an academic audience.

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
