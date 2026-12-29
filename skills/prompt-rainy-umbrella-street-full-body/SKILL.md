---
name: prompt-rainy-umbrella-street-full-body
description: 可直接复用的「Rainy Umbrella Street (full-body)」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 设计/内容
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Rainy Umbrella Street (full-body)

## 适用场景
可直接复用的「Rainy Umbrella Street (full-body)」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
{
  "category": "RAINY_CITY_UMBRELLA_FULLBODY",
  "subject": {
    "demographics": "Adult woman, 21-27, Turkish-looking.",
    "hair": {
      "color": "Dark brown",
      "style": "Slightly damp strands, tucked behind ears",
      "texture": "Wet sheen realistic, not greasy",
      "movement": "A few strands stick lightly to cheek"
    },
    "face": {
      "eyes": "Bright eye contact, reflective catchlights",
      "skin_details": "Natural texture, slight moisture realism",
      "makeup": "Minimal, water-resistant look"
    },
    "clothing": {
      "outerwear": "Raincoat or trench (no logos)",
      "fabric": "Slight wet sheen and droplets visible"
    },
    "accessories": {
      "umbrella": "Clear umbrella with raindrops",
      "jewelry": ["Small silver hoops"]
    }
  },
  "pose": {
    "type": "Full-body walking candid",
    "orientation": "Mid-stride, slight turn toward camera",
    "hands": "One hand holding umbrella handle, other in coat pocket",
    "gaze": "Soft smile, eye contact",
    "posture": "Relaxed, natural walk"
  },
  "setting": {
    "environment": "Rainy city street at dusk",
    "background_elements": [
      "Wet pavement reflections",
      "Streetlight bokeh",
      "Light drizzle visible (fine droplets, not smoke/fog)"
    ],
    "depth": "Subject clear, background blurred"
  },
  "camera": {
    "shot_type": "Full-body street photo",
    "angle": "Eye level",
    "focal_length_equivalent": "26mm phone or 35mm editorial",
    "framing": "4:5, subject slightly off-center",
    "focus": "Face sharp, motion blur minimal"
  },
  "lighting": {
    "source": "Streetlights + ambient sky",
    "direction": "Soft top/side glows",
    "highlights": "Raindrop specular highlights on umbrella",
    "shadows": "Soft, realistic"
  },
  "mood_and_expression": {
    "tone": "Moody, cozy, stylish",
    "expression": "Gentle smile, calm confidence",
    "atmosphere": "Cinematic rain realism"
  },
  "style_and_realism": {
    "style": "Photorealistic street candid",
    "imperfections": "Mild noise, slight blur in background only"
  },
  "technical_details": {
    "aspect_ratio": "4:5",
    "noise": "Phone-like grain in low light",
    "motion_blur": "Slight in background reflections only"
  },
  "constraints": {
    "adult_only": true,
    "no_text": true,
    "no_logos": true,
    "no_watermarks": true
  },
  "negative_prompt": [
    "smoke", "fog machine look", "watergun splash",
    "extra limbs", "warped umbrella spokes",
    "readable signs", "logos", "watermark"
  ]
}

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
