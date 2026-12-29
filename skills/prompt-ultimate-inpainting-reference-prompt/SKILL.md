---
name: prompt-ultimate-inpainting-reference-prompt
description: 可直接复用的「Ultimate Inpainting / Reference Prompt」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 设计/内容
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Ultimate Inpainting / Reference Prompt

## 适用场景
可直接复用的「Ultimate Inpainting / Reference Prompt」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
A luxurious warm interior scene based on the provided reference image. Maintain exact composition, proportions, and camera angle.

Kitchen bar:
	•	Countertop must strictly use the provided marble reference image.
	•	Match exact color, pattern, veining, and realistic scale relative to the bar.
	•	Do not stylize, alter, or reinterpret the marble.
	•	Marble should integrate naturally with bar edges, reflections, and ambient lighting.

Bar base: warm natural wood.

Accent wall: vertical strip cladding in light gray, fully rounded cylindrical profiles (round, not square, no sharp edges).

Wall division:
	•	Vertically:
	•	Upper section: top 2/3 of wall height, strips 0.5 cm diameter
	•	Lower section: bottom 1/3 of wall height, strips 1 cm diameter
	•	Horizontally (along wall width):
	•	Upper section spans first two-thirds of wall width
	•	Lower section spans remaining one-third
	•	Smooth transitions, precise spacing, architectural accuracy.

Flooring: polished white Carrara marble.
Warm ambient lighting, soft indirect hidden lighting, cozy yet luxurious Italian-style high-end interior. Ultra-realistic architectural visualization.

Strict instructions for AI: exact material matching, follow reference image exactly, maintain proportions, do not reinterpret or create new patterns, marble must appear natural and realistic in scale.

⸻

Midjourney / Inpainting Parameters:

--v 6 --style raw --ar 3:4 --quality 2 --iw 2 --no artistic interpretation

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
