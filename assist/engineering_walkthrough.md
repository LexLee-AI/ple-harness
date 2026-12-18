# Walkthrough section (drop-in for Stage 1 rubric #2, ~440 words)

> Rubric #2 wants: *walk through a concrete dev-set task and compare the agent's trajectory
> against a licensed engineer's workflow — where reasoning held up, where it took
> shortcuts, which domain skills separated passes from failures.*
> Facts below come from the `fire2` run (`fire-test-validation-memo`, harness v3.3
> `635316c`, score 0.2356, 26/48 criteria, 49/208 weighted points): `grade.json`
> (48 criteria), `trajectory.json` (46 steps, 1415 s, 976,332 in / 19,331 out tokens,
> 925,696 cached), verifier candidate 54,053 chars from 9 files in `/app/files/output`.

### Walkthrough: `fire-test-validation-memo` — what a licensed engineer checks, what the agent checked

**The task.** A project manager needs a validation memo: did the E119 companion CFD
simulation (131 min single-point endurance) validate against the certified Red Butte
furnace test (118 min)? The file server holds the firm's validation procedure, the test
report, the certification memo, amended burn data, a rev-D assembly drawing and a
peer-review checklist — no new runs.

**An engineer's workflow.** Read the governing procedure for what counts as the
certified value `D` and the acceptance criterion; confirm the simulated assembly is
the certified specimen; adopt `D = 118 min`, compute `E = S − D = +13 min`; compare
`|E|` with `10%·D = 11.8 min` and the validation uncertainty `±9 min`; back out the
largest `S` that clears the criterion (129.8 min); state what the exercise does and
does not establish, who may act on the rating, and the checklist disposition; write
the client paragraph.

**What the agent did (46 steps, 1,415 s, 0.996 M tokens).** It listed `/app/files`, read
the simulation CSV, the burn-data email, the validation procedure, the test report,
the certification memo and the rev-D geometry emails (steps 2–27), scripted the
arithmetic in Python, and wrote a 9-file, 54 kB memo package to `/app/files/output`
(the v3.3 output-contract fix). The whole numeric chain is right (criteria 17–20,
25–29, 43–45): `D = 118 min`, `S = 131 min`, `E = +13 min`, 11.8 min, ±9 min, largest
passing `S = 129.8 min`; so are both comparison pairs the manager asked for (45 min
separation in test and run; 85 °C vs 91 °C spread), the rights sentence ("Only
Ironwood (certifying PE) is entitled to act on the rating"), the stamp language, and
"no rework has been started". 26/48 criteria pass, 49/208 weighted points.

**Where it fell short — 22 criteria, 159 of 208 weighted points.** 18 of the 22 failure
reasons read "The memo does not state…": the through-wall-physics bias shared by both
heat paths (10 pts), that the inherited bias is non-conservative, that the lag on the
field-mean path rules out the steel-tie path as the sole cause, the corrective-scope
items (exposed-face boundary condition, cavity radiation, elevated-temperature
concrete properties), that "model fidelity remains unestablished by this exercise",
that no run identifier exists, and the checklist disposition (no item closed;
items 2, 3, 4, 5, 7, 9, 10 remain open). The agent answered the questions it was
asked and stopped: it did not volunteer the limitation sentences a reviewer needs
before signing. The domain skills that separated pass from fail were not solver runs
but *reading the procedure's definition of the criterion* and *stating the limits of
the evidence*.