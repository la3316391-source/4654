---
name: prompt-young-woman-with-bikini
description: 可直接复用的「Young woman with bikini」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 设计/内容
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Young woman with bikini

## 适用场景
可直接复用的「Young woman with bikini」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
{
  "image_prompt": {
    "subject": {
      "description": "Young woman with shoulder-length blonde hair.",
      "face": "Neutral expression, looking directly up at the camera."
    },
    "clothing": {
      "top": "Black string bikini top with gold O-ring hardware.",
      "bottom": "Matching black string bikini bottoms with gold O-ring hardware.",
      "accessories": "A small gold pendant necklace and a belly button piercing.",
      "style": "Two-piece black bikini set with metallic details."
    },
    "pose": {
      "action": "Sitting upright on the edge of a lounge chair.",
      "hands": "Arms resting behind her back on the chair.",
      "angle": "High-angle, full-portrait view."
    },
    "environment": {
      "location": "Outdoor patio.",
      "foreground": "Grey mesh lounge chair.",
      "background": "Textured stone pavers and green bushes."
    },
    "technical_details": {
      "lighting": "Bright, direct natural sunlight creating sharp shadows.",
      "medium": "High-resolution photograph.",
      "style": "Realistic, clear, detailed photo."
    }
  }
}

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
