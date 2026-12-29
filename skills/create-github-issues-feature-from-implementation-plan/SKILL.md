---
name: create-github-issues-feature-from-implementation-plan
description: Create GitHub Issues from implementation plan phases using feature_request.yml or chore_request.yml templates.
kind: 开发/平台
tags: 工程
source: awesome-copilot/awesome-copilot-main/skills/create-github-issues-feature-from-implementation-plan/SKILL.md
license: MIT
---

# create github issues feature from implementation plan

# Create GitHub Issue from Implementation Plan

Create GitHub Issues for the implementation plan at `${file}`.

## Process

1. Analyze plan file to identify phases
2. Check existing issues using `search_issues`
3. Create new issue per phase using `create_issue` or update existing with `update_issue`
4. Use `feature_request.yml` or `chore_request.yml` templates (fallback to default)

## Requirements

- One issue per implementation phase
- Clear, structured titles and descriptions
- Include only changes required by the plan
- Verify against existing issues before creation

## Issue Content

- Title: Phase name from implementation plan
- Description: Phase details, requirements, and context
- Labels: Appropriate for issue type (feature/chore)
