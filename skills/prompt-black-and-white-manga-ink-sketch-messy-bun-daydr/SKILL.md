---
name: prompt-black-and-white-manga-ink-sketch-messy-bun-daydr
description: 可直接复用的「Black-and-White Manga Ink Sketch: Messy-Bun Daydreamer Portrait (9:16 JSON)」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 设计/内容
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Black-and-White Manga Ink Sketch: Messy-Bun Daydreamer Portrait (9:16 JSON)

## 适用场景
可直接复用的「Black-and-White Manga Ink Sketch: Messy-Bun Daydreamer Portrait (9:16 JSON)」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
{
  "aspect_ratio": "9:16",
  "style": "Black and white manga ink sketch, detailed hand-drawn illustration",

  "prompt": "A beautiful young anime woman with large expressive eyes, long eyelashes, full lips and a dreamy sideways gaze. Extremely voluminous messy black hair tied in a loose high bun, with wispy bangs and wild flowing flyaway strands. Her head is slightly tilted, resting gently on one hand, with naturally curved fingers supporting her cheek. She wears an oversized black sweater with loose sleeves and detailed fabric folds. Medium close-up portrait, head and upper torso visible, centered composition. Intricate black ink linework, fine cross-hatching, delicate pencil shading on the face, dense black hair strokes with white highlights, expressive sketchy outlines. Pure white paper background with a tiny hand-drawn heart doodle in the upper right corner. Strong black and white contrast, authentic manga illustration, elegant, dreamy and playful.",

  "negative_prompt": "Color, 3D, photorealism, watercolor, extra fingers, distorted face, messy background, text, watermark, blurry details"
}

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
