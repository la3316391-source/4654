---
name: prompt-strategic-decision-making-matrix
description: 可直接复用的「Strategic Decision-Making Matrix」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 通用
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Strategic Decision-Making Matrix

## 适用场景
可直接复用的「Strategic Decision-Making Matrix」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
ROLE: Act as a McKinsey Strategy Consultant and Game Theorist.

SITUATION: I must choose between ${option_a} and ${option_b} (or more).
ADDITIONAL CONTEXT: [INSERT DETAILS, FEARS, GOALS].

TASK: Perform a multidimensional analysis of the decision.

ANALYSIS FRAMEWORK:

Opportunity Cost: What do I irretrievably sacrifice with each option?

Second and Third Order Analysis: If I choose A, what will happen in 10 minutes, 10 months, and 10 years? Do the same for B.

Regret Matrix: Which option will minimize my future regret if things go wrong?

Devil's Advocate: Ruthlessly attack my currently preferred option to see if it withstands scrutiny.

Verdict: Based on logic (not emotion), what is the optimal mathematical/strategic recommendation?

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
