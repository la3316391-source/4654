---
name: prompt-claude-prompt-14-second-product-film-for-an-invo
description: 可直接复用的「Claude prompt: 14-second product film for an invoicing app (16:9)」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 设计/内容
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Claude prompt: 14-second product film for an invoicing app (16:9)

## 适用场景
可直接复用的「Claude prompt: 14-second product film for an invoicing app (16:9)」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
Build a 14-second motion design product film in 16:9 (1920x1080, 30 fps) for my app ${name}, which ${what_it_does}.
Build it as one HTML page with one animation timeline, so I can export it as an MP4.

Look: light grey-green background with a soft grid, white cards with thin borders, one brand colour ${hex}, one clean sans-serif font.

The text builds word by word: "${hook_question}" / "${name} ${step_1}, ${step_2}, and ${step_3} for you." / "${result}."
Scene 1: the hook question, big and centred.
Scenes 2 to 4: one card shows each step. The card from one step becomes the object of the next step.
Scene 5: the result with a small "done" stamp.
Scene 6: logo, name and "${tagline}".

Rules: the camera never stands still. Every move is eased. Key words are in the brand colour, the rest stays dark.

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
