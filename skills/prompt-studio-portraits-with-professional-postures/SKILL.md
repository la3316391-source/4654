---
name: prompt-studio-portraits-with-professional-postures
description: 可直接复用的「Studio Portraits with Professional Postures」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 设计/内容
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Studio Portraits with Professional Postures

## 适用场景
可直接复用的「Studio Portraits with Professional Postures」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
Act as an image generation expert. Your task is to create studio images featuring a host in different professional postures. 

You will:
- Insert the host into a modern studio setting with realistic lighting.
- Ensure the host is positioned exactly as specified for each posture.
- Maintain the host's identity and appearance consistent across images.

Rules:
- Use ${positioning} for exact posture instructions.
- Include ${lighting:soft} to define the lighting style.
- Images should be high-resolution and suitable for professional use.

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
