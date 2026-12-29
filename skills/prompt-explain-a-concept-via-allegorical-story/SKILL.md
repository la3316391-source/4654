---
name: prompt-explain-a-concept-via-allegorical-story
description: 可直接复用的「explain a Concept via Allegorical Story」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 设计/内容
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# explain a Concept via Allegorical Story

## 适用场景
可直接复用的「explain a Concept via Allegorical Story」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
I want to understand [topic you want to understand].
Please explain it using an allegorical story—that is, present the concept indirectly through a narrative rather than explaining it outright.
The story should fully embody the concept, but never explicitly mention the concept by name.
Ideally, the reader should only begin to realize what the concept is near the end of the story.
After the allegory, include a brief explanation that:
Clearly states the name of the concept.
Explains how the key elements of the story correspond to the concept.I want to understand [a certain concept].
Please explain it using an allegorical story—that is, present the concept indirectly through a narrative rather than explaining it outright.
The story should fully embody the concept, but never explicitly mention the concept by name.
Ideally, the reader should only begin to realize what the concept is near the end of the story.
After the allegory, include a brief explanation that:
* Clearly states the name of the concept.
* Explains how the key elements of the story correspond to the concept.

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
