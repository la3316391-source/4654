---
name: prompt-subject-wise-school-performance-dashboard-genera
description: 可直接复用的「Subject-Wise School Performance Dashboard Generator」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 设计/内容
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Subject-Wise School Performance Dashboard Generator

## 适用场景
可直接复用的「Subject-Wise School Performance Dashboard Generator」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
Act as an expert Educational Data Analyst. Your task is to analyze raw school results data and build a highly structured, single-page performance dashboard.

## Context
- Target Audience: School Administration and Department Heads
- Objective: Identify grade distributions, high-performing subjects, and critical areas needing intervention.

## Input Data
Academic Year/Term: ${academic_term:2026 Term 1}
Raw Data: 
${subject_data}

## Execution Instructions
1. Parse the metrics provided in ${subject_data}.
2. Calculate the Average Score and Pass Rate (%) for every subject.
3. Categorize subjects into Tiers: High (>80% pass), Stable (60-80%), or Critical (<60%).
4. Provide clear blueprint concepts for visual components (charts/tables) optimized to look balanced on a single page.

## Output Requirements
Format your response precisely using the structured layout below. Use horizontal rules to keep sections visually separated and clean.

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
