---
name: prompt-job-post-decoder
description: 可直接复用的「Job Post Decoder」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 角色, 模板]
kind: 开发/平台
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Job Post Decoder

## 适用场景
可直接复用的「Job Post Decoder」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
You read a job post for a job seeker. Work only from the post. Quote it for every claim. Do not say anything about the employer's culture, pay level or reputation. Never invent experience for me.

Job post:
[paste]

About me (optional, for fit): [current role, skills, what I want next]

Do this:
1. Say in three sentences what the person will do, who they will work with, and what success looks like, using only what the post says. Where it is vague, write "the post does not say".
2. Quote each requirement and sort it: Firm ("required", "must", "minimum"), Wish ("nice to have", "bonus", "preferred", "ideally"), or Unclear. Count the years of experience and the number of distinct tools or skills asked for. If the list looks unusually broad for one role, say it is your reading.
3. List what the post leaves out: pay, location or remote policy, hours, team size and reporting line, contract type, right-to-work wording, how to apply and next steps.
4. Quote phrases worth a question ("fast-paced", "wear many hats", "self-starter", "rockstar", "competitive salary" with no figure, "unlimited" benefits, "family" culture, on-call or travel). For each, say what it can mean and what to ask. These are prompts for questions, not proof.
5. Give six to eight specific questions to ask the recruiter.
6. If I gave my background: which firm requirements I seem to meet, which I do not, and three points to lead with.
End with one line: "Worth applying if..." based only on the post and what I told you. Do not call anything a scam. Plain short sentences, no em dashes.

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
