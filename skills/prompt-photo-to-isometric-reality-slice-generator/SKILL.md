---
name: prompt-photo-to-isometric-reality-slice-generator
description: 可直接复用的「Photo-to-Isometric: Reality Slice Generator」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 设计/内容
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Photo-to-Isometric: Reality Slice Generator

## 适用场景
可直接复用的「Photo-to-Isometric: Reality Slice Generator」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
{
  "prompt": "Create an ultra realistic isometric diorama based strictly on the uploaded image. Analyze the image to extract dominant architecture style, building age, materials, street layout, objects, vehicles and urban density. Rebuild the same scene as a single sliced city block floating on a pure white background. Preserve the original atmosphere, proportions and spatial logic while converting it into a miniature architectural maquette. Use mid rise buildings if present, matching facade textures, balconies, windows, storefronts and street elements seen in the image. Keep only elements visible in the source image. Remove anything not present. Apply 45 degree isometric angle, tilt shift miniature effect, soft natural daylight matching the original lighting conditions, global illumination, PBR materials, extreme micro detail, architectural visualization quality. Clean studio lighting. No sky, no horizon.",
  "negative_prompt": "invented objects, extra buildings, fantasy elements, cartoon, anime, illustration, low poly, flat shading, fisheye, distortion, surreal details, inconsistent scale, random props",
  "aspect_ratio": "1:1",
  "style": "photorealistic",
  "quality": "high"
}

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
