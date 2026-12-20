# Evidence record — Self-administered single-session psychological interventions (young people)

**Reviewed:** 2026-11-06, checked again 2026-12-20

**Status:** Supporting background evidence; no practical change recommended  
**Scope:** Internal evidence record only. Not a public efficacy claim.

## Reference
Ball, J., Meiser-Stedman, R., Thompson, Z., & Chiu, K. (2026). *Self-administered single-session interventions for mental health in young people: A systematic review and meta-analysis.* Journal of Child Psychology and Psychiatry, 67(11), 1918–1929. https://doi.org/10.1111/jcpp.70192

## Design and findings
Ball et al. report 25 publications, 5,628 participants aged 8–25 and 19 studies in their quantitative synthesis. Two counts need clarification. The following estimates describe the authors’ outcome groups.

- Anxiety-related outcomes, 11 estimates. Hedges’ g = −0.24 (95% CI −0.41 to −0.07).
- Outcomes grouped as depressive symptoms, 17 estimates. Hedges’ g = −0.11. The abstract and main text give a 95% CI of −0.22 to −0.02. Figure 3 and the subgroup section give −0.22 to −0.01.
- Both prediction intervals cross zero. The authors report substantial heterogeneity and about 24% of publications at high risk of bias.

## Verification on 20 December 2026

[Table 1 and its footnote](https://acamh.onlinelibrary.wiley.com/doi/10.1111/jcpp.70192) show that the 25 sample sizes sum to 5,628. Schleider and Weisz reported on the same 96 people in 2016 and 2018. Subtracting one occurrence leaves 5,532 entries. The number of unique participants remains unverified. Only the later report appears in Figure 3, so the duplicate table entry alone does not establish double weighting in a pooled estimate.

[Figure 3, page 7](https://ueaeprints.uea.ac.uk/id/eprint/103460/1/Child_Psychology_Psychiatry_-_2026_-_Ball_-_Self_administered_single_session_interventions_for_mental_health_in_young.pdf#page=7) has 11 anxiety labels and 17 depression labels, seven shared. That gives 21 distinct labels. The paper reports 19 studies. Their exact mapping to independent trials is unresolved. The Papini and Shapiro years differ between Table 1 and Figure 3.

The [reproduction script](../research/check_ball_2026.py) uses the printed estimates and rounded confidence limits to approximate a random-effects model by restricted maximum likelihood. It gives −0.241 for anxiety and −0.114 for the depression grouping. This checks the plotted arithmetic only. Several measures call for caution.

- [Riddleston et al., Table 2](https://pure.manchester.ac.uk/ws/files/274957073/Developing_an_interpretation_bias_modification_training_task_for_alleviating_loneliness_in_young_people.pdf#page=5). The post-training loneliness scores give g ≈ −0.366. The depression plot shows −0.37. The study assessed loneliness. Omitting this estimate alone gives approximately −0.105 (95% CI −0.215 to +0.004). This exploratory result is sensitive to rounding and model assumptions.
- [Howard et al., Methods and Table 2](https://kerryannhoward.com/wp-content/uploads/2021/05/JCAMH-Thesis-05.2018.pdf#page=8). The SSDS measured anticipated self-stigma about depression. The biological and control post-test means yield g ≈ −0.001. The input behind the plotted +0.13 remains unclear.
- [Fu et al., 2013, Table 3](https://pmc.ncbi.nlm.nih.gov/articles/PMC6987770/). Negative mood gives g ≈ +0.390, matching the figure. This measure includes several feelings.

## Relevance to coping.tools
The review reports small average differences across mixed outcomes in young people. The varied measures limit interpretation for depression specifically. It supports interest in accessible self-help delivery, not the effectiveness of any individual coping.tools action. The five coping.tools guides target practical support in the moment, are substantially shorter than many studied interventions, and have not been evaluated as the same intervention packages.

Potentially relevant trial directions for subsequent evidence review:
- Behavioural activation: *I feel low or shut down*.
- Intolerance of uncertainty: *My mind won't stop*.
- Psychological flexibility and perceived control: *There's too much at once* and *My mind won't stop*.

## Limitations and safety
The review covers predominantly young participants, with varied settings, interventions, comparators and follow-up. Outcomes cannot be generalized to all ages, immediate relief, or long-term effects. Clinical, crisis and suicide-prevention interventions must not be simplified into unsupervised exercises without separate safety assessment. No evidence from this review alone warrants replacing an existing guide or making a treatment-effectiveness claim.

## Evidence decision
**Add as indirect supporting background evidence only.** No public wording or exercise change. No new efficacy claim.

## Outstanding verification
An independent reviewer would need to reconcile the 19 reported studies with the plotted labels, verify outcomes against the extraction records, and check adverse events and risk of bias in all original publications. No individual participant data or original analysis files were used here. The full trial-level audit and independent human review remain open.
