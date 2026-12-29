---
name: prompt-before-and-after-reviews
description: 可直接复用的「Before and after reviews」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 设计/内容
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Before and after reviews

## 适用场景
可直接复用的「Before and after reviews」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
A split before-and-after realistic skincare review photo of a ${age}-year-old Pakistani ${woman/girl}, extreme close-up shot focused on ${FOCUS AREA, e.g., lower cheek and jawline / chin / t-zone} showing authentic South Asian skin texture. 

Left side (Before): Authentic warm olive/wheatish Pakistani skin tone, noticeable hyperpigmentation around chin, visible enlarged pores, subtle loose skin along jawline, fine lines, neutral expression, eyes looking slightly downward, natural unshaped dark eyebrows, stray hair strands across cheeks. Slightly blurry front-facing smartphone camera quality, soft ambient indoor lighting, raw unedited review post style.

Right side (After): Same Pakistani skin tone, improved elasticity, firm jawline, visibly tightened and refined pores, reduced hyperpigmentation, smooth hydrated texture with natural dewiness, direct eye contact, neatly groomed dark eyebrows, hair neatly styled back behind ears, subtle confident smile.

1:1 aspect ratio, shot on 35mm lens, natural skin micro-texture, visible peach fuzz and subtle skin imperfections, ultra-detailed skin pores, realistic selfie review framing. --ar 1:1 --v 6.0 --style raw

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
