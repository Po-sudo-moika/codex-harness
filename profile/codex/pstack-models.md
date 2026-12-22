# pstack model configuration

Per-role model overrides for pstack skills. On Codex, AGENTS.md loads the role mappings and effort. The pstack plugin reads the session hook setting from this file.

feature, refactoring: gpt-6.2-sol
bug-fix: gpt-6.2-sol
perf-issue: gpt-6.2-sol
hillclimb: gpt-6.2-sol
judgment and prose: gpt-6.2-sol
strongest judgment: gpt-6.2-astra
arena runners: gpt-6.2-astra, gpt-6.2-sol, gpt-6.1-terra, gpt-6-luna
arena cross-judge pool: gpt-6.2-astra, gpt-6.2-sol, gpt-6.1-terra, gpt-6-luna
swarm workers: gpt-6.2-sol
interrogate reviewers: gpt-6.2-astra, gpt-6.2-sol, gpt-6.1-terra, gpt-6-luna
thermos reviewers: gpt-6.2-sol
no-comments reviewer: gpt-6.2-sol

default effort: medium
session hook: off
