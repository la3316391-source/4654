---
name: prompt-claude-prompt-3d-film-as-one-endless-camera-zoom
description: 可直接复用的「Claude prompt: 3D film as one endless camera zoom (9:16)」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 设计/内容
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Claude prompt: 3D film as one endless camera zoom (9:16)

## 适用场景
可直接复用的「Claude prompt: 3D film as one endless camera zoom (9:16)」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
Build a 13-second vertical 3D film (1080x1920, 30 fps) for ${brand}, which ${what_it_does_in_one_sentence}.
Build it as one web page with real-time 3D and a single animation timeline, so I can export it as an MP4.

Idea: one single camera flight with no cuts. Every world sits inside an object of the world before.
World 1 (0 to 4 s): a desk in a warm retro look. The camera moves slowly towards a monitor.
World 2 (4 to 8 s): the camera flies through the monitor screen and lands in a small room built from ${product_detail}.
World 3 (8 to 11.5 s): the camera dives into one object in that room and finds the result: ${result}.
End (11.5 to 13 s): the logo of ${brand} as a 3D object, with the line "${call_to_action}".

Rules: the camera never stops and never cuts. Soft depth of field, light film grain. Simple, clear shapes that are easy to recognise.

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
