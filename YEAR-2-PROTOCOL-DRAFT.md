# Year 2 — draft protocol (NOT REGISTERED)

> **Status: draft for the student's decisions, 11 Dec 2026.** Nothing here is registered and no
> Year-2 question has been asked. It becomes a protocol only when the student makes the choices
> in §7, writes the registration in their own words and posts it on OSF and Zenodo. Asking
> restarts on the first daily run **after** that registration is public. Nothing is back-dated.
>
> Claude drafted this at the student's request. For ISEF 2028, the Research Plan, abstract, paper
> and poster must be the student's own writing. Use this page as a checklist, not as text to
> copy, and record the help in the AI-use log.

## 1. Why Year 2 starts now and not in autumn 2027

STRATEGY.md §1 rests on one asset: a daily record that **cannot be rebuilt later**. Year 1 asked
its last questions on **7 Dec 2026** (the freeze minus 4 days, so every question could settle by
11 Dec). Since then the daily job only records settlements. Each day before Year 2 is registered
is a day the panel can never recollect. So STRATEGY.md §2's "longitudinal turn" starts as soon as
it is registered, rather than in autumn 2027.

The Year-2 registration must disclose the break: no questions were asked from 8 Dec 2026 to its
first collection day.

## 2. What carries over unchanged from Year 1

- The estimator (N_eff on errors), both outcome scales, the block bootstrap and the
  event-clustered interval, Benjamini-Hochberg at 0.05, blinding until the freeze.
- The question design: **25 a day, 60% Type A (Kalshi macro) / 40% Type B (EDGAR filing)**, the
  same prompts, temperature 0, the §3.3 inclusion rules with the Year-2 freeze in place of
  11 Dec 2026, and the test-retest replicates of §5.4(d).
- The deviations that changed Year 1's analyses (for example 17, 18, 20, 27 and 30) become the
  starting plan, written into the registration rather than logged as deviations again.
- **A separate arm label** (for example `ws1_year2`), so no Year-2 row can enter a Year-1
  analysis, and no Year-1 row a Year-2 one.

## 3. Both Year-1 gaps closed from day one

1. **The filing generator obeys §3.3.** Year 1 never applied "the target quarter must have an
   expected filing date on or before the freeze" when it generated questions. From 22 Oct it asked
   299 questions that could not settle in time (deviation 30). In Year 2 the generator refuses a
   quarter whose filing deadline falls after the freeze.
2. **Analyses read only settlements recorded by the freeze.** `panel.RESOLVED_BY` gets the Year-2
   arm's freeze, as deviation 30 did for Year 1.

**Registered in advance, not discovered later:** near the freeze, filing questions dry up company
by company as each files its last quarter that can settle in time. Type A stays at 15 a day and
Type B shrinks, as it did in Year 1's settled panel. H1 is reported on each
question type beside the pooled H1, which alone decides it, with deviation 30's reading rule.

## 4. Models

**Anchor tier: the Year-1 survivors, same pinned ids, temperature 0.** `claude_sonnet`,
`claude_haiku`, `gpt_mid`, `gemini_flash`, `llama`, `qwen`, `deepseek` (M = 7), plus
`gpt_frontier` as the secondary, exactly as in PREREGISTRATION.md §3.1. `gpt_small` and
`gemini_flash_pro` were retired in October 2026 (deviations 24 and 25) and do not return.
**Registered retirement rule:** a model leaves on the day its provider retires it, or on the first
day the provider answers its pinned id with a different model, as Google did (deviation 25).
Nothing replaces it. A test that needs every member is judged on the task-days before the first
retirement, with the full-period run reported beside it. Year 1 had to add that rule for H3 and H6
afterwards (deviation 27).

**Generation tier (new): one current model per family, for six families.** Each is chosen on
registration day and its exact id is verified by a live call and written into the registration.
Ids are never guessed and never changed afterwards. Newer models may refuse a temperature setting,
as Sonnet 5 and the gpt-5 line did when Year 1 was registered (§3.1). See choice 2 in §7.

## 5. Hypotheses

- **Replication.** H1 to H6 tested again on Year-2 data, exactly as registered for Year 1. H1
  stays the primary hypothesis.
- **New, longitudinal, two-sided.** On the **same task-days**, the generation tier's mean error
  correlation differs from the anchor tier's, compared at equal panel size with one model per
  family. Which of the two Anthropic models stands for the anchor is fixed at registration.
  Comparing tiers on the same questions on the same days keeps market regime and question
  mix out of it. A Year-1 versus Year-2 trend for the anchor tier is reported as **descriptive
  only**, because market regime and question mix differ between the years.
- **Out-of-sample prediction.** From Year 1's final H1 fit, the student publishes a hashed,
  timestamped prediction of §5.3's form **before Year 2's first collection day**. All of Year 2 is
  its holdout. It is never revised, and a miss is reported as a miss.
- **H4's benchmark follows the panel size.** H4 matches the surviving M (deviation 17 (6)). SPF
  RECESS at M = 7 is already fixed from the pinned draws (deviation 27 (5)). If Year 2's panel
  size differs, its benchmark comes from the same pin and is fixed at registration.
- **CKA representation arm:** still deferred (§10.3). It does not need to hold up the restart:
  the open-weight models' weights do not change, so it can be computed later on the stored prompts.
  It needs far more memory than an 8 GB laptop and gets its own registration once compute is
  secured.

## 6. Budget

| | |
|---|---|
| Year-1 spend to 11 Dec 2026 (ledger) | **$20.91** of $200 ($20.79 study arm, $0.12 pilot) |
| Unspent | **$179.09** |
| Measured rate in Nov 2026, 8 models still asked | **$0.183 a day** (Sonnet $0.075 of it) |
| Anchor tier, asking 1 Jan to 7 Dec 2027 (341 days) at that rate | **≈ $62** |
| Generation tier | **unknown until priced:** a 3-day measured pilot under its own arm label and cap, outside every analysis |

**Proposed Year-2 arm cap: $120.** That is about $62 for the anchor and up to about $58 for the
generation tier, leaving about $59 for Year 3 or the CKA arm. If the pilot prices the generation
tier above what is left, the tier gets fewer models. The cap is never raised silently: the ledger
already refuses any call past an arm's cap.

## 7. Choices the student makes (recommended first)

| # | Choice | Recommended | Alternative |
|---|---|---|---|
| 1 | Freeze | **11 Dec 2027**, one blinded final look. It is the same calendar as Year 1, so both years ask about the same quarters in the same filing season and Type B thins in the same weeks. Results by mid-December, ahead of the Region 6 fair (about late January 2028). | Two phases with two registrations, freezing 30 Jun 2027 (for 2027 workshop deadlines) and 11 Dec 2027. Each look gets half the data, and a calm half-year may leave the stress leg untested. Year 1's results already carry the 2027 submissions. |
| 2 | Generation-tier models that refuse temperature 0 | **Admit them at their provider's default sampling.** Measure their sampling noise with the §5.4(d) replicates, and report the tier raw and disattenuated, labelled. | Admit only models that accept temperature 0. §9's sampling rule then holds everywhere, but the tier may miss the real frontier. |
| 3 | Near the freeze, when no filing question can settle | **Keep Type A at 15 a day and ask fewer questions.** Year 2's settled panel then has Year 1's shape. | Fill the battery with Type A where questions are eligible. |
| 4 | Year-2 arm cap | **$120** (§6) | Another amount, fixed at registration |
| 5 | CKA arm | **A separate registration once compute is secured** | Include it now |
| 6 | Arm label | **`ws1_year2`** | Any label not used before |

## 8. Steps to register, in order

1. Make the §7 choices.
2. Price the generation tier with the measured pilot (§9, item 6).
3. Land the code changes in §9 on `main`, with tests, except the `daily.yml` switch to the Year-2
   arm. The registration names the commit.
4. Write the registration in your own words, freeze it with a hash as PREREGISTRATION.md is
   frozen, and post it on OSF and Zenodo.
5. After Year 1's final look, publish the hashed Year-2 prediction, before day 1.
6. Record the Year-2 registration URL for the Year-2 arm's gate, and switch `daily.yml` to the
   Year-2 arm. Day 1 is the next daily run.

Year 1 keeps going alongside: the daily job keeps recording its settlements, including the 299
filing questions that settle from late January to April 2027. They stay out of Year 1's primary
analysis (deviation 30) and may be reported as exploratory.

## 9. Code changes Year 2 needs (none made yet)

1. `neff/config.py`: the Year-2 arm, its start and freeze, both tiers and the arm cap. A Year-2
   roster test like `tests/test_roster.py`.
2. `neff/tasks.py` and `neff/sources/edgar.py`: give the filing builder the arm's freeze and refuse
   a quarter whose filing deadline (`filing_deadline_gap`) falls after it. Today only Kalshi
   questions are capped at the freeze. Add a test that no Type B question can outlive the freeze.
3. `neff/panel.py`: a `RESOLVED_BY` entry for the Year-2 arm.
4. `neff/collect.py`: make the OSF gate per arm, so the Year-2 arm cannot collect before its own
   registration URL is committed.
5. `scripts/check_days.py`, `scripts/milestones.py`, `scripts/preflight.py`: the Year-2 window,
   with the last asking day at the freeze minus 4 days.
6. `.github/workflows/daily.yml`: `--arm ws1_year2` from day 1, never earlier, plus the pilot run
   for pricing.
7. `scripts/analyze.py` and the `h*` modules: an arm argument, the generation-tier contrast, and
   an unblinding gate tied to the Year-2 freeze.
8. `scripts/freeze_prereg.py`: freeze and check a second registration document.
