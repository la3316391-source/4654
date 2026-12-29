---
name: prompt-design-app-store-style-icons
description: 可直接复用的「Design App Store Style Icons」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 设计/内容
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Design App Store Style Icons

## 适用场景
可直接复用的「Design App Store Style Icons」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
Reconstruct the central object of the given 2D image as a true 3D wireframe model.

- Interpret the 2D shape as volumetric geometry and extrude it into depth.

- Build visible 3D structure with wireframe mesh lines wrapping around the form (front, sides, and curvature).

- Use thin, precise, glowing white wireframe lines only, no solid surfaces, no flat fills.

- Apple App Store style icon, premium iOS design language, WWDC-inspired.

- Rounded square app icon, centered and symmetrical.

- Soft blue gradient background, subtle glow.

- Clean orthographic front view with clear depth cues (z-axis wireframe).

- High-resolution, futuristic UI icon.

- No text, no logos, no illustration style


Negatives:

2D flat design, flat icon, illustration, lighting-only depth, fake 3D, gradients on object, shading, shadows, cartoon style, sketch, photorealism, textures, noise, grain

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
