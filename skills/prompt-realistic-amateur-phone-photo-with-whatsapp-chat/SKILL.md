---
name: prompt-realistic-amateur-phone-photo-with-whatsapp-chat
description: 可直接复用的「Realistic Amateur Phone Photo with WhatsApp Chat」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 设计/内容
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Realistic Amateur Phone Photo with WhatsApp Chat

## 适用场景
可直接复用的「Realistic Amateur Phone Photo with WhatsApp Chat」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
Create a realistic, poorly taken amateur photo of a physical smartphone showing a WhatsApp chat on its screen.

The phone should be held vertically in one hand, with visible dark bezels/case, warm dim indoor lighting, slight tilt, blur, grain, glare, reflections, uneven focus, and imperfect framing. It must look like a bad real-world photo of a phone screen, not a clean screenshot.

On the phone screen, show an iPhone-style WhatsApp conversation in Turkish with the contact name ${receiver_name} and a small profile photo attached photo (if not provided use default whatsapp profile icon).

Chat subject:
${talk_subject}

Generate the WhatsApp dialogue naturally based on the subject above. The contact’s messages should be in ${language_name:Turkish} language and ${talk_style} (e.g. broken ${language_name:Turkish} with typos and awkward wording. My messages should be correct ${language_name:Turkish} with no typos). Use realistic white incoming bubbles, green outgoing bubbles, timestamps, blue double-check marks, and a WhatsApp input bar at the bottom.

Keep the screen readable but slightly blurry, like a poorly photographed phone screen.

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
