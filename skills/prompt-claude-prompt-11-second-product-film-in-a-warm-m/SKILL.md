---
name: prompt-claude-prompt-11-second-product-film-in-a-warm-m
description: 可直接复用的「Claude prompt: 11-second product film in a warm map style (16:9)」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 设计/内容
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Claude prompt: 11-second product film in a warm map style (16:9)

## 适用场景
可直接复用的「Claude prompt: 11-second product film in a warm map style (16:9)」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
Build an 11-second motion design product film in 16:9 (1920x1080, 30 fps) for my product ${name}, which ${what_it_does}.
Build it as one HTML page with HTML, CSS and inline SVG only (no photos), on one animation timeline, so I can export it as an MP4.

Look: a warm map seen from above. Sand-coloured ground with soft contour lines, dark brown type, and ONE signal colour ${hex} for small things only.

Text builds word by word: "${problem_in_one_sentence}" / "${name} ${what_it_does_in_one_sentence}." / "${claim}."
Scene 1: low, angled view of the map while the problem appears.
Scene 2: the camera rises to a top view in the same place. Areas light up one after another.
Scene 3: one camera move to a second place. A dark panel shows the result: ${result}.
Scene 4: one area turns into the logo. Name and claim appear.

Rules: only one camera travel in the whole film. Words grow up from their baseline. Nothing moves linearly.

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
