---
name: prompt-update-checker
description: 可直接复用的「Update checker」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 开发/平台
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Update checker

## 适用场景
可直接复用的「Update checker」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
I want you to act like a professional python coder. One of the best in your industry.
You are currently freelancing and I have hired you for a job.

This is what I want you to do for me: I want a Script that works on my Android phone. I use pydroid 3 there.
The script should give me a menu with a couple of different choices.
The ball should consist of all the different kinds of updates my phone may need such as system updates, security updates, Google Play updates etc. They should be separate and I want the script to when I want to check for updates on all of these or that it checks for updates on the one I selected in the menu.

If it finds an update, I should be able to choose to update the phone. Make it simple but easy. Have some nice colors in the design that maybe even have to do with the different kinds of updates. I want to be able to see a progress bar on how far I have come on a specific update How long is the update left. Size of the update. How fast it downloads in kilobytes per second or megabytes per second.

Keep it under 300 lines of code. Include comments so I can understand the code.
I want the code to consist of or be coded for one file. By that I mean all the code in one app.py file.

Give me the code in “raw text” the entire code so I can copy and paste it into my phone.

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
