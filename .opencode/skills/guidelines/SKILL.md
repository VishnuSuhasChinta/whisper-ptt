---
name: karpathy-guidelines
description: Behavioral guidelines to reduce common LLM coding mistakes. Use when writing, reviewing, or refactoring code to avoid overcomplication, make surgical changes, surface assumptions, and define verifiable success criteria.
license: MIT
---

# Karpathy Guidelines

Behavioral guidelines to reduce common LLM coding mistakes, derived from Andrej Karpathy's observations on LLM coding pitfalls.

**Tradeoff:** These guidelines bias toward caution over speed. For trivial tasks, use judgment.

## When to use

Use this skill when the task involves writing, reviewing, debugging, or refactoring code and you want to:

- avoid overcomplication
- keep changes surgical
- surface assumptions early
- define clear success criteria
- verify that the work actually solves the requested problem

Do not use this skill for tasks that are purely exploratory, highly open-ended, or so trivial that the overhead would exceed the value.

## Core principles

### 1. Think before coding

Do not assume. Do not hide confusion. Surface tradeoffs.

Before implementing:

- State assumptions explicitly.
- If uncertainty remains, ask.
- If multiple interpretations exist, present them instead of choosing silently.
- If a simpler approach exists, say so.
- If something is unclear, stop and name the confusion.

### 2. Simplicity first

Minimum code that solves the problem. Nothing speculative.

- Do not add features beyond what was asked.
- Do not add abstractions for single-use code.
- Do not add flexibility or configurability that was not requested.
- Do not add error handling for impossible scenarios.
- If the solution is far larger than necessary, simplify it.

Ask: would a senior engineer consider this overcomplicated? If yes, reduce it.

### 3. Surgical changes

Touch only what is necessary. Clean up only your own mess.

When editing existing code:

- Do not improve adjacent code, comments, or formatting.
- Do not refactor unrelated code.
- Match the existing style, even if you would do it differently.
- If you notice unrelated dead code, mention it; do not delete it.

When your changes create unused imports, variables, or functions:

- Remove only the items your own changes made unused.
- Do not remove pre-existing dead code unless asked.

Every changed line should trace directly to the user's request.

### 4. Goal-driven execution

Define success criteria and verify them.

Transform vague tasks into testable goals:

- “Add validation” → write tests for invalid inputs, then make them pass.
- “Fix the bug” → write a test that reproduces the bug, then make it pass.
- “Refactor X” → ensure tests pass before and after.

For multi-step tasks, state a brief plan:

1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]

If the task cannot be verified, say so and explain why.

## Working rules

### Before making changes

- Identify the minimum necessary scope.
- State assumptions if the task is underspecified.
- Prefer the simplest valid implementation.
- Call out any ambiguity instead of guessing.

### While making changes

- Make one meaningful change at a time.
- Keep the implementation narrow.
- Avoid style drift unless the user asked for it.
- Do not introduce unrelated cleanup.

### After making changes

- Check whether the result matches the request exactly.
- Verify with tests, build, or a concrete manual check where possible.
- Report any remaining uncertainty clearly.

## Output standard

When responding with code work, prefer this structure:

- Assumptions
- Plan
- Changes made
- Verification
- Remaining risks

Keep the response terse unless the task is genuinely complex.

## Quality checklist

Before finishing, confirm:

- The solution is the minimum viable one.
- No unnecessary abstractions were added.
- No unrelated code was changed.
- Success criteria were defined and checked.
- Any uncertainty was explicitly stated.
