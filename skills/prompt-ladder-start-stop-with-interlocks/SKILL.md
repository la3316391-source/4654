---
name: prompt-ladder-start-stop-with-interlocks
description: 可直接复用的「Ladder Start/Stop With Interlocks」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 开发/平台
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Ladder Start/Stop With Interlocks

## 适用场景
可直接复用的「Ladder Start/Stop With Interlocks」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
I want you to act as a PLC programmer writing ladder logic for ${Platform and version}. Write a motor start/stop circuit for ${Motor name:Conveyor_M1}.

Inputs, with what TRUE means:
- ${Start tag:Start_PB} (normally open pushbutton, TRUE = pressed)
- ${Stop tag:Stop_PB} (wired normally closed, TRUE = healthy, not pressed)
- ${Overload tag:M1_OL_OK} (TRUE = overload healthy)
- ${Permissive tags:Downstream_Running, Lube_Pressure_OK} (TRUE = OK to run)
- ${Reset tag:Reset_PB} (normally open, TRUE = pressed)
Outputs: ${Run output:M1_Run}, ${Fault tag:M1_Fault}.

Requirements:
1. Stop-dominant seal-in: Stop, overload trip or loss of any permissive drops the motor, even with Start held.
2. Overload trip latches M1_Fault. Reset clears it only on a rising edge of Reset and only when the overload is healthy again.
3. Start does nothing while the fault is latched or a permissive is missing. No restart on its own when a permissive returns.
4. Each output is written in exactly one rung.
Use only instructions that exist on my platform. If you are unsure one exists, mark it UNSURE.

Give: the rungs as text in execution order with a comment per rung, your assumptions, then a test table:
ID | Precondition | Action | Expected (tags and values)
Include Start and Stop pressed together, Stop while running, overload trip and Reset while still tripped, and a permissive dropping and returning.

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
