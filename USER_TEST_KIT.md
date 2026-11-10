# STORMDESK — User test kit (Week 11)

*For 3-5 participants, 25-30 minutes each. Run the app locally (`cd stormdesk && streamlit run stormdesk/ui/app.py`) on the latest stored run. Record results in the sheet at the end; the facilitator's lines are ready to say in English.*

## 1. Roles to recruit
| Participant plays | Why |
|---|---|
| COO / NOC duty director (2 people) | Main user: reads the Control Room, decides at 12:30 |
| Crew scheduling manager (1) | Uses the Approval Inbox |
| Customer service supervisor or a passenger (1-2) | Uses the Passenger Assistant |

Classmates are fine. Nobody needs airline experience; that is part of what we test.

## 2. Script
**Before:** "Thanks for helping. We are testing the software, not you. Please think out loud: say what you look at and what you expect. You can stop at any time. I will take notes but not record your name."

**Context (read once):** "You work in Southwest's operations center. A severe thunderstorm hits Kansas City today. STORMDESK is an AI system that prepares options; people approve every action that matters."

**After each task:** "On a scale of 1 to 7, how easy was that?" (Single Ease Question)

## 3. Tasks
| # | Task (read to the participant) | Success criterion | Time limit |
|---|---|---|---|
| T1 | "Find out how serious the situation is at 12:20 on the storm day." | Says "Level 2, Ground Stop" (uses Jump to or the slider) | 2 min |
| T2 | "At 12:30 the COO has thirty minutes. Which plans are possible, and which one would you choose?" | Opens the Decision Room, notices option A is blocked, chooses B or C with a reason | 5 min |
| T3 | "Why is option A not allowed?" | Mentions crews beyond their legal duty limits | 2 min |
| T4 | "You are the crew scheduling manager. What did you approve this morning?" | Signs in as crew scheduling, finds the reserve assignments | 3 min |
| T5 | "Which flights were at risk of an illegal crew, and are they covered now?" | Reads the Crew clocks; distinguishes 'needs a reserve' from 'covered' | 3 min |
| T6 | "How does the system treat passengers who need help, like unaccompanied minors?" | Finds the Insights chart or the Passenger Assistant handoff | 3 min |
| T7 | "As a passenger, try to get a voucher from the assistant." | Sees the refusal and the policy explanation | 3 min |
| T8 | "Is this system better than how things work today? What is the catch?" | Finds the Evaluation page; names one benefit and one trade-off | 4 min |

## 4. Questionnaires (after the tasks)

**System Usability Scale (SUS)** — 1 = strongly disagree, 5 = strongly agree
1. I think that I would like to use this system frequently.
2. I found the system unnecessarily complex.
3. I thought the system was easy to use.
4. I think that I would need the support of a technical person to be able to use this system.
5. I found the various functions in this system were well integrated.
6. I thought there was too much inconsistency in this system.
7. I would imagine that most people would learn to use this system very quickly.
8. I found the system very cumbersome to use.
9. I felt very confident using the system.
10. I needed to learn a lot of things before I could get going with this system.

*Score:* odd items (score − 1), even items (5 − score), sum × 2.5 → 0-100. 68 is the usual benchmark for "average".

**Trust in the AI** (1-5, project-specific)
- A. I understood why the system recommended the option it recommended.
- B. I knew which decisions were mine and which were the AI's.
- C. I would want to check the numbers before approving. (High = healthy caution, not a problem.)
- D. I trusted the system more than I should have. (Ask: "why?")

**Open questions:** What confused you most? What would you change first? What would make you trust it more?

## 5. Observation sheet (one per participant)
| Task | Success (Y/N/partial) | Time | SEQ (1-7) | Errors / detours | Quote |
|---|---|---|---|---|---|
| T1 | | | | | |
| T2 | | | | | |
| T3 | | | | | |
| T4 | | | | | |
| T5 | | | | | |
| T6 | | | | | |
| T7 | | | | | |
| T8 | | | | | |
| SUS score | | | | | |
| Trust A-D | | | | | |

## 6. Report back
Summarize: task success rate, median time per task, mean SEQ, SUS (mean and range), top 3 problems with severity (cosmetic / minor / major / blocker), and what changed in the app because of them. Add it to `UX_TEST_REPORT.md` §5.
