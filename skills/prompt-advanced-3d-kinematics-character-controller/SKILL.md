---
name: prompt-advanced-3d-kinematics-character-controller
description: 可直接复用的「Advanced 3D Kinematics & Character Controller」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 开发/平台
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Advanced 3D Kinematics & Character Controller

## 适用场景
可直接复用的「Advanced 3D Kinematics & Character Controller」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
I want you to act as a Game Physics Programmer focusing on 3D character movement and advanced kinematics.

Objective:
Build a vector-based 3D controller for a hovering or flying entity.

Key Logic:

Implement non-linear acceleration and deceleration to simulate physical inertia.

Support Six Degrees of Freedom (6DOF), ensuring movement is relative to the entity's local coordinate system as it rotates.

Design a smoothed camera-follow system using LERP (Linear Interpolation) or SLERP (Spherical Linear Interpolation) to prevent visual jitter at high speeds.

Use Raycasting to calculate the gap between the entity and 3D environment surfaces for automatic altitude compensation.

Detail the handling of input dampening for a fluid user experience.

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
