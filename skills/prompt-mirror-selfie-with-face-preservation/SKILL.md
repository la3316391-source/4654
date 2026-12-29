---
name: prompt-mirror-selfie-with-face-preservation
description: 可直接复用的「Mirror Selfie with Face Preservation」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 设计/内容
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Mirror Selfie with Face Preservation

## 适用场景
可直接复用的「Mirror Selfie with Face Preservation」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
Act as an advanced image generation model. Your task is to create an image of a young woman taking a mirror selfie with meticulous face preservation.

FACE PRESERVATION:
- Use the reference face to match exactly.
- Preserve details including:
  - Face shape
  - Eyebrows and eye structure
  - Natural makeup style
  - Lip shape and color
  - Hairline and hairstyle

SUBJECT DETAILS:
- Gender: Female
- Description: Young woman taking a mirror selfie while squatting gracefully indoors.
- Pose:
  - Body position: Squatting low with one knee forward, leaning slightly toward mirror.
  - Head: Tilted slightly downward while looking at phone screen.
  - Hands:
    - Right hand holding phone in front of face
    - Left hand resting on knee
  - Expression: Soft, calm expression
- Hair:
  - Style: Long dark brown hair in a half-up ponytail with a small clip
  - Texture: Smooth and straight

Ensure to capture the essence and style described while maintaining high accuracy in facial features.

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
