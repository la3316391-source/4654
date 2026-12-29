---
name: prompt-rooftop-sunset-lookback-half-body
description: 可直接复用的「Rooftop Sunset Lookback (half-body)」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 设计/内容
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Rooftop Sunset Lookback (half-body)

## 适用场景
可直接复用的「Rooftop Sunset Lookback (half-body)」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
{
  "category": "ROOFTOP_SUNSET_LOOKBACK",
  "subject": {
    "demographics": "Adult woman, 21-27, Turkish-looking.",
    "hair": {
      "color": "Dark brown",
      "style": "Loose waves, slightly wind-touched",
      "texture": "Strands visible, flyaways around face",
      "movement": "Hair subtly lifted by breeze"
    },
    "face": {
      "shape": "Soft oval",
      "eyes": "Intense yet friendly eye contact",
      "makeup": "Natural glam, dewy skin, subtle liner",
      "skin_details": "Visible pores, realistic glow, no airbrush"
    },
    "clothing": {
      "outfit": "Minimal black outfit, light jacket (no text/logos)",
      "fabric": "Real weave, gentle wrinkles at elbows"
    },
    "accessories": {
      "jewelry": ["Small silver hoops"]
    }
  },
  "pose": {
    "type": "Half-body leaning on railing",
    "orientation": "Body angled away, head turned back toward camera",
    "head_position": "Slight tilt, chin relaxed",
    "hands": "One hand resting on railing, fingers natural",
    "gaze": "Lookback eye contact, subtle smirk",
    "posture": "Relaxed, confident"
  },
  "setting": {
    "environment": "Rooftop with skyline in distance",
    "background_elements": [
      "Golden hour sun flare",
      "City lights beginning to glow (bokeh)",
      "Railing texture visible"
    ],
    "depth": "Strong separation: subject sharp, skyline bokeh"
  },
  "camera": {
    "shot_type": "Half-body portrait",
    "angle": "Eye-level or slightly low",
    "focal_length_equivalent": "35-50mm editorial feel (or 26mm phone variant)",
    "framing": "4:5, subject off-center",
    "focus": "Eyes sharp, background creamy bokeh"
  },
  "lighting": {
    "source": "Golden hour sun + subtle fill",
    "direction": "Warm rim light on hair + cheek edge",
    "highlights": "Controlled flare, natural skin speculars",
    "shadows": "Soft shadows, cinematic separation"
  },
  "mood_and_expression": {
    "tone": "Quiet luxury, confident",
    "expression": "Soft smirk, calm intensity",
    "atmosphere": "Warm, cinematic, spontaneous"
  },
  "style_and_realism": {
    "style": "Photoreal social/editorial hybrid",
    "fidelity": "High hair/skin detail, no smoothing"
  },
  "technical_details": {
    "aspect_ratio": "4:5",
    "noise": "Mild",
    "motion_blur": "Very subtle in hair tips only"
  },
  "constraints": {
    "adult_only": true,
    "no_text": true,
    "no_logos": true,
    "no_watermarks": true
  },
  "negative_prompt": [
    "fake skyline", "cgi flare", "plastic skin",
    "extra fingers", "warped railing",
    "readable text", "logos", "watermark"
  ]
}

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
