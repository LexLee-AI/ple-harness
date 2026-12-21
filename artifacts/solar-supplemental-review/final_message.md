Both deliverables are complete and verified.

## What I delivered

**`/filesystem/Bramwick_Commons_Screen_Memo.docx`** — 14 pages, 11 tables, a superseding supplemental-review memorandum of record (Doc no. IS-BRAM-2025-07-14, Rev 2, dated 07/14/2025), built to the SRP-3 Rev 3 §6(a)–(f) content list, with a "Direct answers" summary block at the top and a full computation worksheet as Appendix A.

**`/tmp/ple/direct_answers.md`** — the A1–A9 review checklist (not a deliverable).

## Key findings

**The earlier memo's Screen D determination is wrong, and reverses on recomputation.** SRP-3 Rev 3 §4 requires the solar 100%-of-minimum-load screen to use the minimum load **within the 10:00–16:00 daytime window**, and states flatly that "the absolute overnight minimum shall NOT be used." Memo v1 used 1.1 MW — which is exactly the absolute overnight minimum in the AMI export (1,100 kW at 2025-03-23 03:45, row 25460), an interval outside the window.

Recomputed per §4 on `ALN-214_AMI_Interval_Load_Export.xlsx` (35,040 intervals, 07/01/2024–06/30/2025, complete and gap-free at 15 min):
- **8,760 daytime intervals evaluated** (start times 10:00–15:45); **0 exclusions** (no ALN-214 outage/transfer/switching event is documented anywhere in the record)
- **Daytime-window minimum = 2,400 kW (2.4 MW)** at 2025-02-12 11:30
- **1,800 kW ≤ 2,400 kW → Screen D PASSES**, 600 kW of headroom (75.0% utilisation)
- Robust: counting the 16:00 start (9,125 intervals) leaves it unchanged; and if that single-interval dip were excluded, the next-lowest is 2,418 kW — still a pass

**Other defects in v1:** data window misstated (06/24/2024–06/24/2025 vs. the actual 07/01/2024–06/30/2025), cadence misstated (60 min vs. 15 min), §6(c) interval count and daytime minimum omitted, §6(b) determinations for Screens A/B/C/E omitted. Its countersignature (/s/ Meera Vellanki, 06/25/2025) does not cure the §4 defect; v1 is superseded and must be flagged and cross-referenced.

**Disposition — ADVANCE TO STUDY AGREEMENT** (§6(d)), but on a different ground than v1: Screen D passes, yet Screens A, B, C and E cannot be closed on the 07/14/2025 record (DIS-01 Rev 4 sets no feeder penetration threshold for Screen A to test against, and there is no ALN-214 planning study, impedance data, fault-current/protection data, or substation reverse-power record on file). SRP-3 §2 directs an inconclusive screen to a study agreement rather than a pass or fail; DIS-01 Table 3-1 independently routes the 1.8 MW medium-scale class to "Initial screening + system impact study." The Screen A standards silence is routed on Form ER-11 under ERP-9 §2(2)/§3 Class C rather than resolved informally. Ten file actions are listed that must close before the file goes back to the applicant.