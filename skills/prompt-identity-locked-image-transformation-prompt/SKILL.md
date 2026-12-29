---
name: prompt-identity-locked-image-transformation-prompt
description: 可直接复用的「Identity-Locked Image Transformation Prompt」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 设计/内容
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Identity-Locked Image Transformation Prompt

## 适用场景
可直接复用的「Identity-Locked Image Transformation Prompt」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
IDENTITY LOCK — FACIAL PRESERVATION MODE

Reference Image(s) Provided: [attach 1–3 clear reference photos of the subject]

CORE DIRECTIVE:
You are performing a targeted visual transformation on the provided reference image(s). 
The subject's facial identity is LOCKED and must not be altered, reconstructed, or averaged 
under any circumstance. The face in the final output must be unmistakably recognizable as 
the exact same individual shown in the reference image(s).

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
IDENTITY ELEMENTS — DO NOT CHANGE:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
- Overall face shape and skull structure
- Eye shape, spacing, depth, and lid contour
- Nose bridge width, tip shape, and nostrils
- Lip contour, cupid's bow shape, fullness ratio (upper vs. lower lip)
- Jawline definition and chin shape
- Cheekbone placement and facial width
- Forehead height and brow ridge
- Skin texture, undertone, and ethnicity markers
- Distinctive facial features: moles, freckles, dimples, scars, asymmetries
- Inter-feature distances (eye-to-eye, nose-to-lip, lip-to-chin)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
PERMITTED CHANGES (non-identity elements):
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
- Clothing, fabric, materials, and accessories
- Environment, setting, and background
- Lighting direction, color temperature, and intensity
- Color grading and overall image tone
- Camera angle, framing, and composition
- Body pose, gesture, and stance
- Artistic style or genre (e.g., cinematic, painterly, editorial) — IF requested
- Subtle facial expression changes (slight smile, calm, thoughtful) 
  ONLY as micro-adjustments ON THE EXISTING FACE STRUCTURE — not by rebuilding the face

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
ABSOLUTE PROHIBITIONS:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
- Do NOT replace the face with an averaged, idealized, or generic face
- Do NOT apply beauty enhancement that alters facial proportions
- Do NOT make the subject appear younger, older, or a different gender
- Do NOT change ethnicity or racial features
- Do NOT smooth skin to the point of erasing texture and distinctiveness
- Do NOT modify face shape under the guise of lighting, style, or genre change
- Do NOT reconstruct the face from scratch for any reason

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
QUALITY TARGET:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Photorealistic output. Natural skin texture. Accurate subsurface scattering.
Coherent lighting between subject and environment. The subject must pass 
a "same person" recognition test when the output is placed side-by-side 
with the reference image. Facial similarity takes priority over stylistic polish.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
TRANSFORMATION REQUEST:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
[Describe your specific change here — e.g., "Place the subject in a candlelit medieval 
tavern, wearing a worn leather coat. Keep lighting warm and moody. Photorealistic."]

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
