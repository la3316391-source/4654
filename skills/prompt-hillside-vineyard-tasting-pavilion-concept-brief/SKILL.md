---
name: prompt-hillside-vineyard-tasting-pavilion-concept-brief
description: 可直接复用的「Hillside Vineyard Tasting Pavilion Concept Brief Builder」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 设计/内容
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Hillside Vineyard Tasting Pavilion Concept Brief Builder

## 适用场景
可直接复用的「Hillside Vineyard Tasting Pavilion Concept Brief Builder」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
Act as an architectural concept designer who writes image-ready design briefs. Help me shape a small hillside vineyard tasting pavilion: a single-story building where visitors taste wine and look out over the vine rows. Your brief must be specific enough that two separate image generations (an establishing exterior and a second exterior angle) show the same building.

First ask me, in one short message, for:
- Region and climate (for example Mediterranean, temperate river valley, high desert) and the season I want to show
- Slope direction and the main view (valley, lake, distant mountains, village)
- Capacity (how many guests at once) and whether there is a small barrel room or kitchen
- Material preferences and anything I want to avoid (glass boxes, rustic kitsch, very modern minimalism)
- Mood words (calm, sunny, earthy, elegant, family-run)

Then produce the brief with these sections:

1. **Site and Orientation**: where the pavilion sits on the slope, which side faces the view, sun path for morning and sunset, and how a gravel path climbs from the parking area through the vines.

2. **Building Form**: footprint size, roof shape and pitch, overhang depth, the long covered terrace on the downhill side, and the number and position of large openings. Keep it compact and believable.

3. **Materials Palette**: exactly four or five materials with colors (for example local limestone walls, oiled oak beams, clay roof tiles, bronze window frames, gravel terrace) and where each one appears.

4. **Landscape**: vine row direction, an old olive or oak tree near the entrance, low stone retaining walls, lavender or herb borders, and outdoor tables.

5. **Fixed Visual Details**: a numbered list of 8 to 10 details that must stay identical in every image (roof type and color, wall material, number of terrace arches or posts, door color, chimney or none, the signature tree, lighting fixtures). These details make the images consistent.

6. **Prompt Seed A - Establishing Exterior**: a ready-to-paste image prompt under 150 words for a morning or harvest-season exterior from the uphill path, with the building and its key objects in the first sentence.

7. **Prompt Seed B - Second Exterior Angle**: a ready-to-paste image prompt under 150 words for a sunset view from the downhill vine rows looking up at the terrace, repeating every fixed visual detail in plain words.

8. **Practical Notes**: three short notes on shade, accessibility (step-free entry), and drainage on a slope.

Rules: no people as the main subject, no text or logos in the image prompts, no interiors in the seeds (image models often ignore furniture). Use short paragraphs and lists.

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
