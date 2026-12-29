---
name: prompt-claude-prompt-11-second-premium-product-film-for
description: 可直接复用的「Claude prompt: 11-second premium product film for an AI tool (16:9)」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 设计/内容
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Claude prompt: 11-second premium product film for an AI tool (16:9)

## 适用场景
可直接复用的「Claude prompt: 11-second premium product film for an AI tool (16:9)」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
Build an 11-second motion design product film in 16:9 (1920x1080, 30 fps) for my AI tool ${name}, which ${what_it_does}.
Build it as one HTML page with one animation timeline, so I can export it as an MP4.

Look: soft grey-green background, cream paper sheets, a dark green app panel, and gold as the only signal colour, used like a highlighter pen.

Text builds word by word: "${problem}" / "${name} [does step 1], [step 2], and [step 3]." / "${claim}."
Scene 1: a stack of paper sheets with the problem line on top.
Scene 2: one line on a sheet gets marked in gold and lifts off as a strip.
Scene 3: one camera move to the app panel. The strip lands there as a card.
Scene 4: the card opens and shows the better version: ${result}.
Scene 5: a gold marker stroke draws the logo. Name and claim appear.

Rules: one object carries the story from start to end. Only one camera travel. Every move is eased.

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
