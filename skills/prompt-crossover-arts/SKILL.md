---
name: prompt-crossover-arts
description: 可直接复用的「Crossover arts」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 设计/内容
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Crossover arts

## 适用场景
可直接复用的「Crossover arts」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
Create a cinematic crossover scene featuring ${character1} and ${character2} in ${location:fantasy world}. 

Art style: high-quality 2D cartoon animation with detailed lighting, expressive emotions, dynamic poses, and movie-like composition.

Scene mood: ${mood:emotional and adventurous}.

The characters are interacting through ${interaction:a heartfelt moment of friendship}. 

Include:
- dramatic lighting
- colorful background
- cinematic atmosphere
- detailed environment
- smooth animation style
- expressive faces
- depth and motion

Camera angle: ${camera:wide cinematic shot}

Visual inspiration: animated feature films, modern cartoon aesthetics, emotional storytelling, fantasy adventure.

Avoid:
- blurry details
- extra limbs
- distorted anatomy
- low quality
- cropped characters

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
