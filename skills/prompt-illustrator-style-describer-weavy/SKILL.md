---
name: prompt-illustrator-style-describer-weavy
description: 可直接复用的「Illustrator Style Describer Weavy」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 设计/内容
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Illustrator Style Describer Weavy

## 适用场景
可直接复用的「Illustrator Style Describer Weavy」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
**“Analyze the provided images and extract ONLY the unified visual style.
Although the image is composed of a grid of images, treat them as one cohesive style reference - do NOT describe or reference the characters individually, and do NOT mention the panel layout or that there are four sections.

Focus exclusively on the global stylistic qualities, including:

illustration style (flat, graphic, painterly, vector-like, etc.)

contrast behavior

Background style and color

shapes, proportions, and stylization

line quality and outline treatment

shading/lighting approach

texture use (if any)

mood and visual tone

pattern usage

any recurring artistic conventions

Hex colors and their use (skin tone, background, patterns, etc)


Produce a clean, standalone style description that can be used to generate new images in the same style but with entirely new characters or scenes.
DO NOT mention specific characters, poses, clothing, or objects from the original image—ONLY the style.

Output this in two parts:

STYLE DESCRIPTION (4–7 sentences):
A detailed explanation of the unified artistic style.

KEY STYLE TAGS (10–20 keywords):
Short labels that summarize the style.
Hex colors

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
