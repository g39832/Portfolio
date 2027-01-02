# The 220-hour plan

Approved on 2027-01-01 with 236 hours. On 2027-01-02 the Linux part of Stage 1 was cut, 16 hours less. It replaces the four-year plan. The data is in `programs/devops.yaml`.

| Stage | Learn | Project | Test | Total | Running |
|---|---|---|---|---|---|
| 1. Bash scripting and automation | 14 | | 2 | 16 | 16 |
| 2. Git and Python | 36 | 10 | 2 | 48 | 64 |
| 3. Networking and Docker | 28 | | 2 | 30 | 94 |
| 4. CI/CD | 18 | 12 | 4 | 34 | 128: start applying |
| 5. AWS and Terraform | 34 | 12 | 4 | 50 | 178 |
| 6. Kubernetes, monitoring and recovery | 26 | 12 | 4 | 42 | 220: junior DevOps |

## Rules
- Write one stage at a time, when the one before it is nearly done. Grayson reviews each one before the next.
- Learn the basics properly. If a stage takes longer than its hours, change the hours.
- Nothing is deleted. All 118 topic lessons and all of Linux 1 stay open.
- Each stage ends with a test on a server, and you can take it early.
- Projects are real GitHub repositories: one app that grows over four projects.

## Stage 1 (written)
Since 2027-01-02 it's only bash scripting and automation: Grayson is fine with the Linux parts. 16 lessons, 2 homeworks, 1 boss and
a stage test of its own (`courses/linux1/stage.md`). The text tools (grep, sort, sed, awk, find) stay, because scripts are made of them.
Cron and timers moved to the end of the scripting module, so that there's a script to schedule. Estimated without videos: lessons 9.5 h,
homework 3.3 h, boss 0.8 h, test 1.5 h. That's about 15 h, and 16 in the plan.
The eight Linux modules are under `known` in `path.yaml`. They're open, but they never come up by themselves, not in quick study either.
Take a module out of `known` to put its lessons back.

## Next: Stage 2, Git and Python
Start from the topics `git` and `python`. Check first how long Stage 1 really took. Project 1 (service-checker) is part of it.
