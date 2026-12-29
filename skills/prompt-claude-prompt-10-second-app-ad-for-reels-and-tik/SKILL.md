---
name: prompt-claude-prompt-10-second-app-ad-for-reels-and-tik
description: 可直接复用的「Claude prompt: 10-second app ad for Reels and TikTok (9:16)」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 设计/内容
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Claude prompt: 10-second app ad for Reels and TikTok (9:16)

## 适用场景
可直接复用的「Claude prompt: 10-second app ad for Reels and TikTok (9:16)」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
Build a 10-second vertical motion design ad (1080x1920, 30 fps) for my app ${app_name}, which ${what_it_does_in_one_sentence}.
Build it as one HTML page with a single animation timeline, so I can export it as an MP4.

Look: very clean and friendly, bright background, rounded cards, one accent colour ${hex}, large type that is easy to read on a phone.

Scene 1 (0 to 2.4 s): the hook "[HOOK, max 6 words]" builds word by word in the upper third. Each word rises with a soft overshoot.
Scene 2 (2.4 to 5.5 s): a phone screen slides up. It shows the main step of the app: [MAIN STEP, e.g. a receipt is read and split into names].
Scene 3 (5.5 to 8 s): the result pops in as small cards, one after another: ${result}.
Scene 4 (8 to 10 s): app icon, name and "${call_to_action}".

Rules: keep all text inside the safe area (no text in the top 250 px or bottom 350 px). The camera keeps moving gently. One object carries the story from start to end.

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
