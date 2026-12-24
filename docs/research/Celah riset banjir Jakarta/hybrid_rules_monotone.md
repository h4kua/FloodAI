# Hybrid rule-based + ML decision layers in flood early warning, and monotonic constraints in gradient boosting

Scope: literature to position the Jakarta finding. A learned monotone XGBoost decision layer sits behind fixed safety rules. Its inputs are a daily kecamatan flood probability from satellite rain, the official DSDA river-post Siaga bands now and yesterday, and today's rain. On out-of-time test years it raised ROC-AUC from 0.694 (hand-written threshold rules) to 0.786, with equal or higher precision at Siaga/Bahaya. Thresholds were alarm-volume matched.

Verification method: each DOI below was resolved through the Crossref API (api.crossref.org/works/<DOI>). Title, authors, venue and year were checked against the Crossref record. Abstracts were read from Crossref, Europe PMC or Semantic Scholar. "Classic" marks pre-2015 method papers. "Needs verification" marks any claim I saw only in a search snippet and not in the abstract or full text.

Core sources (12) are marked [CORE]. The rest are supporting.

## 1. Which studies replace or augment threshold/rule-based flood warning with ML, and what gains? Any hybrid with rules as a safety floor?

### Takeaway
Several peer-reviewed studies show ML classifiers or probabilistic models beating, or standing in for, fixed rainfall or stage thresholds. The ML output is still almost always mapped back onto the official alert classes (No-alert / Pre-alert / Alert, or stage warning levels). None of the sources I found describe the Jakarta design: a learned layer that may raise the level, with hard-coded safety rules as a floor it cannot override. The closest designs either fuse thresholds with ML outputs or keep simple rules as a fallback when the forecast system fails.

### Cited Findings
- [CORE] Pan, T.-Y., Lin, H.-T., & Liao, H.-Y. (2019). A Data-Driven Probabilistic Rainfall-Inundation Model for Flash-Flood Warnings. *Water*, 11(12), 2534. https://doi.org/10.3390/w11122534.
  - Finding: a modified SVM gives probabilistic flash-flood warnings 1–3 h ahead for 12 districts of the Xindian River (Taiwan). The authors state the probabilistic outputs are "superior to the Boolean functions of the traditional rainfall-flood threshold method". — [Crossref abstract](https://doi.org/10.3390/w11122534)
  - Relevance: the closest direct analogue of "learned model vs hand-set threshold rule" in an urban setting. It supports the Jakarta direction: a learned probability ranks events better than a Boolean threshold.
  - Needs verification: a search snippet said its warning performance was "significantly higher ... than in the official warning system". That claim is not in the abstract, so check the full text before quoting it.
- [CORE] Muñoz, P., Orellana-Alvear, J., Bendix, J., Feyen, J., & Célleri, R. (2021). Flood Early Warning Systems Using Machine Learning Techniques: The Case of the Tomebamba Catchment at the Southern Andes of Ecuador. *Hydrology*, 8(4), 183. https://doi.org/10.3390/hydrology8040183.
  - Finding: ML classifiers (MLP, logistic regression, KNN, naive Bayes, random forest) forecast the three official river states No-alert / Pre-alert / Alert at lead times of 1–12 h. MLP is best, with f1-macro 0.82 at 1 h falling to 0.46 at 12 h. Logistic regression is the most stable across states. — [Crossref abstract](https://doi.org/10.3390/hydrology8040183)
  - Relevance: the same framing as Jakarta, where ML predicts discrete operational warning levels rather than a continuous stage. It differs from Jakarta in two ways: it has no safety-rule floor, and its inputs are not satellite rain plus official gauge bands.
- [CORE] Nevo, S., Morin, E., Gerzi Rosenthal, A., Metzger, A., Barshai, C., Weitzner, D., Voloshin, D., Kratzert, F., Elidan, G., Dror, G., et al. (2022). Flood forecasting with machine learning models in an operational framework. *Hydrology and Earth System Sciences*, 26, 4013–4032. https://doi.org/10.5194/hess-26-4013-2022.
  - Finding: Google's operational system has four subsystems: data validation, stage forecasting (LSTM and linear models), inundation (thresholding and manifold models) and alert distribution. It was operational in India and Bangladesh in the 2021 monsoon, covering ~470,000 km² and >350 million people, and sent >100 million alerts. — [Crossref abstract](https://doi.org/10.5194/hess-26-4013-2022)
  - Relevance: shows ML at operational scale, with alerts still keyed to stage and threshold logic downstream of the ML. It supports keeping official gauge levels in the loop. It is a large-river riverine system, not an urban megacity decision layer.
- [CORE, classic] Martina, M. L. V., Todini, E., & Libralon, A. (2006). A Bayesian decision approach to rainfall thresholds based flood warning. *Hydrology and Earth System Sciences*, 10, 413–426. https://doi.org/10.5194/hess-10-413-2006.
  - Finding: critical rainfall thresholds that account for soil moisture are set by minimising a Bayesian utility (expected cost) function on long series. They are proposed as a simple alert system for non-technical stakeholders that "could also be used to supplement the traditional flood forecasting systems in case of system failures". — [Crossref abstract](https://doi.org/10.5194/hess-10-413-2006)
  - Relevance: classic precedent for two Jakarta design choices. First, thresholds are chosen by decision cost, not by a fixed probability cut-off. Second, simple rules act as a fallback or supplement to a model-based system. The Jakarta fallback ("without the learned layer's inputs the full rule hierarchy decides") follows the same logic.
- [CORE] Kardhana, H., Valerian, J. R., Rohmat, F. I. W., & Kusuma, M. S. B. (2022). Improving Jakarta's Katulampa Barrage Extreme Water Level Prediction Using Satellite-Based Long Short-Term Memory (LSTM) Neural Networks. *Water*, 14(9), 1469. https://doi.org/10.3390/w14091469.
  - Finding: Himawari-based Sadewa satellite data drive an LSTM that predicts the Katulampa water level "accurately". The peak at Katulampa takes 13–14 h to reach central Jakarta. — [Crossref abstract](https://doi.org/10.3390/w14091469)
  - Relevance: Jakarta-specific use of satellite inputs plus an upstream gauge. It predicts a single post's water level, not a city or wilayah warning decision, and it has no rule hierarchy or monotone constraint. This marks the gap.
- Mosavi, A., Ozturk, P., & Chau, K.-W. (2018). Flood Prediction Using Machine Learning Models: Literature Review. *Water*, 10(11), 1536. https://doi.org/10.3390/w10111536.
  - Finding: a widely cited review of ML flood prediction. — [Crossref record](https://doi.org/10.3390/w10111536)
  - Relevance: general background citation. I did not re-read its specific claims, so cite it only as a general review.
- Wu, S.-J., Yang, H.-W., Yang, S.-H., & Yeh, K.-C. (2026). Modeling Reliability Quantification of Water-Level Thresholds for Flood Early Warning. *Hydrology*, 13(1), 30. https://doi.org/10.3390/hydrology13010030.
  - Finding: on the Keelung River (Taiwan), empirically based water-level thresholds reach the warning goal with a likelihood of nearly 0.95. Probabilistic thresholds give consistent performance across control points. — [Crossref abstract](https://doi.org/10.3390/hydrology13010030)
  - Relevance: the stage-threshold tradition improved statistically, not replaced by ML. It contrasts with the Jakarta approach of learning on top of the bands.
- Wiangnak, V., Wiboonrat, M., & Duangsuwan, S. (2026). Development of an AIoT-Based Early Flash-Flood Warning System for Smart Rural Disaster Resilience. *Sensors*, 26(11), 3512. https://doi.org/10.3390/s26113512.
  - Finding: a deployed Thai system combines YOLOv10 water-level detection from CCTV with an LSTM forecast. LSTM R² is 0.987 at Ban Luang and 0.781 at Chumkho. — [Crossref abstract](https://doi.org/10.3390/s26113512)
  - Needs verification: a search snippet says the system's three alert levels come from staff-gauge-calibrated water-level thresholds, fused with the ML outputs by weighted logic. The abstract does not state this. It may be the nearest "thresholds + ML fusion" example, but it is rural, sensor-based, and not a safety-floor design.

### Inferences
- The common pattern in the literature is ML in place of the threshold, or ML forecasting a stage that is then compared with the official threshold. Studies where the ML output and the official bands feed one learned decision, behind an explicit non-overridable rule floor, appear to be absent from flood EWS.
- Reported gains are hard to compare. Pan et al. report qualitative superiority, Muñoz et al. report f1-macro by lead time, and none report a paired ROC-AUC difference with CIs on out-of-time years. Jakarta's paired comparison (0.694 → 0.786, by-year test) is methodologically stricter than most of these studies.

### Gaps
- I found no peer-reviewed flood EWS paper that explicitly keeps hard safety rules (e.g. "any post at the top official level → highest warning") as a floor beneath a learned layer. Two searches were run, and the closest items are fusion designs and fallback designs.
- The full texts of Pan et al. (2019) and Wiangnak et al. (2026) were not read, so their comparison with official systems and their fusion logic need verification.

## 2. Which papers introduce or evaluate monotonic constraints in tree ensembles, and argue they improve interpretability, trust or robustness? Any in hydrology or environmental risk?

### Takeaway
Monotonic constraints have a well-established method lineage: monotone classification trees (2002), monotone lattices with "user confidence" as the motivation (2016), and a 2019 review. The interpretability argument for high-stakes decisions is made by Rudin (2019). In hydrology, two verified papers use monotone gradient boosting. In one it slightly improved predictive skill (global floods, LightGBM). In the other it cost no measurable skill while removing physically implausible response curves (flood susceptibility, Bangladesh). Neither is an early-warning decision layer.

### Cited Findings
- [CORE, classic method] Chen, T., & Guestrin, C. (2016). XGBoost: A Scalable Tree Boosting System. *Proc. 22nd ACM SIGKDD*, 785–794. https://doi.org/10.1145/2939672.2939785.
  - Relevance: the method citation for XGBoost itself. Monotone constraints are an XGBoost library feature, so cite the library documentation for the `monotone_constraints` parameter. I did not verify that this paper itself describes monotone constraints, so do not attribute that feature to it.
  - Source: [Crossref record](https://doi.org/10.1145/2939672.2939785)
- [CORE, classic] Potharst, R., & Feelders, A. J. (2002). Classification trees for problems with monotonicity constraints. *ACM SIGKDD Explorations Newsletter*, 4(1), 1–10. https://doi.org/10.1145/568574.568577.
  - Relevance: an early method paper on enforcing monotonicity in decision trees, and the lineage of monotone tree ensembles. — [Crossref record](https://doi.org/10.1145/568574.568577)
- [CORE] Gupta, M., Cotter, A., Pfeifer, J., Voevodski, K., Canini, K., Mangylov, A., Moczydlowski, W., & van Esbroeck, A. (2016). Monotonic Calibrated Interpolated Look-Up Tables. *Journal of Machine Learning Research*, 17. https://jmlr.org/papers/v17/15-243.html. JMLR papers have no DOI; the page title and authors were checked on jmlr.org.
  - Finding: "guaranteed monotonicity of the learned function with respect to some of the inputs can be critical for user confidence". Their monotonic models "can achieve state-of-the-art accuracy in practice while providing greater transparency to users". — [JMLR abstract](https://jmlr.org/papers/v17/15-243.html)
  - Relevance: the clearest peer-reviewed statement of the trust argument for monotone constraints. In Jakarta, a higher river band or more rain can never lower the flood chance, which residents and operators would expect.
- Cano, J.-R., Gutiérrez, P. A., Krawczyk, B., Woźniak, M., & García, S. (2019). Monotonic classification: An overview on algorithms, performance measures and data sets. *Neurocomputing*, 341, 168–182. https://doi.org/10.1016/j.neucom.2019.02.024.
  - Relevance: a review of monotonic classification algorithms and measures, useful as a survey citation. — [Crossref record](https://doi.org/10.1016/j.neucom.2019.02.024)
- [CORE] Rudin, C. (2019). Stop explaining black box machine learning models for high stakes decisions and use interpretable models instead. *Nature Machine Intelligence*, 1(5), 206–215. https://doi.org/10.1038/s42256-019-0048-x.
  - Relevance: the standard position paper arguing that high-stakes decisions should use inherently constrained or interpretable models rather than post-hoc explanations. — [Crossref record](https://doi.org/10.1038/s42256-019-0048-x)
  - Contrast: Rudin argues for interpretable models such as sparse rules and scoring systems. A depth-2 monotone XGBoost is constrained but still an ensemble. In Jakarta, a depth-3 tree was tested and was too coarse (8 scores; Siaga precision 0.72 → 0.46). A thesis can cite Rudin and then argue that monotone XGBoost is a middle ground.
- [CORE] Jiang, S., Tarasova, L., Yu, G., & Zscheischler, J. (2024). Compounding effects in flood drivers challenge estimates of extreme river floods. *Science Advances*. https://doi.org/10.1126/sciadv.adl4005 (open access, PMC10971417).
  - Finding: explainable ML on thousands of catchments worldwide. In the full text, the authors "enforced monotonicity constraints on the input features of rainfall, soil moisture, and snowpack ... monotonically increasing relationship to the discharge response". They report that "preliminary experiments showed that such constraints improve the predictive performance of the model". — [Europe PMC full text](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC10971417/fullTextXML); the model is LightGBM according to a search summary, which needs a check against the methods section.
  - Relevance: a high-profile hydrology precedent for monotone gradient boosting on physically motivated drivers, with rain increasing the response. The skill gain is stated only qualitatively, with no numbers.
- [CORE] Diptho, R. A., Ghosh, P., & Chowdhury, S. H. (2026). Physically consistent and spatially conformalized machine learning for trustworthy flood susceptibility mapping of the 2024 Feni flash flood. *Discover Geoscience*, 4, 390. https://doi.org/10.1007/s44288-026-00759-0.
  - Finding: an unconstrained gradient-boosting learner was monotone in the physically expected direction on only 54.5 % of its response surface. Hard monotonicity constraints enforced physically consistent behaviour "at no measurable cost in skill" (spatial AUC 0.938; MCC 0.700). Random splitting inflated AUC by about 0.06–0.09 relative to spatially blocked CV. Isotonic calibration lowered ECE from 0.150 to 0.016. — [abstract via Semantic Scholar API / Crossref](https://doi.org/10.1007/s44288-026-00759-0)
  - Relevance: very close in spirit to Jakarta. It combines monotone gradient boosting, isotonic calibration, and an honest split that shows a random split inflates AUC; Jakarta uses by-year tests. It differs in being static susceptibility mapping, not a real-time warning decision. It is a recent paper in a young journal, so cite it as supporting evidence.

### Inferences
- Jakarta's monotone layer goes one step further than both hydrology papers. It shows that monotone constraints also fix a specific failure: XGBoost had learned that a missing reading means higher risk, and a calm post yesterday sometimes raised the chance. Monotonicity on "band level" and "rain" rules out such inversions by construction. This is a contribution, not just an application.
- Taken together, Diptho et al. (no skill cost) and Jiang et al. (skill gain) suggest that correctly signed constraints do not hurt and can help. That is consistent with the Jakarta ROC-AUC gain over the rules.

### Gaps
- I found no peer-reviewed paper that applies monotone gradient boosting to a real-time flood warning decision (as opposed to susceptibility or discharge regression).
- The LightGBM/XGBoost/CatBoost library papers were not checked for monotone-constraint content (LightGBM: Ke et al., NeurIPS 2017; CatBoost: Prokhorenkova et al., NeurIPS 2018, needs verification). Cite the library documentation for the feature itself.
- A 2025 arXiv benchmark of monotone GBMs for credit PD ("What's the Price of Monotonicity?", arXiv:2512.17945) appeared in search. It is a preprint and was not verified or read.

## 3. What literature discusses setting warning thresholds by alarm budget / false-alarm rate rather than by probability cut-off?

### Takeaway
The flood and weather warning literature sets triggers by decision value: cost–loss ratio and relative economic value, forecast-based-financing triggers matched to an acceptable probability of "acting in vain", or Bayesian expected cost. It also documents that false-alarm rates shape public response ("cry wolf"). I found no flood paper that matches warning frequency to a legacy system's alarm volume, as Jakarta does. That choice is closest to the operational "acceptable false-alarm rate" logic, and it is a defensible, conservative way to compare a new layer with old rules at equal workload.

### Cited Findings
- [CORE] Verkade, J. S., & Werner, M. G. F. (2011). Estimating the benefits of single value and probability forecasting for flood warning. *Hydrology and Earth System Sciences*, 15, 3751–3765. https://doi.org/10.5194/hess-15-3751-2011.
  - Finding: the benefit of flood warning depends on false alarms and missed events. Using expected annual damage and Relative Economic Value, the optimal warning depends on "forecast uncertainty and the cost-loss ratio of the user". — [Crossref abstract](https://doi.org/10.5194/hess-15-3751-2011)
  - Relevance: the theory for choosing a warning threshold by the user's costs rather than at p = 0.5. Alarm-volume matching is a practical proxy when costs are unknown.
- [CORE] Coughlan de Perez, E., van den Hurk, B., van Aalst, M. K., Jongman, B., Klose, T., & Suarez, P. (2015). Forecast-based financing: an approach for catalyzing humanitarian action based on extreme weather and climate forecasts. *Natural Hazards and Earth System Sciences*, 15, 895–904. https://doi.org/10.5194/nhess-15-895-2015.
  - Finding: "it is unclear what levels of forecast probability and magnitude are 'worth' reacting to". The system matches "threshold forecast probabilities with appropriate actions" through standard operating procedures. — [Crossref abstract](https://doi.org/10.5194/nhess-15-895-2015)
  - Relevance: precedent for action-specific triggers tied to how often action is acceptable. It parallels Jakarta's per-level thresholds: Waspada, Siaga and Bahaya each have their own threshold.
- Martina et al. (2006): thresholds are chosen by Bayesian utility minimisation, i.e. decision cost (see section 1). — [Crossref abstract](https://doi.org/10.5194/hess-10-413-2006)
- [CORE] Barnes, L. R., Gruntfest, E. C., Hayden, M. H., Schultz, D. M., & Benight, C. (2007). False Alarms and Close Calls: A Conceptual Model of Warning Accuracy. *Weather and Forecasting*, 22(5), 1140–1147. https://doi.org/10.1175/WAF1031.1.
  - Finding: the US tornado-warning FAR in 2003 was 0.76, against an NWS goal of 0.70 for 2010. The paper questions the "conventional wisdom" that false alarms reduce willingness to respond, and argues that hit/miss metrics ignore close calls. — [Crossref abstract](https://doi.org/10.1175/WAF1031.1)
  - Relevance: shows warning agencies manage an explicit false-alarm target, which is a budget. It also supports reporting precision per warning level, as Jakarta does.
- LeClerc, J., & Joslyn, S. (2015). The Cry Wolf Effect and Weather-Related Decision Making. *Risk Analysis*, 35(3), 385–395. https://doi.org/10.1111/risa.12336.
  - Finding: in an experiment, very high and very low false-alarm rates led to inferior decisions. Lowering the false-alarm rate slightly did not significantly change compliance. Adding a probabilistic uncertainty estimate improved compliance and decision quality. — [Crossref abstract](https://doi.org/10.1111/risa.12336)
  - Relevance: supports holding alarm frequency fixed, which avoids crying wolf more often than the old rules, and showing the flood chance next to the level, which the Jakarta Beranda does.

### Inferences
- Alarm-volume matching can be framed as an equal-workload comparison. The new layer may not warn more often than the rules it replaces, so any precision or recall gain is not bought with extra alarms. This answers the usual objection to ML warning systems ("it just alarms more"). Note that in Jakarta the Waspada level did fire more (27 % → 44 % of test snapshots before today's rain was added, 36 % after), so the matching was done on training snapshots, not test snapshots.

### Gaps
- I found no flood or hydrology paper that explicitly calibrates new warning thresholds to reproduce a legacy system's alarm frequency. The closest are the cost–loss and FbF trigger-setting papers. Alarm-budget thresholding is common in fraud and clinical early-warning literature, but that was outside this search and not verified.

## 4. Where is the gap? Any study combining official gauge warning levels with satellite-rain ML in a monotone learned layer for a megacity like Jakarta?

### Takeaway
No. The verified literature covers each piece separately. ML replacing or predicting official alert classes: Pan 2019, Muñoz 2021, Nevo 2022. Monotone gradient boosting in hydrology: Jiang 2024, Diptho 2026. Cost or alarm-based trigger setting: Martina 2006, Verkade & Werner 2011, Coughlan de Perez 2015. Jakarta ML with satellite data: Kardhana 2022. None combines all four ingredients: official gauge warning bands as inputs, a satellite-rain daily probability, a monotone learned decision layer, and a non-overridable rule floor, evaluated out of time with alarm-volume-matched thresholds in a megacity.

### Cited Findings
- Jakarta ML work found predicts a single upstream post's water level from satellite data (LSTM), with no decision layer, rule floor or monotonicity. — [Kardhana et al. 2022](https://doi.org/10.3390/w14091469)
- ML on official alert classes exists, but in a mountain catchment with discharge-derived classes and no rule floor. — [Muñoz et al. 2021](https://doi.org/10.3390/hydrology8040183)
- Monotone GBMs in hydrology exist only for static susceptibility and discharge-driver attribution. — [Diptho et al. 2026](https://doi.org/10.1007/s44288-026-00759-0); [Jiang et al. 2024](https://doi.org/10.1126/sciadv.adl4005)
- Operational ML warning at scale keeps the alert logic downstream of stage forecasts and thresholds. — [Nevo et al. 2022](https://doi.org/10.5194/hess-26-4013-2022)
- Threshold setting by decision cost is established, but not alarm-volume matching to legacy rules. — [Verkade & Werner 2011](https://doi.org/10.5194/hess-15-3751-2011); [Coughlan de Perez et al. 2015](https://doi.org/10.5194/nhess-15-895-2015)

### Inferences
- **Research gap paragraph (for the thesis):** Previous studies have shown that machine-learning classifiers can outperform fixed rainfall or water-level thresholds for flood warning (Pan et al., 2019; Muñoz et al., 2021). Operational systems still deliver alerts through stage thresholds (Nevo et al., 2022). Monotonic constraints keep gradient-boosted models physically consistent at little or no cost in skill (Gupta et al., 2016; Jiang et al., 2024; Diptho et al., 2026), and warning thresholds should be set by decision cost rather than by an arbitrary probability cut-off (Martina et al., 2006; Verkade & Werner, 2011; Coughlan de Perez et al., 2015). These strands have not been combined. No study we found (i) feeds official gauge warning bands together with a satellite-rain flood probability into one learned decision layer, (ii) constrains that layer to be monotone so that higher water or more rain can never lower the warning, (iii) keeps hard safety rules as a floor the learned layer cannot override, and (iv) evaluates it against the incumbent hand-written rules on out-of-time years at matched alarm volume. Nor has such a study been done for a tropical megacity such as Jakarta, where gauge data are dense but flood labels are sparse. This thesis addresses that gap.
- Caveat for honest framing: the Jakarta gain is in ranking (ROC-AUC 0.694 → 0.786, CI excludes 0) and in Siaga/Bahaya recall at unchanged precision. At equal alarm volume on the test rows, no level differed significantly (see CLAUDE.md, 2026-11-17 entry). The thesis should say so; the gap statement does not depend on a large margin.

### Gaps
- The searches were not systematic (about 10 queries across web search, Crossref and Semantic Scholar). An Indonesian-language search (SINTA / Garuda) for Jakarta warning-rule studies was not done and could surface local precedents.
- Not found and not verified: any paper on "rules as safety floor + ML" in hydrology. Analogues may exist in clinical early-warning scores or industrial safety ML; they were outside scope.
