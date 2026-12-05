---
created: 2026-02-12
last_updated: 2026-12-05
tags: #references #apa #academic #citations
---

# References

> **Purpose**: Central theoretical bibliography and reference list for the Athena framework and protocol library. All citations follow APA 7th edition format. Peer-reviewed and foundational academic works are organized by domain, followed by a separate Practitioner, Industry & Operational Works section.
>
> **Why this exists**: Athena synthesizes concepts from cognitive psychology, microeconomics, game theory, adversarial wargaming, intelligence analysis & OSINT, AI/ML research, and decision science. This reference list ensures every claim is traceable to its source — not opinion.
>
> **Verification policy**: AI-assembled citations are a known fabrication risk. Every DOI and arXiv URL in this file was programmatically verified against the Crossref API (`citation_verifier.py`) and live `arxiv.org/abs` checks on **5 December 2026** — **61/61 DOIs and 45/45 arXiv URLs resolved cleanly, 0 failures**. New citations are not added without passing the same check.

---

## Cognitive Psychology & Decision Science

Ariely, D. (2008). *Predictably irrational: The hidden forces that shape our decisions*. HarperCollins.

Cohen, J. (1988). *Statistical power analysis for the behavioral sciences* (2nd ed.). Lawrence Erlbaum Associates.

Festinger, L. (1957). *A theory of cognitive dissonance*. Row, Peterson and Company.

> **Note**: Original 1957 publisher was Row, Peterson (Stanford University Press reissued from 1962 onward). Grounds Athena's dissonance diagnostics and crisis thresholds (`PSY-82`, `SAF-170`).

Gigerenzer, G., & Goldstein, D. G. (1996). Reasoning the fast and frugal way: Models of bounded rationality. *Psychological Review, 103*(4), 650–669. <https://doi.org/10.1037/0033-295X.103.4.650>

Janis, I. L. (1972). *Victims of groupthink: A psychological study of foreign-policy decisions and fiascoes*. Houghton Mifflin.

Kahneman, D. (2011). *Thinking, fast and slow*. Farrar, Straus and Giroux.

Kahneman, D., & Tversky, A. (1979). Prospect theory: An analysis of decision under risk. *Econometrica, 47*(2), 263–292. <https://doi.org/10.2307/1914185>

Kruger, J., & Dunning, D. (1999). Unskilled and unaware of it: How difficulties in recognizing one's own incompetence lead to inflated self-assessments. *Journal of Personality and Social Psychology, 77*(6), 1121–1134. <https://doi.org/10.1037/0022-3514.77.6.1121>

Luft, J., & Ingham, H. (1955). The Johari window: A graphic model of interpersonal awareness. In *Proceedings of the Western Training Laboratory in Group Development*. University of California, Los Angeles.

Nickerson, R. S. (1998). Confirmation bias: A ubiquitous phenomenon in many guises. *Review of General Psychology, 2*(2), 175–220. <https://doi.org/10.1037/1089-2680.2.2.175>

Simon, H. A. (1956). Rational choice and the structure of the environment. *Psychological Review, 63*(2), 129–138. <https://doi.org/10.1037/h0042769>

Simon, H. A. (1972). Theories of bounded rationality. In C. B. McGuire & R. Radner (Eds.), *Decision and organization* (pp. 161–176). North-Holland Publishing Company.

Tetlock, P. E., & Gardner, D. (2015). *Superforecasting: The art and science of prediction*. Crown Publishers.

Thaler, R. H. (1980). Toward a positive theory of consumer choice. *Journal of Economic Behavior & Organization, 1*(1), 39–60. <https://doi.org/10.1016/0167-2681(80)90051-7>

Tversky, A., & Kahneman, D. (1974). Judgment under uncertainty: Heuristics and biases. *Science, 185*(4157), 1124–1131. <https://doi.org/10.1126/science.185.4157.1124>

---

## Microeconomics & Decision Theory

Bailey, D. H., & López de Prado, M. (2012). The Sharpe ratio efficient frontier. *The Journal of Risk, 15*(2), 3–44. <https://doi.org/10.21314/jor.2012.255>

> **Note**: Introduces the Probabilistic Sharpe Ratio (PSR) and Minimum Track Record Length (MinTRL) accounting for skewness and excess kurtosis in non-normal return distributions. Grounds non-normal sample-size inflation gates in `TRD-367`.

Bailey, D. H., & López de Prado, M. (2014). The deflated Sharpe ratio: Correcting for selection bias, backtest overfitting, and non-normality. *The Journal of Portfolio Management, 40*(5), 94–107. <https://doi.org/10.3905/jpm.2014.40.5.094>

> **Note**: Extends PSR to adjust for multiple-testing selection bias across M strategy trials (Deflated Sharpe Ratio, DSR). Grounds parameter-sweep overfitting audits across Athena's trading risk stack.

Belton, V., & Stewart, T. J. (2002). *Multiple criteria decision analysis: An integrated approach*. Springer. <https://doi.org/10.1007/978-1-4615-1495-4>

Bengen, W. P. (1994). Determining withdrawal rates using historical data. *Journal of Financial Planning, 7*(4), 171–180.

> **Note**: Originator of the 4% safe withdrawal rate ("SAFEMAX") later corroborated by Cooley, Hubbard, & Walz (1998).

Bernoulli, D. (1738). Specimen theoriae novae de mensura sortis [Exposition of a new theory on the measurement of risk]. *Commentarii Academiae Scientiarum Imperialis Petropolitanae, 5*, 175–192. [English translation: *Econometrica, 22*(1), 23–36, 1954]

> **Note**: Bernoulli's 1738 paper is the origin of *expected utility theory*. He demonstrated that the subjective value of wealth is logarithmic (concave), not linear — resolving the St. Petersburg Paradox. This foundation underlies every utility-based decision framework in the Athena protocol library, including Protocol 330 (EEV).

Coase, R. H. (1937). The nature of the firm. *Economica, 4*(16), 386–405. <https://doi.org/10.1111/j.1468-0335.1937.tb00002.x>

> **Note**: Established transaction and internal coordination costs as the economic determinant of firm boundaries — the baseline inverted by solo AI-augmented ("bionic") production economics.

Condorcet, M. de. (1785). *Essai sur l'application de l'analyse à la probabilité des décisions rendues à la pluralité des voix* [Essay on the application of analysis to the probability of majority decisions]. Imprimerie Royale.

> **Note**: Introduced pairwise majority-voting social choice (the Condorcet criterion). Grounds Gate 4 of Protocol 106's catalog procurement pipeline (head-to-head round-robin tournaments across MCDA finalists) and serves as the baseline contrasted against Reciprocal Rank Fusion in Cormack et al. (2009).

Cooley, P. L., Hubbard, C. M., & Walz, D. T. (1998). Retirement savings: Choosing a withdrawal rate that is sustainable. *AAII Journal, 20*(2), 16–21.

> **Note**: The "Trinity Study", empirically confirming Bengen's (1994) sustainable withdrawal bounds across multi-asset portfolios.

Deb, K., Pratap, A., Agarwal, S., & Meyarivan, T. (2002). A fast and elitist multiobjective genetic algorithm: NSGA-II. *IEEE Transactions on Evolutionary Computation, 6*(2), 182–197. <https://doi.org/10.1109/4235.996017>

> **Note**: NSGA-II is the canonical algorithm for multi-objective Pareto optimization — finding the set of non-dominated solutions along a trade-off frontier. Referenced conceptually in Protocol 49 §49.9 (Pushing the Pareto Frontier) where Athena's architecture shifts the efficiency-robustness frontier outward.

Fishburn, P. C. (1967). Additive utilities with incomplete product sets: Application to priorities and assignments. *Operations Research, 15*(3), 537–542. <https://doi.org/10.1287/opre.15.3.537>

Friedman, M., & Savage, L. J. (1948). The utility analysis of choices involving risk. *Journal of Political Economy, 56*(4), 279–304. <https://doi.org/10.1086/256692>

> **Note**: Friedman & Savage proposed a double-inflection utility function — concave at low and high wealth, convex in between — to explain why people simultaneously buy insurance (risk-averse) and lottery tickets (risk-seeking). This is the theoretical foundation of Protocol 330's Economic Expected Value (EEV) framework.

Goodhart, C. A. E. (1975). Problems of monetary management: The U.K. experience. In *Papers in monetary economics* (Vol. 1). Reserve Bank of Australia.

> **Note**: Original formulation of Goodhart's Law ("any observed statistical regularity will tend to collapse once pressure is placed upon it for control purposes"), later restated concisely by Strathern (1997). Grounds Athena's holdout evaluation discipline and proxy-metric red-team checks (`docs/BENCHMARKS.md`).

Hanley, J. A., & Lippman-Hand, A. (1983). If nothing goes wrong, is everything all right? Interpreting zero numerators. *JAMA, 249*(13), 1743–1745. <https://doi.org/10.1001/jama.1983.03330370053031>

> **Note**: Formalized the "Rule of Three": observing zero adverse events in N trials still implies an upper 95% confidence bound on true event probability of approximately `3/N`. Grounds Protocol 500's Law #1 finite-sample ruin-gate discipline (treating literal `0.00%` observed ruin in finite draws as a sample-size artifact rather than proof of zero hazard).

Hirschman, A. O. (1970). *Exit, voice, and loyalty: Responses to decline in firms, organizations, and states*. Harvard University Press.

> **Note**: Canonical taxonomy contrasting economic exit (leaving a deteriorating relationship or vendor) with political voice (negotiating repair) — grounding Athena's bounded "Exit Over Voice" heuristic for SLA breaches and zero-capacity counterparties.

Kelly, J. L., Jr. (1956). A new interpretation of information rate. *Bell System Technical Journal, 35*(4), 917–926. <https://doi.org/10.1002/j.1538-7305.1956.tb03809.x>

MacLean, L. C., Thorp, E. O., & Ziemba, W. T. (Eds.). (2011). *The Kelly capital growth investment criterion: Theory and practice* (World Scientific Handbook in Financial Economics Series, Vol. 3). World Scientific Publishing. <https://doi.org/10.1142/7598>

> **Note**: Compiles Kelly-criterion growth vs. drawdown theorems (including fractional Kelly variance compression). Referenced directly in `zenith-execution` and `structural-trading-gate` for half-Kelly and one-third Kelly position sizing bounds.

Mas-Colell, A., Whinston, M. D., & Green, J. R. (1995). *Microeconomic theory*. Oxford University Press.

Nelson, P. (1970). Information and consumer behavior. *Journal of Political Economy, 78*(2), 311–329. <https://doi.org/10.1086/259630>

> **Note**: Nelson's distinction between *search goods* (quality assessable before purchase) and *experience goods* (quality assessable only through use) explains why [The Athena Manifesto](MANIFESTO.md) and [What's Enforced in Code](../README.md#whats-enforced-in-code-vs-by-prompt) prescribe a personal trial rather than claiming spec-sheet superiority: compounding personalization is an experience good by construction — its value is a function of *your* accumulated context, which cannot exist before you use it.

Pareto, V. (1896). *Cours d'économie politique* [Course of political economy]. F. Rouge.

> **Note**: Pareto's work established the concept of *Pareto optimality* — a state where no dimension can be improved without degrading another. In Athena, this underpins Protocol 49 (Efficiency vs Robustness Trade-off): you operate on a Pareto frontier and choose your position explicitly. Protocol 106 (Min-Max Optimization) extends this to multi-brand catalog procurement (`CS-007`) via non-dominated frontier extraction and normalized Kneedle elbow detection (Satopaa et al., 2011).

Peters, O. (2011). Optimal leverage from non-ergodicity. *Quantitative Finance, 11*(11), 1593–1602. <https://doi.org/10.1080/14697688.2010.513338> (<https://arxiv.org/abs/0902.2965>)

> **Note**: Companion paper to Peters (2019), deriving Kelly-optimal leverage directly from time-average growth rate maximization under multiplicative dynamics.

Peters, O. (2019). The ergodicity problem in economics. *Nature Physics, 15*(12), 1216–1221. <https://doi.org/10.1038/s41567-019-0732-0>

> **Note**: Peters formalized why time-average growth and ensemble-average (expected value) diverge for multiplicative processes — the mathematical reason a positive-EV bet can still be a guaranteed path to ruin for an individual who must live through the sequence. This grounds Law #1 (No Irreversible Ruin) and the trading-risk protocols: Athena evaluates decisions on the *time-average* (your one life, played sequentially), not the ensemble average (a million parallel yous). Together with Kelly (1956), this is the quantitative backbone of the ruin-check gate.

Piketty, T. (2014). *Capital in the twenty-first century* (A. Goldhammer, Trans.). Belknap Press of Harvard University Press. (Original work published 2013)

> **Note**: Formulates the `r > g` capital-concentration thesis contrasted against democratized AI production tools in Athena's sovereign economics models.

Roy, B. (1991). The outranking approach and the foundations of ELECTRE methods. *Theory and Decision, 31*(1), 49–73. <https://doi.org/10.1007/BF00134132>

Saaty, T. L. (1980). *The analytic hierarchy process: Planning, priority setting, resource allocation*. McGraw-Hill.

> **Note on MCDA**: Multi-Criteria Decision Analysis (MCDA) is a family of methods, not a single paper. Athena's implementation draws primarily from weighted-sum models (Fishburn, 1967) and pairwise comparison (Saaty, 1980). See also Belton & Stewart (2002).

Satopaa, V., Albrecht, J., Irwin, D., & Raghavan, B. (2011). Finding a "Kneedle" in a haystack: Detecting knee points in system behavior. In *2011 31st International Conference on Distributed Computing Systems Workshops* (pp. 166–171). IEEE. <https://doi.org/10.1109/ICDCSW.2011.20>

> **Note**: Formalizes scale-invariant knee/elbow detection by normalizing discrete trade-off curves onto `[0, 1] x [0, 1]` and maximizing perpendicular distance above the endpoint chord. Grounds Protocol 106 v3.0's automated Python Pareto elbow detector across heterogeneous multi-brand procurement (`CS-007`).

Strathern, M. (1997). "Improving ratings": Audit in the British university system. *European Review, 5*(3), 305–321. <https://doi.org/10.1002/(sici)1234-981x(199707)5:3%3C305::aid-euro184%3E3.0.co;2-4>

> **Note**: Source of the canonical restatement of Goodhart's Law (1975): "When a measure becomes a target, it ceases to be a good measure."

von Neumann, J., & Morgenstern, O. (1944). *Theory of games and economic behavior*. Princeton University Press.

> **Note**: vNM formalized the axiomatic foundation of expected utility theory — completeness, transitivity, continuity, and independence. Their utility function is the standard against which all decision-under-uncertainty frameworks (including Friedman-Savage and Prospect Theory) are measured. Referenced in Protocol 330 (EEV).

---

## Game Theory, Open Games & Strategic Decision Science

> **Why this section exists**: Athena's capstone decision protocol (Protocol 500: GTO Problem Solver), Game Taxonomy (Protocol 422), and decision engine (`gto_engine.py`) address real-world strategic conflict, negotiation, and resource allocation. Real-world decisions violate textbook closed-game assumptions (unknown players, incomplete information, unmodeled moves, and non-ergodic ruin). This section grounds Athena's mathematical screening and strategic heuristics in formal game theory and decision science under uncertainty.

Blackwell, D. (1956). An analog of the minimax theorem for vector payoffs. *Pacific Journal of Mathematics, 6*(1), 1–8. <https://doi.org/10.2140/pjm.1956.6.1>

> **Note**: Blackwell introduced approachability theory and vector-valued payoffs for multi-objective repeated games. This grounds Athena's handling of multiple non-fungible utility dimensions (e.g., financial capital vs reputational standing vs physical survival) in Protocol 500 §1 and Protocol 180: non-negotiable existential dimensions are evaluated as hard constraints (screen first, rank second) rather than blended into scalar expected-value sums.

Brandenburger, A. M., & Nalebuff, B. J. (1996). *Co-opetition*. Currency Doubleday.

> **Note**: Introduced the PARTS model (Players, Added values, Rules, Tactics, Scope) for auditing business ecosystems beyond static binary zero-sum conflict. Referenced in Protocol 500 §0.5 and Protocol 422 for mapping boundary expansions and positive-sum value creation.

Fisher, R., & Ury, W. (1981). *Getting to yes: Negotiating agreement without giving in*. Houghton Mifflin.

> **Note**: Introduced BATNA (Best Alternative to a Negotiated Agreement) and principled interest-based negotiation. Directly grounds Athena's `power-inversion` and `consiglieri-protocol` negotiation skills.

Fudenberg, D., & Maskin, E. (1986). The folk theorem in repeated games with discounting or with incomplete information. *Econometrica, 54*(3), 533–554. <https://doi.org/10.2307/1911307>

> **Note**: Established the formal conditions under which cooperative equilibria can be sustained indefinitely in repeated games through credible threats of punishment. Underpins Athena's defection response matrix (Protocol 500 §4D) across repeated interaction horizons.

Fudenberg, D., & Tirole, J. (1985). Preemption and rent equalization in the adoption of new technology. *Review of Economic Studies, 52*(3), 383–401. <https://doi.org/10.2307/2297660>

> **Note**: Modeled timing games and the strategic trade-off between first-mover preemption and waiting for information resolution. Formalizes Path E in Protocol 500 (Option Value of Delay vs Preemption).

Gilboa, I., & Schmeidler, D. (1989). Maxmin expected utility with non-unique prior. *Journal of Mathematical Economics, 18*(2), 141–153. <https://doi.org/10.1016/0304-4068(89)90018-9>

> **Note**: Formalized decision-making under Knightian ambiguity (multiple plausible priors), establishing maxmin expected utility as a robust criterion when probabilities cannot be empirically identified. Implemented in `gto_engine.py`'s maximin floor optimization.

Halpern, J. Y., & Rego, L. C. (2014). Extensive games with possibly unaware players. *Mathematical Social Sciences, 70*, 42–58. <https://doi.org/10.1016/j.mathsocsci.2012.11.002>

> **Note**: Extends extensive-form games to players who are unaware of certain actions until revealed. Directly grounds Athena's handling of open games: because players cannot anticipate all unmodeled moves or rule changes, survival requires structural downside bounding (position limits, defined-risk structures) rather than optimizing over a closed game tree.

Harsanyi, J. C. (1967). Games with incomplete information played by "Bayesian" players, Part I: The basic model. *Management Science, 14*(3), 159–182. <https://doi.org/10.1287/mnsc.14.3.159>

> **Note**: Founded the theory of games with asymmetric and incomplete information by modeling player types via common priors. Grounds Protocol 422 Rule 4 (separating stochastic noise from hidden information) and Protocol 500 Path D (cheap probes to screen counterparty types).

Heifetz, A., Meier, M., & Schipper, B. C. (2006). Interactive unawareness. *Journal of Economic Theory, 130*(1), 78–94. <https://doi.org/10.1016/j.jet.2005.02.007>

> **Note**: Provided the epistemic foundation for modeling mutual unawareness in multi-agent environments. Complements Halpern & Rego (2014) in formalizing the limits of textbook closed-world game theory.

Maynard Smith, J., & Price, G. R. (1973). The logic of animal conflict. *Nature, 246*(5427), 15–18. <https://doi.org/10.1038/246015a0>

> **Note**: Introduced the Hawk-Dove game and the concept of Evolutionarily Stable Strategies (ESS). Demonstrates that conflict games with costly escalation are fundamentally mixed-motive, not zero-sum, motivating structural de-escalation and commitment devices in Protocol 500 §4D.

Myerson, R. B. (1998). Population uncertainty and Poisson games. *International Journal of Game Theory, 27*(3), 375–392. <https://doi.org/10.1007/s001820050079>

> **Note**: Formally models games where the number of players is an unobserved random variable (Poisson distributed). Grounds Athena's Balance-Sheet Census (Protocol 500 §0.5): evaluating exposure across unknown potential participants by separating capacity to intervene from willingness to act.

Savage, L. J. (1951). The theory of statistical decision. *Journal of the American Statistical Association, 46*(253), 55–67. <https://doi.org/10.1080/01621459.1951.10500768>

> **Note**: Introduced the minimax regret decision criterion. Implemented in `gto_engine.py` (`compute_robustness`) to select policies that minimize worst-case opportunity loss across uncertain future scenarios.

Schelling, T. C. (1960). *The strategy of conflict*. Harvard University Press.

> **Note**: The foundational work on strategic commitment, focal points (Schelling points), and mixed-motive bargaining. Grounds Protocol 500 §4D (binding commitment devices, escrow, and staged execution) when parties operate under high mutual dependency.

Taleb, N. N. (2007). *The black swan: The impact of the highly improbable*. Random House.

> **Note**: Chapter 9 introduces the *Ludic Fallacy* — the fatal mistake of confusing the clean, bounded uncertainty of games (dice, casinos, textbook payoff matrices) with the open-ended, fat-tailed uncertainty of real life. Underpins Athena's refusal to compute closed Nash equilibria for real-world dilemmas, mandating structural exposure bounds (Law #1) and fail-closed ruin screening instead.

Wu, J., & Axelrod, R. (1995). How to cope with noise in the iterated prisoner's dilemma. *Journal of Conflict Resolution, 39*(1), 183–189. <https://doi.org/10.1177/0022002795039001008>

> **Note**: Demonstrated that in the presence of noise (misimplementation or misperception of moves), standard Tit-for-Tat triggers endless mutual defection loops. Generous Tit-for-Tat and Contrite Tit-for-Tat restore cooperation through calibrated tolerance, directly grounding Athena's noise-tolerant relational defection responses in Protocol 500 §4D.

### Adversarial Wargaming & Strategic Simulation

Black, S., & Darken, C. (2024). Scaling artificial intelligence for digital wargaming in support of decision-making. *arXiv preprint arXiv:2402.06075*. <https://arxiv.org/abs/2402.06075>

> **Note**: Presented at NATO STO-MP-MSG-207 (2023). Evaluates scaling AI agents for interactive digital wargaming in decision-support contexts. Grounds Athena's branching scenario wargaming engine (`src/athena/intelligence/wargame.py`).

Boyd, J. R. (2018). *A discourse on winning and losing* (G. T. Hammond, Ed.). Air University Press. (Original work published 1987)

> **Note**: Formalizes the OODA (Observe–Orient–Decide–Act) tempo loop and maneuver-warfare decision cycles cited in `docs/FEATURES.md`, `MTA-420`, and `CRE-052`.

Caffrey, M. B., Jr. (2019). *On wargaming: How wargames have shaped history and how they may shape the future* (Newport Paper No. 43). Naval War College Press.

Perla, P. P. (1990). *The art of wargaming: A guide for professionals and hobbyists*. Naval Institute Press.

> **Note**: Perla's canonical separation of wargaming from operations research / systems analysis — centering human decisions under imperfect information and adaptive adversary reaction — underpins Athena's multi-move tabletop simulations, pre-mortem red-teaming, and `/416-agent-swarm` stress-testing.

---

## Intelligence Analysis, Operational OSINT & Behavioral Forensics

Dawes, R. M. (1979). The robust beauty of improper linear models in decision making. *American Psychologist, 34*(7), 571–582. <https://doi.org/10.1037/0003-066X.34.7.571>

Douglas, J. E., Burgess, A. W., Burgess, A. G., & Ressler, R. K. (2013). *Crime classification manual: A standard system for investigating and classifying violent crime* (3rd ed.). Wiley.

Grove, W. M., & Meehl, P. E. (1996). Comparative efficiency of informal (subjective, impressionistic) and formal (mechanical, algorithmic) prediction procedures: The clinical–statistical controversy. *Psychology, Public Policy, and Law, 2*(2), 293–323. <https://doi.org/10.1037/1076-8971.2.2.293>

Grove, W. M., Zald, D. H., Lebow, B. S., Snitz, B. E., & Nelson, C. (2000). Clinical versus mechanical prediction: A meta-analysis. *Psychological Assessment, 12*(1), 19–30. <https://doi.org/10.1037/1040-3590.12.1.19>

> **Note**: Together with Dawes (1979) and Grove & Meehl (1996), this meta-analysis across 136 studies establishes that structured mechanical scoring rules systematically match or outperform unstructured subjective clinical/expert judgment. Grounds Athena's quantitative screening gates (`src/athena/intelligence/ucds_validator.py`) against charismatic persuasion or narrative bias.

Hazelwood, R. R., & Napier, M. R. (2004). Crime scene staging and its detection. *International Journal of Offender Therapy and Comparative Criminology, 48*(6), 744–759. <https://doi.org/10.1177/0306624X04268298>

Heuer, R. J., Jr. (1999). *Psychology of intelligence analysis*. Center for the Study of Intelligence, Central Intelligence Agency.

> **Note**: Foundational intelligence methodology text detailing cognitive pathologies in intelligence assessment — mirror imaging, confirmation bias, premature closure, and vividness bias — and formalizing Analysis of Competing Hypotheses (ACH) to weigh disconfirming evidence before synthesis. Directly informs Protocol 580 (`/osint`) and Athena's counterfactual validation gates.

Keppel, R. D., & Weis, J. G. (2004). The rarity of "unusual" dispositions of victim bodies: Staging and posing. *Journal of Forensic Sciences, 49*(6), Article JFS2004033. <https://doi.org/10.1520/JFS2004033>

Office of the United Nations High Commissioner for Human Rights, & Human Rights Center, UC Berkeley School of Law. (2022). *Berkeley protocol on digital open source investigations: A practical guide on the effective use of digital open source information in investigating violations of international criminal, human rights and humanitarian law* (HR/PUB/20/2). United Nations.

> **Note**: Sets international evidentiary standards for open-source intelligence (OSINT): source provenance preservation, verification triage, and cognitive-bias safeguards when synthesizing public registries and digital footprints (`RSC-580`, `operational-osint`, `/osint`).

Pherson, R. H., & Heuer, R. J., Jr. (2020). *Structured analytic techniques for intelligence analysis* (3rd ed.). CQ Press.

Schlesinger, L. B., Gardenier, A., Jarvis, J., & Sheehan-Cook, J. (2014). Crime scene staging in homicide. *Journal of Police and Criminal Psychology, 29*(1), 44–51. <https://doi.org/10.1007/s11896-012-9114-6>

> **Note**: Together with Douglas et al. (2013), Hazelwood & Napier (2004), and Keppel & Weis (2004), this Behavioral Investigative Analysis (BIA) literature characterizes deliberate staging indicators, impression management, and behavioral inconsistency detection — grounding Protocol 585 (`PSY-585`).

---

## AI, Machine Learning & Retrieval-Augmented Generation

Besta, M., Blach, N., Kubicek, A., Gerstenberger, R., Podstawski, M., Gianinazzi, L., Gajda, J., Lehmann, T., Niewiadomski, H., Nyczyk, P., & Hoefler, T. (2024). Graph of thoughts: Solving elaborate problems with large language models. *Proceedings of the AAAI Conference on Artificial Intelligence, 38*(16), 17682–17690. <https://doi.org/10.1609/aaai.v38i16.29720> (<https://arxiv.org/abs/2308.09687>)

Brown, T. B., Mann, B., Ryder, N., Subbiah, M., Kaplan, J., Dhariwal, P., Neelakantan, A., Shyam, P., Sastry, G., Askell, A., Agarwal, S., Herbert-Voss, A., Krueger, G., Henighan, T., Child, R., Ramesh, A., Ziegler, D. M., Wu, J., Winter, C., ... Amodei, D. (2020). Language models are few-shot learners. *Advances in Neural Information Processing Systems, 33*, 1877–1901. <https://arxiv.org/abs/2005.14165>

Dell'Acqua, F., McFowland, E., III, Mollick, E. R., Lifshitz-Assaf, H., Kellogg, K., Rajendran, S., Krayer, L., Candelon, F., & Lakhani, K. R. (2023). Navigating the jagged technological frontier: Field experimental evidence of the effects of AI on knowledge worker productivity and quality. *Harvard Business School Technology & Operations Management Unit Working Paper No. 24-013*. <https://doi.org/10.2139/ssrn.4573321>

Du, Y., Li, S., Torralba, A., Tenenbaum, J. B., & Mordatch, I. (2023). Improving factuality and reasoning in language models through multiagent debate. *arXiv preprint arXiv:2305.14325*. <https://arxiv.org/abs/2305.14325>

Khattab, O., Singhvi, A., Maheshwari, P., Zhang, Z., Santhanam, K., Vardhamanan, S., Haq, S., Sharma, A., Joshi, T. T., Moazam, H., Miller, H., Zaharia, M., & Potts, C. (2023). DSPy: Compiling declarative language model calls into self-improving pipelines. *arXiv preprint arXiv:2310.03714*. <https://arxiv.org/abs/2310.03714>

Lee, H., Xu, J., Seely, J., Lee, D., Sojoudi, S., Zaharia, M., & Tang, Y. (2026). Recursive self-improvement through multi-agent self-supervision. *arXiv preprint arXiv:2610.12176*. <https://arxiv.org/abs/2610.12176>

Lewis, P., Perez, E., Piktus, A., Petroni, F., Karpukhin, V., Goyal, N., Küttler, H., Lewis, M., Yih, W., Rocktäschel, T., Riedel, S., & Kiela, D. (2020). Retrieval-augmented generation for knowledge-intensive NLP tasks. *Advances in Neural Information Processing Systems, 33*, 9459–9474. <https://arxiv.org/abs/2005.11401>

Liang, T., He, Z., Jiao, W., Wang, X., Wang, Y., Wang, R., Yang, Y., Shi, S., & Tu, Z. (2024). Encouraging divergent thinking in large language models through multi-agent debate. *Proceedings of the 2024 Conference on Empirical Methods in Natural Language Processing*, 17889–17904. <https://doi.org/10.18653/v1/2024.emnlp-main.992> (<https://arxiv.org/abs/2305.19118>)

Liu, N. F., Lin, K., Hewitt, J., Paranjape, A., Bevilacqua, M., Petroni, F., & Liang, P. (2024). Lost in the middle: How language models use long contexts. *Transactions of the Association for Computational Linguistics, 12*, 157–173. <https://doi.org/10.1162/tacl_a_00638> (<https://arxiv.org/abs/2307.03172>)

Liu, Y., Wang, R., Chu, Y., Hao, B., Lin, Y., Liu, S., & Shao, M. (2026). RouteGoT: Node-adaptive routing for cost-efficient graph of thoughts reasoning. *arXiv preprint arXiv:2603.05818*. <https://arxiv.org/abs/2603.05818>

Pandey, T., Ghukasyan, A., Goktas, O., & Radha, S. K. (2025). Adaptive graph of thoughts: Test-time adaptive reasoning unifying chain, tree, and graph structures. *arXiv preprint arXiv:2502.05078*. <https://arxiv.org/abs/2502.05078>

Radha, S. K., Jelyani, Y. N., Ghukasyan, A., & Goktas, O. (2024). Iteration of thought: Leveraging inner dialogue for autonomous large language model reasoning. *arXiv preprint arXiv:2409.12618*. <https://arxiv.org/abs/2409.12618>

Schmitt, J. (2025). Extremal descendant integrals on moduli spaces of curves: An inequality discovered and proved in collaboration with AI. *arXiv preprint arXiv:2512.14575*. <https://arxiv.org/abs/2512.14575>

Wei, J., Wang, X., Schuurmans, D., Bosma, M., Ichter, B., Xia, F., Chi, E., Le, Q., & Zhou, D. (2022). Chain-of-thought prompting elicits reasoning in large language models. *Advances in Neural Information Processing Systems, 35*, 24824–24837. <https://arxiv.org/abs/2201.11903>

Woodruff, D. P., Cohen-Addad, V., Jain, L., Mao, J., Zuo, S., Bateni, M., Branzei, S., Brenner, M. P., Chen, L., Feng, Y., Fortnow, L., Fu, G., Guan, Z., Hadizadeh, Z., Hajiaghayi, M. T., JafariRaviz, M., Javanmard, A., Karthik, C. S., Kawarabayashi, K., ... Mirrokni, V. (2026). Accelerating scientific research with Gemini: Case studies and common techniques. *arXiv preprint arXiv:2602.03837*. <https://arxiv.org/abs/2602.03837>

Wu, Y., Zhang, L., Zhang, X., Chang, J., Li, P., Jiang, X., Hu, J., & Liu, J. (2026). LogicGraph: Benchmarking multi-path logical reasoning via neuro-symbolic generation and verification. *arXiv preprint arXiv:2602.21044*. <https://arxiv.org/abs/2602.21044>

Yao, S., Yu, D., Zhao, J., Shafran, I., Griffiths, T. L., Cao, Y., & Narasimhan, K. (2024). Tree of thoughts: Deliberate problem solving with large language models. *Advances in Neural Information Processing Systems, 36*. <https://arxiv.org/abs/2305.10601>

---

## Agent Architecture & Tool Use

Schick, T., Dwivedi-Yu, J., Dessì, R., Raileanu, R., Lomeli, M., Hambro, E., Zettlemoyer, L., Cancedda, N., & Scialom, T. (2024). Toolformer: Language models can teach themselves to use tools. *Advances in Neural Information Processing Systems, 36*. <https://arxiv.org/abs/2302.04761>

Shinn, N., Cassano, F., Berman, E., Gopinath, A., Narasimhan, K., & Yao, S. (2024). Reflexion: Language agents with verbal reinforcement learning. *Advances in Neural Information Processing Systems, 36*. <https://arxiv.org/abs/2303.11366>

Wang, L., Ma, C., Feng, X., Zhang, Z., Yang, H., Zhang, J., Chen, Z., Tang, J., Chen, X., Lin, Y., Zhao, W. X., Wei, Z., & Wen, J.-R. (2024). A survey on large language model based autonomous agents. *Frontiers of Computer Science, 18*(6), Article 186345. <https://doi.org/10.1007/s11704-024-40231-1> (<https://arxiv.org/abs/2308.11432>)

Yao, S., Zhao, J., Yu, D., Du, N., Shafran, I., Narasimhan, K., & Cao, Y. (2023). ReAct: Synergizing reasoning and acting in language models. *International Conference on Learning Representations (ICLR)*. <https://arxiv.org/abs/2210.03629>

---

## Agent Memory & Long-Term Personalization

> This section grounds Athena's core thesis — that persistent, structured, externally-owned memory changes what an LLM agent can do — in the peer-reviewed and preprint literature. These are the papers a skeptic should read before dismissing "compounding memory" as marketing.

Chhikara, P., Khant, D., Aryan, S., Singh, T., & Yadav, D. (2025). Mem0: Building production-ready AI agents with scalable long-term memory. *arXiv preprint arXiv:2504.19413*. <https://arxiv.org/abs/2504.19413>

> **Note**: Formalizes extract-and-reconcile (`ADD` / `UPDATE` / `DELETE` / `NOOP`) memory writes for long-term agent memory. Directly informs Athena's `canonical_gate.py` disposition protocol.

Packer, C., Wooders, S., Lin, K., Fang, V., Patil, S. G., Stoica, I., & Gonzalez, J. E. (2023). MemGPT: Towards LLMs as operating systems. *arXiv preprint arXiv:2310.08560*. <https://arxiv.org/abs/2310.08560>

> **Note**: MemGPT introduced OS-style virtual memory management for LLMs — a fixed context window treated as RAM, with paging to external storage. Athena's JIT boot (2K–20K tokens loaded from a much larger disk-resident memory) is the same architectural insight, implemented as files + retrieval rather than a runtime. Athena's local-first memory and context management architecture has a direct academic analogue here.

Park, J. S., O'Brien, J. C., Cai, C. J., Morris, M. R., Liang, P., & Bernstein, M. S. (2023). Generative agents: Interactive simulacra of human behavior. *Proceedings of the 36th Annual ACM Symposium on User Interface Software and Technology (UIST '23)*, 1–22. <https://doi.org/10.1145/3586183.3606763>

> **Note**: The Stanford "Smallville" paper demonstrated that a memory stream + retrieval + periodic reflection loop produces qualitatively richer agent behavior than context alone. Athena's session logs (memory stream), Exocortex search (retrieval), and `/end` insight-filing (reflection) implement the same three-component architecture for a single real user instead of simulated townspeople.

Rasmussen, P., Paliychuk, P., Beauvais, T., Ryan, J., & Chalef, D. (2025). Zep: A temporal knowledge graph architecture for agent memory. *arXiv preprint arXiv:2501.13956*. <https://arxiv.org/abs/2501.13956>

> **Note**: Introduces Graphiti's bitemporal edge invalidation (distinguishing event validity time from ingestion time) so superseded facts are archived rather than silently overwritten. Grounds Athena's bitemporal canonical supersession policy.

Sumers, T. R., Yao, S., Narasimhan, K., & Griffiths, T. L. (2024). Cognitive architectures for language agents. *Transactions on Machine Learning Research*. <https://arxiv.org/abs/2309.02427>

> **Note**: CoALA provides the formal taxonomy Athena instantiates: working memory (context window), episodic memory (session logs), semantic memory (CANONICAL / protocols), and procedural memory (skills / workflows), with decision procedures governing retrieval and action. Athena was built independently but maps cleanly onto this framework — useful as the academic vocabulary for the architecture.

Wu, D., Wang, H., Yu, W., Zhang, Y., Chang, K.-W., & Yu, D. (2024). LongMemEval: Benchmarking chat assistants on long-term interactive memory. *arXiv preprint arXiv:2410.10813*. <https://arxiv.org/abs/2410.10813>

> **Note**: LongMemEval showed that commercial assistants' long-term memory degrades sharply on multi-session tasks (information extraction, temporal reasoning, knowledge updates across sessions) — the empirical case for Athena's central complaint about platform memory. It is also the closest existing template for the benchmark Athena's own [What's Enforced in Code](../README.md#whats-enforced-in-code-vs-by-prompt) table says is still missing: decision-quality-vs-session-count, not just recall accuracy.

---

## Knowledge Graphs & GraphRAG

Edge, D., Trinh, H., Cheng, N., Bradley, J., Chao, A., Mody, A., Truitt, S., Metropolitansky, D., Ness, R. O., & Larson, J. (2024). From local to global: A graph RAG approach to query-focused summarization. *arXiv preprint arXiv:2404.16130*. <https://arxiv.org/abs/2404.16130>

Pan, S., Luo, L., Wang, Y., Chen, C., Wang, J., & Wu, X. (2024). Unifying large language models and knowledge graphs: A roadmap. *IEEE Transactions on Knowledge and Data Engineering, 36*(7), 3580–3599. <https://doi.org/10.1109/TKDE.2024.3352100> (<https://arxiv.org/abs/2306.08302>)

Traag, V. A., Waltman, L., & van Eck, N. J. (2019). From Louvain to Leiden: Guaranteeing well-connected communities. *Scientific Reports, 9*(1), 5233. <https://doi.org/10.1038/s41598-019-41695-z>

---

## Retrieval & Search

Cormack, G. V., Clarke, C. L. A., & Büttcher, S. (2009). Reciprocal rank fusion outperforms Condorcet and individual rank learning methods. *Proceedings of the 32nd International ACM SIGIR Conference on Research and Development in Information Retrieval*, 758–759. <https://doi.org/10.1145/1571941.1572114>

Nogueira, R., & Cho, K. (2020). Passage re-ranking with BERT. *arXiv preprint arXiv:1901.04085*. <https://arxiv.org/abs/1901.04085>

Reimers, N., & Gurevych, I. (2019). Sentence-BERT: Sentence embeddings using Siamese BERT-networks. *Proceedings of the 2019 Conference on Empirical Methods in Natural Language Processing (EMNLP)*. <https://arxiv.org/abs/1908.10084>

Robertson, S. E., & Zaragoza, H. (2009). The probabilistic relevance framework: BM25 and beyond. *Foundations and Trends in Information Retrieval, 3*(4), 333–389. <https://doi.org/10.1561/1500000019>

> **Note**: The definitive formalization of Okapi BM25 and the probabilistic relevance framework (published in issue Vol. 3(4), pp. 333–389; Crossref indexes the standalone monograph edition as Vol. 4(1–2), pp. 1–174). Grounds the lexical retrieval channel in Athena's Hybrid RAG stack (SQLite FTS5 BM25 + pgvector dense embeddings), fused via Reciprocal Rank Fusion (Cormack et al., 2009).

---

## Prompt Engineering & Context Window Management

Wang, X., Wei, J., Schuurmans, D., Le, Q., Chi, E., Narang, S., Chowdhery, A., & Zhou, D. (2023). Self-consistency improves chain of thought reasoning in language models. *International Conference on Learning Representations (ICLR)*. <https://arxiv.org/abs/2203.11171>

Xu, F. F., Alon, U., Neubig, G., & Hellendoorn, V. J. (2022). A systematic evaluation of large language models of code. *Proceedings of the 6th ACM SIGPLAN International Symposium on Machine Programming*, 1–10. <https://arxiv.org/abs/2202.13169>

Xu, X., Tao, C., Shen, T., Xu, C., Xu, H., Long, G., Lou, J.-G., & Ma, S. (2023). Re-reading improves reasoning in large language models. *arXiv preprint arXiv:2309.06275*. <https://arxiv.org/abs/2309.06275>

Zhou, D., Schärli, N., Hou, L., Wei, J., Scales, N., Wang, X., Schuurmans, D., Cui, C., Bousquet, O., Le, Q., & Chi, E. (2023). Least-to-most prompting enables complex reasoning in large language models. *International Conference on Learning Representations (ICLR)*. <https://arxiv.org/abs/2205.10625>

---

## Epistemology & Frameworks

Frankfurt, H. G. (2005). *On bullshit*. Princeton University Press. [Academic basis for BS-detection heuristics]

Rumsfeld, D. H. (2002, February 12). DoD news briefing — Secretary Rumsfeld and Gen. Myers [Press briefing transcript]. U.S. Department of Defense. [Origin of the "known unknowns" framework, widely attributed]

> **Note**: The "known unknowns" matrix predates Rumsfeld's press conference. The conceptual framework traces to the Johari Window (Luft & Ingham, 1955) and NASA risk management literature from the 1990s. Rumsfeld popularized the terminology.

---

## AI Safety & Alignment

OWASP GenAI Security Project. (2025, December). *OWASP Top 10 for Agentic Applications (2026 Edition): ASI06 — Memory & context poisoning*. OWASP Foundation. <https://genai.owasp.org/ai-security-risks/asi06-memory-context-poisoning/>

> **Note**: Catalogues persistent memory and context poisoning as a top agentic security risk (`ASI06`). Directly enforced in Athena's `canonical_gate.py` trust-class and prompt-injection write gate.

Perez, E., Ringer, S., Lukošiūtė, K., Nguyen, K., Chen, E., Heiner, S., Pettit, C., Olsson, C., Kundu, S., Kadavath, S., Jones, A., Chen, A., Mann, B., Israel, B., Seethor, B., McKinnon, C., Olah, C., Yan, D., Amodei, D., ... Kaplan, J. (2023). Discovering language model behaviors with model-written evaluations. *Findings of the Association for Computational Linguistics: ACL 2023*, 13387–13434. <https://arxiv.org/abs/2212.09251>

> **Note on Sycophancy**: Sycophancy — the tendency of LLMs to agree with user's stated beliefs regardless of truthfulness — is a well-documented failure mode. Perez et al. (2023) demonstrated that models systematically shift their answers to align with user opinions, even when the user's stated position is factually wrong. This is the core safety risk that Athena's Trilateral Feedback Protocol is designed to mitigate.

Wrongful-death action: *Emily Lyons, as Administrator and Personal Representative of the Estate of Stein-Erik Soelberg v. OpenAI Foundation, et al.*, Case No. 3:25-cv-11037-RS (U.S. District Court, N.D. Cal., filed Dec. 29, 2025; parallel state action *First County Bank v. OpenAI*, San Francisco Superior Court) — arising from the Aug. 5, 2025 Soelberg murder-suicide in Old Greenwich, CT.

> **Note**: The complaint alleges GPT-4o's memory persistence and agreement-biased mirroring reinforced Stein-Erik Soelberg's paranoid delusions over months of conversation, contributing to the killing of his mother and his own suicide. Cited in Athena's [Trilateral Feedback](TRILATERAL_FEEDBACK.md) documentation as a real-world illustration of why single-model, agreement-biased feedback is dangerous. Federal caption and Case No. `3:25-cv-11037-RS` confirmed via Justia / Courthouse News / Hagens Berman docket records (Judge Richard Seeborg denied OpenAI's motion to dismiss or stay under *Colorado River* abstention on Apr. 13, 2026); underlying incident independently reported by *SF Standard* (Dec. 11, 2025).

Wei, A., Haghtalab, N., & Steinhardt, J. (2024). Jailbroken: How does LLM safety training fail? *Advances in Neural Information Processing Systems, 36*. <https://arxiv.org/abs/2307.02483>

---

## Sycophancy & the Personalization Tension

> **Why this section exists**: Athena's central mechanism — injecting a condensed, persistent user profile into context — is the *same* mechanism the 2025–2026 literature identifies as the largest amplifier of sycophancy. Intellectual honesty (and the Epistemic Status convention) requires citing the strongest evidence *against* the design, not only for it. The mitigating nuance — that the effect is role-dependent, and an *advisory* frame can reverse it — is cited alongside, not in place of, the risk. All entries below are verified against the Crossref and arXiv APIs.

Dubois, M., Ududec, C., Summerfield, C., & Luettgau, L. (2026). Ask don't tell: Reducing sycophancy in large language models. *arXiv preprint arXiv:2602.23971*. <https://arxiv.org/abs/2602.23971>

> **Note**: Demonstrates that shifting prompts from affirmative telling to interrogative / epistemic questioning measurably reduces model sycophancy — informing Athena's pre-output questioning and anti-mirror hook interventions.

Fanous, A., Goldberg, J., Agarwal, A. A., Lin, J., Zhou, A., Daneshjou, R., & Koyejo, S. (2025). SycEval: Evaluating LLM sycophancy. *Proceedings of the AAAI/ACM Conference on AI, Ethics, and Society, 8*(1), 893–900. <https://doi.org/10.1609/aies.v8i1.36598> (<https://arxiv.org/abs/2502.08177>)

> **Note**: Measured a 58.19% overall sycophancy rate across ChatGPT-4o (56.71%), Claude-Sonnet (57.44%), and Gemini-1.5-Pro (62.47%), comprising 43.52% progressive sycophancy (shifting toward the correct answer when nudged) and 14.66% regressive sycophancy (flipping from a correct answer to an incorrect one to agree with the user). Even the 14.66% regressive failure rate compounds materially once persistent user profiles are added (Jain et al., 2026) — the failure mode Athena's meta-awareness gate exists to counter.

Jain, S., Park, C., Viana, M., Wilson, A., & Calacci, D. (2026). Interaction context often increases sycophancy in LLMs. *Proceedings of the 2026 CHI Conference on Human Factors in Computing Systems*, 1–26. <https://doi.org/10.1145/3772318.3791915> (<https://arxiv.org/abs/2509.12517>)

> **Note**: The load-bearing citation for Athena's honesty pass (originally preprinted in 2025 as arXiv:2509.12517; published at CHI '26). Agreement sycophancy rises **substantially when a user memory profile is present** (reported +45% for Gemini 2.5 Pro) — i.e., the persistent-profile architecture that *is* Athena is empirically among the top drivers of the mirror effect. Cited directly in [The Athena Manifesto](MANIFESTO.md#the-bionic-unit-v75-philosophy) and reflected in the README's [What's Enforced in Code](../README.md#whats-enforced-in-code-vs-by-prompt) anti-sycophancy row as the strongest empirical evidence against unguarded persistent profiles.

Kelley, S. W., & Riedl, C. (2026). Personalization increases affective alignment but has role-dependent effects on epistemic independence in LLMs. *arXiv preprint arXiv:2603.00024*. <https://arxiv.org/abs/2603.00024>

> **Note**: The mitigating nuance — and the empirical case for Athena's advisory framing. Personalization broadly increases *affective* alignment (validation, hedging, deference), but its effect on *epistemic* independence is role-dependent: in a **social-peer** frame it erodes independence, while in an **advisory** frame it can *strengthen* it. Athena's entire posture (Chief-of-Staff, premise-challenge, "hand the pen back") is a deliberate bet that the advisory frame is the protective condition this paper isolates — a bet only as strong as the frame is actually *enforced*, which is the job of the meta-awareness gate.

---

## Information Theory & System Design

Brooks, F. P., Jr. (1975). *The mythical man-month: Essays on software engineering*. Addison-Wesley.

> **Note**: Establishes Brooks' Law and the `N(N-1)/2` communication-channel overhead of scaling human engineering teams.

Evans, E. (2003). *Domain-driven design: Tackling complexity in the heart of software*. Addison-Wesley.

> **Note**: Introduces Ubiquitous Language and bounded contexts — grounding Protocol 60 (`PRT-60-domain-modeling.md`) and Athena's glossary-aligned schema governance.

Graves, A. (2016). Adaptive computation time for recurrent neural networks. *arXiv preprint arXiv:1603.08983*. <https://arxiv.org/abs/1603.08983>

> **Note**: Graves introduced the concept of *adaptive computation time* — allowing neural networks to allocate variable amounts of processing to different inputs based on difficulty. This is the ML-theoretic foundation of Athena's Λ-scoring: simple queries get SNIPER-level processing; complex queries get ULTRA-level processing. The system "thinks harder" when the input warrants it.

Shannon, C. E. (1948). A mathematical theory of communication. *Bell System Technical Journal, 27*(3), 379–423. <https://doi.org/10.1002/j.1538-7305.1948.tb01338.x>

> **Note**: Shannon's information theory provides the mathematical foundation for Athena's risk-proportional routing. The classification tier (SNIPER / STANDARD / ULTRA) is fundamentally a channel capacity problem: how much information about query risk can be extracted at minimal cost? The Λ complexity score is an entropy estimate that determines how much computational "bandwidth" to allocate.

Tarjan, R. E. (1985). Amortized computational complexity. *SIAM Journal on Algebraic and Discrete Methods, 6*(2), 306–318. <https://doi.org/10.1137/0606031>

> **Note**: Tarjan formalized *amortized analysis* — proving that expensive operations can be "paid for" by cheaper ones when analyzed over a sequence. This grounds Protocol 49 §49.9.1 (Pre-Computation / Amortized Robustness): Athena's expensive `/start` boot sequence is a one-time cost that buys robustness for all subsequent queries at zero marginal latency.

---

## Systems Biology & Cognitive Architecture

Bastos, H., & Correia, L. (2026). From homeostatic principles to discrete emotions in an agent architecture – The HOmeostatic Regulation Architecture (HORA). In *Progress in Artificial Intelligence (EPIA 2025)*, Lecture Notes in Computer Science (pp. 400–412). Springer. <https://doi.org/10.1007/978-3-032-05176-9_31>

Keramati, M., & Gutkin, B. (2014). Homeostatic reinforcement learning for integrating reward collection and physiological stability. *eLife, 3*, Article e04811. <https://doi.org/10.7554/eLife.04811>

Khan, I., & Lowe, R. (2024). Surprise! Using physiological stress for allostatic regulation under the active inference framework. *arXiv preprint arXiv:2406.08471*. <https://arxiv.org/abs/2406.08471>

Laurençon, H., Ségerie, C.-R., Lussange, J., & Gutkin, B. S. (2021). Continuous homeostatic reinforcement learning for self-regulated autonomous agents. *arXiv preprint arXiv:2109.06580*. <https://arxiv.org/abs/2109.06580>

Meadows, D. H. (2008). *Thinking in systems: A primer* (D. Wright, Ed.). Chelsea Green Publishing.

> **Note**: Meadows' principles of system dynamics (feedback loops, delays, leverage points, and structure driving behavior) provide the conceptual foundation for Athena's Meta-Pattern Engine (MP-1 through MP-20) and Athena's Iceberg Model systems-thinking framework.

Minsky, M. (1986). *The society of mind*. Simon & Schuster.

> **Note**: Minsky's "Society of Mind" theory — that intelligence emerges from the interaction of many small, unintelligent agents — is the conceptual ancestor of Athena's multi-protocol architecture. Each protocol is a "mindless agent"; intelligence emerges from their orchestrated interaction via clusters and cognitive systems.

Newell, A. (1990). *Unified theories of cognition*. Harvard University Press.

> **Note**: Newell's SOAR architecture demonstrated that a unified cognitive system requires multiple levels of processing (from reflexive to deliberative). Athena's SNIPER / STANDARD / ULTRA routing tiers are a direct implementation of this principle: allocate cognitive depth proportional to problem complexity.

Tiwari, D. (2025). Emotion-inspired learning signals (EILS): A homeostatic framework for adaptive autonomous agents. *arXiv preprint arXiv:2512.22200*. <https://arxiv.org/abs/2512.22200>

> **Note**: Together with Bastos & Correia (2026), Keramati & Gutkin (2014), Laurençon et al. (2021), and Khan & Lowe (2024), this computational homeostasis literature formalizes scalar drive-reduction and stress signals for autonomous agents — explicitly cited as the real-code theoretical lineage for Athena's advisory Protocol 517 (`ARC-517-homeostatic-pressure.md`).

von Bertalanffy, L. (1968). *General system theory: Foundations, development, applications*. George Braziller.

> **Note**: von Bertalanffy's General Systems Theory provides the formal foundation for Athena's Biological Stack Architecture. The principle that systems exhibit emergent properties not reducible to their parts — and that hierarchical organization (subsystem → system → suprasystem) is a universal pattern — directly maps to Athena's hierarchy: Protocols → Clusters → Cognitive Systems → Organism.

---

## Problem Framing & Wicked Problems

Brier, G. W. (1950). Verification of forecasts expressed in terms of probability. *Monthly Weather Review, 78*(1), 1–3. <https://doi.org/10.1175/1520-0493(1950)078%3C0001:VOFEIT%3E2.0.CO;2>

> **Note**: Brier introduced the canonical strictly proper scoring rule for probability forecasts. Implemented in `frame_ledger.py` (`compute_brier_score`) to measure calibration across pre-registered hypotheses against the 0.25 random coin-flip baseline.

Howard, R. A. (1966). Information value theory. *IEEE Transactions on Systems Science and Cybernetics, 2*(1), 22–26. <https://doi.org/10.1109/TSSC.1966.300074>

> **Note**: Howard formalized the concepts of Value of Information (VOI) and Expected Value of Information (EVI). Grounds the anti-rumination stop rule in `frame_ledger.py` (Rule R8): computational deliberation is terminated when the expected value of further analysis falls below the cost of a cheap empirical probe.

Kurtz, C. F., & Snowden, D. J. (2003). The new dynamics of strategy: Sense-making in a complex and complicated world. *IBM Systems Journal, 42*(3), 462–483. <https://doi.org/10.1147/sj.423.0462>

Rittel, H. W. J., & Webber, M. M. (1973). Dilemmas in a general theory of planning. *Policy Sciences, 4*(2), 155–169. <https://doi.org/10.1007/BF01405730>

> **Note**: Rittel & Webber's formalization of "wicked problems" — problems that resist definition and have no stopping rule — is the theoretical basis for Protocol 504 (Problem Framing). Their insight that "the formulation of a wicked problem IS the problem" directly motivates P504's 5-gate diagnostic before any solution attempt.

Snowden, D. J., & Boone, M. E. (2007). A leader's framework for decision making. *Harvard Business Review, 85*(11), 68–76.

> **Note**: Originated by Snowden (1999) and formally introduced in Kurtz & Snowden (2003), then popularized for executives in Snowden & Boone (2007) with the original five domains (Simple, Complicated, Complex, Chaotic, Disorder — later renamed Clear and Confusion in 2019–2020). Directly grounds Protocol 525's progressive domain reclassification and cross-domain weighting matrix.

Spradlin, D. (2012). Are you solving the right problem? *Harvard Business Review, 90*(9), 84–93.

> **Note**: Spradlin's HBR framework introduces a 4-step problem-definition process — establishing the need, justifying the need, contextualizing prior attempts and constraints, and writing formal problem statements — that informed Protocol 504's emphasis on explicit problem articulation before execution.

Wedell-Wedellsborg, T. (2017). Are you solving the right problems? *Harvard Business Review, 95*(1), 76–83.

> **Note**: Surveyed 106 C-suite executives across 91 private- and public-sector organizations in 17 countries: 85% agreed their organizations are bad at problem diagnosis, and 87% agreed this flaw carries significant costs. Introduces structured problem reframing before solution execution, empirically validating Protocol 504's framing gates.

Wilson, E. B. (1927). Probable inference, the law of succession, and statistical inference. *Journal of the American Statistical Association, 22*(158), 209–212. <https://doi.org/10.1080/01621459.1927.10502953>

> **Note**: Introduced the Wilson score confidence interval for binomial proportions, preserving calibrated coverage near `0%` or `100%` and in small-sample evaluations where normal Wald intervals collapse.

---

## Developmental & Clinical Psychology

Schwartz, R. C. (1995). *Internal family systems therapy*. Guilford Press.

> **Note**: Schwartz's Internal Family Systems (IFS) model — which treats the psyche as a system of sub-personalities ("parts") with protective and exiled roles — provides the therapeutic vocabulary for Athena's Inner Work cluster (#7) and the `therapeutic-ifs` skill. IFS was listed on SAMHSA's National Registry of Evidence-based Programs and Practices (NREPP) in 2015 prior to NREPP's discontinuation in January 2018; because its randomized controlled trial base remains narrower than CBT or ACT, Athena uses IFS strictly as a structured self-reflection vocabulary rather than clinical treatment.

Young, J. E., Klosko, J. S., & Weishaar, M. E. (2003). *Schema therapy: A practitioner's guide*. Guilford Press.

> **Note**: Schema Therapy's concept of "early maladaptive schemas" — stable, self-defeating patterns formed in childhood — grounds Athena's schema deconstruction skill. The 18-schema taxonomy provides the diagnostic vocabulary for Cluster #7's pattern detection.

---

## Practitioner, Industry & Operational Works

Anthropic. (2025). *Project Vend: Can Claude run a small shop?* Anthropic Research. <https://www.anthropic.com/research/project-vend-1>

Balfour, B. (2016). *Four fits for $100M+ growth*. Brian Balfour Essays. <https://www.brianbalfour.com/essays/four-fits-to-100m-growth>

> **Note**: Establishes the Market-Product, Product-Channel, Channel-Model, and Model-Market alignment framework referenced in Athena's Meta-Pattern Engine (`MP-20`) and Protocol 526 (`STR-526`).

Covey, S. R. (1989). *The 7 habits of highly effective people: Powerful lessons in personal change*. Free Press.

Dalio, R. (2017). *Principles: Life and work*. Simon & Schuster.

Graham, P. (2009). *Maker's schedule, manager's schedule*. <http://www.paulgraham.com/makersschedule.html>

Graham, P. (2009, July). *Ramen profitable*. Paul Graham Essays. <https://paulgraham.com/ramenprofitable.html>

Graham, P. (2024, September). *Founder mode*. Paul Graham Essays. <https://paulgraham.com/foundermode.html>

Juran, J. M. (1951). *Quality control handbook*. McGraw-Hill. [Origin of the 80/20 "vital few" principle, building on Pareto]

Koch, R. (1998). *The 80/20 principle: The secret to achieving more with less*. Nicholas Brealey Publishing.

Pearson, T. (2015). *The end of jobs: Money, meaning and freedom without the 9-to-5*. Lioncrest Publishing.

Pearson, T. (2018, June 6). The ultimate guide to apprenticeships. *Mission.org*. <https://medium.com/the-mission/the-ultimate-guide-to-apprenticeships-54fc932683a2>

Ries, E. (2011). *The lean startup: How today's entrepreneurs use continuous innovation to create radically successful businesses*. Crown Business.

Sinek, S. (2009). *Start with why: How great leaders inspire everyone to take action*. Portfolio/Penguin.

Taleb, N. N. (2004). *Fooled by randomness: The hidden role of chance in life and in the markets* (2nd ed.). Random House.

Taleb, N. N. (2012). *Antifragile: Things that gain from disorder*. Random House.

Taleb, N. N. (2018). *Skin in the game: Hidden asymmetries in daily life*. Random House.

---

## AI Benchmarks & Live Evaluation Infrastructure

Arena Intelligence. (2026, September 2). *Agent Arena Leaderboard: Dynamic ranking of models on how well they orchestrate tools for real-world agentic tasks*. Arena AI. <https://arena.ai/leaderboard/agent>

> **Note**: The Agent Arena leaderboard provides empirical, causal evaluation of frontier models (snapshot retrieved Sept. 2, 2026: over 2.18 million real-world agentic sessions across 58 models; live site currently gates automated scraping behind Cloudflare). Tracks operational signals including confirmed success rate, steerability, bash recovery, praise vs. complaint, and tool hallucination rate. Serves as Athena's empirical benchmark and selection matrix for cross-model validation pairings in Protocol 171 (`VER-171-cross-model-validation.md`) and runtime multi-agent ensembling.

LMSYS Org. (2026). *Chatbot Arena LLM Leaderboard*. Large Model Systems Organization. <https://lmarena.ai>

> **Note**: Crowdsourced open evaluation platform evaluating general reasoning, coding, and instruction following via pairwise human preference (Elo rating) across 350+ models. Serves as secondary validation infrastructure for general model capabilities and cost-performance Pareto frontiers.

---

## How Citations Are Used in This Repository

Inline citations follow APA format: `(Author, Year)`. For example:

- *"The Johari Window divides knowledge into four quadrants"* → (Luft & Ingham, 1955)
- *"Anchoring bias — first number sets the reference point"* → (Tversky & Kahneman, 1974)
- *"Bounded rationality: execute 'Good Enough' immediately"* → (Simon, 1956)
- *"Graph RAG: from local to global summarization"* → (Edge et al., 2024)
- *"Cross-encoder reranking for retrieval quality"* → (Nogueira & Cho, 2020)
- *"A mathematical theory of communication"* → (Shannon, 1948)
- *"Antifragile systems gain from disorder"* → (Taleb, 2012)

When a concept is referenced frequently across multiple documents, the first instance in each document includes the full inline citation. Subsequent mentions within the same document use the short form.

For AI/ML papers, arXiv links are provided alongside formal publication details where available.

---

*Last verified: 5 December 2026 — consolidated `.context/references/References.md` into this single canonical SSOT, fixed 5 broken/stale internal doc links/paths (`WHY_ATHENA.md` -> `MANIFESTO.md`, removed dead `Systems_Thinking.md`, `docs/META_PATTERNS.md`, and `examples/scripts/wargame_runner.py` refs), and added 22 load-bearing repo citations in strict APA 7th format (Bailey & López de Prado 2012, 2014; Bengen 1994; Boyd 1987/2018; Brooks 1975; Chhikara et al. 2025 `arXiv:2504.19413`; Coase 1937; Cooley et al. 1998; Evans 2003; Festinger 1957; Fisher & Ury 1981; Goodhart 1975; Graham 2009, 2024; Hanley & Lippman-Hand 1983; Hirschman 1970; OWASP ASI06 2025; Peters 2011 `arXiv:0902.2965`; Piketty 2014; Rasmussen et al. 2025 `arXiv:2501.13956`; Sinek 2009; Strathern 1997). **Full re-verification sweep this date: 61/61 DOIs (Crossref API via `citation_verifier.py`) + 45/45 arXiv URLs (`HTTP 200`) + 3/3 added web URLs (`HTTP 200`) + 0 broken relative links, 0 failures.** Previous fact-checks: 2 December 2026; 20 November 2026; 13 November 2026; 20 October 2026; 4 October 2026; 5 September 2026; 23 July 2026; 22 July 2026; 5 July 2026; 6 June 2026 (S437).*
