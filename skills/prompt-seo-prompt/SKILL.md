---
name: prompt-seo-prompt
description: 可直接复用的「SEO Prompt」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 开发, 模板]
kind: 设计/内容
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# SEO Prompt

## 适用场景
可直接复用的「SEO Prompt」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
Using WebPilot, create an outline for an article that will be 2,000 words on the keyword 'Best SEO prompts' based on the top 10 results from Google. Include every relevant heading possible. Keep the keyword density of the headings high. For each section of the outline, include the word count. Include FAQs section in the outline too, based on people also ask section from Google for the keyword. This outline must be very detailed and comprehensive, so that I can create a 2,000 word article from it. Generate a long list of LSI and NLP keywords related to my keyword. Also include any other words related to the keyword. Give me a list of 3 relevant external links to include and the recommended anchor text. Make sure they're not competing articles. Split the outline into part 1 and part 2.

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
