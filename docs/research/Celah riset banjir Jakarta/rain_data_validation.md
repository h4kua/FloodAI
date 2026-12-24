# Rain data source (IMERG vs ERA5 vs gauges) and out-of-time validation / leakage in hydrological ML

Scope: literature to position two thesis findings. (1) Swapping ERA5 rain for IMERG on the same Jakarta kecamatan-day rows raised PR-AUC 0.087 -> 0.177 and ROC-AUC 0.798 -> 0.827 (CI excludes 0); on 1 Jan 2020 ERA5 gave 31 mm, IMERG 101 mm, Halim gauge 377 mm. (2) Random split ROC-AUC 0.899 vs by-year 0.826; 2026 out-of-time test model 0.844 vs 7-day rain sum 0.821 (difference CI includes 0); a leaky historical-frequency feature inflated AUC 0.812 -> 0.889.

All DOIs below were resolved through the Crossref API on 2026-12-01 (authors, year, title, journal, volume, pages match). Findings marked "abstract" were read from the Crossref/publisher abstract, not the full text.

Strong citable list (verified):

| # | Citation | DOI |
|---|---|---|
| 1 | Ramadhan, R., Marzuki, M., Yusnaini, H., Muharsyah, R., Suryanto, W., Sholihun, S., et al. (2022). Capability of GPM IMERG Products for Extreme Precipitation Analysis over the Indonesian Maritime Continent. *Remote Sensing*, 14(2), 412. | https://doi.org/10.3390/rs14020412 |
| 2 | Ramadhan, R., Yusnaini, H., Marzuki, M., Muharsyah, R., Suryanto, W., Sholihun, S., et al. (2022). Evaluation of GPM IMERG Performance Using Gauge Data over Indonesian Maritime Continent at Different Time Scales. *Remote Sensing*, 14(5), 1172. | https://doi.org/10.3390/rs14051172 |
| 3 | Da Silva, N. A., Webber, B. G. M., Matthews, A. J., Feist, M. M., Stein, T. H. M., Holloway, C. E., et al. (2021). Validation of GPM IMERG Extreme Precipitation in the Maritime Continent by Station and Radar Data. *Earth and Space Science*, 8(7), e2021EA001738. | https://doi.org/10.1029/2021EA001738 |
| 4 | Lavers, D. A., Simmons, A., Vamborg, F., Rodwell, M. J. (2022). An evaluation of ERA5 precipitation for climate monitoring. *Quarterly Journal of the Royal Meteorological Society*, 148(748), 3152-3165. | https://doi.org/10.1002/qj.4351 |
| 5 | Lubis, S. W., Hagos, S., Hermawan, E., Respati, M. R., Ridho, A., Risyanto, et al. (2022). Record-Breaking Precipitation in Indonesia's Capital of Jakarta in Early January 2020 Linked to the Northerly Surge, Equatorial Waves, and MJO. *Geophysical Research Letters*, 49(22), e2022GL101513. | https://doi.org/10.1029/2022GL101513 |
| 6 | Siswanto, van der Schrier, G., van den Hurk, B. (2022). Observed Increase of Urban Extreme Rainfall as Surface Temperature Rise: The Jakarta Case. *Journal of the Meteorological Society of Japan*, 100(3), 475-492. | https://doi.org/10.2151/jmsj.2022-023 |
| 7 | Priyambodoho, B. A., Kure, S., Yagi, R., Januriyadi, N. F. (2021). Flood inundation simulations based on GSMaP satellite rainfall data in Jakarta, Indonesia. *Progress in Earth and Planetary Science*, 8, 34. | https://doi.org/10.1186/s40645-021-00425-8 |
| 8 | Seo, B.-C., Quintero, F., Krajewski, W. F. (2023). Hydrologic Assessment of IMERG Products Across Spatial Scales Over Iowa. *Journal of Hydrometeorology*, 24, 997-1015. | https://doi.org/10.1175/JHM-D-22-0129.1 |
| 9 | Roberts, D. R., Bahn, V., Ciuti, S., Boyce, M. S., Elith, J., Guillera-Arroita, G., et al. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography*, 40(8), 913-929. (classic) | https://doi.org/10.1111/ecog.02881 |
| 10 | Kapoor, S., Narayanan, A. (2023). Leakage and the reproducibility crisis in machine-learning-based science. *Patterns*, 4(9), 100804. | https://doi.org/10.1016/j.patter.2023.100804 |
| 11 | Ploton, P., Mortier, F., Réjou-Méchain, M., Barbier, N., Picard, N., Rossi, V., et al. (2020). Spatial validation reveals poor predictive performance of large-scale ecological mapping models. *Nature Communications*, 11, 4540. | https://doi.org/10.1038/s41467-020-18321-y |
| 12 | Pappenberger, F., Ramos, M. H., Cloke, H. L., Wetterhall, F., Alfieri, L., Bogner, K., et al. (2015). How do I know if my forecasts are better? Using benchmarks in hydrological ensemble prediction. *Journal of Hydrology*, 522, 697-713. | https://doi.org/10.1016/j.jhydrol.2015.01.024 |

Supporting (verified, secondary): Kaufman, S., Rosset, S., Perlich, C., Stitelman, O. (2012). Leakage in data mining: formulation, detection, and avoidance. *ACM TKDD*, 6(4), 1-21, https://doi.org/10.1145/2382577.2382579 (classic); Seibert, J. (2001). On the need for benchmarks in hydrological modelling. *Hydrological Processes*, 15(6), 1063-1064, https://doi.org/10.1002/hyp.446 (classic); Doll, F., Liesch, T., Wetzel, M., Kunz, S., Broda, S. (2026). Validation strategies for deep learning-based groundwater level time series prediction using exogenous meteorological input features. *Geoscientific Model Development*, 19(7), 2657-2675, https://doi.org/10.5194/gmd-19-2657-2026.

## Q1. How do IMERG (Early/Late/Final), ERA5 and gauges compare over Indonesia / Jakarta / Southeast Asia, especially for heavy daily rain?

### Takeaway
Gauge validations over the Indonesian Maritime Continent find that IMERG (including the near-real-time Early and Late runs) captures extreme-rain variability reasonably well, with Late slightly best. IMERG still underestimates most extreme indices and is only moderate for max 1-day rain. ERA5 has its largest gauge errors in the tropics and cannot reproduce the highest observed daily totals. That fits the thesis case (1 Jan 2020: ERA5 31 mm < IMERG 101 mm < Halim gauge 377 mm). I found no peer-reviewed head-to-head IMERG-vs-ERA5-vs-gauge study for Jakarta itself.

### Cited Findings
- IMERG Early, Late and Final were validated against Indonesian rain gauges 2016-2020. Of 13 extreme-rain indices, IMERG underestimated 9 and overestimated 4. Performance was good (KGE > 0.4) for R95p, R20mm and RX5day, moderate (KGE 0-0.4) for R99p, R50mm and RX1day. IMERG overestimates light-rain indices (R1mm) and has a high daily false-alarm ratio. IMERG-L performed better than IMERG-E and -F, though differences were small (abstract) — [Ramadhan et al. 2022a, Remote Sensing 14:412](https://doi.org/10.3390/rs14020412)
- The same group, using the same 2016-2020 gauges at several time scales: mean correlation about 0.54-0.78 (annual) and 0.62-0.79 (monthly), but only about 0.03-0.28 hourly. IMERG tends to overestimate gauge rainfall overall. Daily probability of detection is above 0.8 at all stations, with a relatively high false-alarm ratio (from search snippet of abstract; check exact FAR wording in full text) — [Ramadhan et al. 2022b, Remote Sensing 14:1172](https://doi.org/10.3390/rs14051172)
- In the Maritime Continent (stations in Malaysia and the Philippines, radar in western Peninsular Malaysia), IMERG V06B daily rain matches station rain between the 85th and 95th percentile but overestimates above the 95th. Large intra-grid variability of extremes causes big sampling errors when a 0.1° box is compared with one gauge. The authors recommend the 95th percentile and caution above it (abstract) — [Da Silva et al. 2021, Earth and Space Science](https://doi.org/10.1029/2021EA001738)
- ERA5 checked against 24 h gauge totals at 5,637 stations (2001-2020): the largest random errors are in the tropics, following the ITCZ. ERA5 cannot reproduce the highest observed totals but generally captures their location and pattern. The authors advise that ERA5 precipitation is mostly suited to extratropical monitoring (from search summaries of the abstract) — [Lavers et al. 2022, QJRMS](https://doi.org/10.1002/qj.4351)
- The early-January 2020 Jakarta rain was the highest recorded since 1866. It was driven by a cross-equatorial northerly surge together with equatorial waves (Kelvin, TD-type, eastward inertia-gravity) and the MJO — [Lubis et al. 2022, GRL](https://doi.org/10.1029/2022GL101513)
- Halim Perdanakusuma airport recorded 377 mm on the night of 31 Dec 2019 to 1 Jan 2020. This gauge value matches the thesis figure and comes from a paper on urban warming and sub-daily extremes in Jakarta — [Siswanto et al. 2022, JMSJ](https://doi.org/10.2151/jmsj.2022-023)
- For Jakarta's Ciliwung basin, GSMaP Gauge V7 matched five hourly stations better than GSMaP NRT. Gauge-adjusted data suit replays of past floods, but the near-real-time product is hard to use for real-time flood forecasting in Jakarta, partly because urban basins have very short concentration times (abstract) — [Priyambodoho et al. 2021, PEPS](https://doi.org/10.1186/s40645-021-00425-8)

### Inferences
- The thesis's 31 / 101 / 377 mm case is consistent with three published patterns: ERA5 cannot reach the highest tropical totals (Lavers 2022), IMERG underestimates the most extreme daily maxima such as RX1day (Ramadhan 2022a), and one gauge sits inside a much smoother 0.1° box (Da Silva 2021). Both gridded products should therefore be expected to under-read an event like 1 Jan 2020, ERA5 far more.
- A thesis can argue that rain-source choice is itself a modelling decision. The published accuracy gap for heavy tropical rain (IMERG closer to gauges than ERA5) offers a physical reason why IMERG raised PR-AUC.
- Ramadhan 2022a finds Early/Late as good as or better than Final. This supports serving IMERG Early: the training data (Final) and the served input (Early) are not expected to differ much in skill for extremes over Indonesia. This is an inference; Seo 2023 below shows Early can carry a wet bias elsewhere.

### Gaps
- No peer-reviewed study found that compares IMERG and ERA5 against the same Indonesian or Jakarta gauges for daily extremes. One Vietnam typhoon-season study reportedly found that both ERA5-Land and IMERG missed peak intensities against more than 1,200 gauges. One 2025 Southeast Asia study evaluated CPC, CHIRPS, IMERG, ERA5 and PERSIANN against the SAOBS gauge analysis 2001-2017 (monthly aggregates; [PMC11936298](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11936298/)). Neither citation (authors, journal, DOI) was verified here: needs verification.
- The full text of Lavers 2022 was not read. The "tropics largest error" and "cannot model highest totals" statements come from the abstract as relayed by search summaries.

## Q2. Which studies use IMERG (especially Early/Late) as input to flood prediction or early warning, and with what skill?

### Takeaway
The evidence is mixed and mostly hydrological (streamflow). IMERG-Early without bias correction gave almost no streamflow skill in Iowa, while IMERG-Final matched radar above 100 km². For Jakarta, a near-real-time satellite product (GSMaP NRT) was judged hard to use for real-time flood forecasting. I found no peer-reviewed study that uses IMERG as a predictor in a statistical or ML flood-occurrence model for Jakarta, so the thesis's IMERG-vs-ERA5 ablation is new.

### Cited Findings
- In Iowa (2016-2020, MRMS radar and USGS streamflow as reference), IMERG-Early overestimates precipitation, especially in warm months. Driving the Hillslope Link Model with it gave high hit and false-alarm rates and almost no KGE skill at 10-30,000 km². The authors say it needs bias correction before real-time flood use. IMERG-Final was comparable to MRMS above 100 km², a scale limit set by IMERG's resolution (abstract) — [Seo et al. 2023, J. Hydrometeorology](https://doi.org/10.1175/JHM-D-22-0129.1)
- In Jakarta, GSMaP NRT (near-real-time) was less accurate than GSMaP Gauge against hourly Ciliwung stations and judged challenging for real-time flood forecasting (abstract) — [Priyambodoho et al. 2021](https://doi.org/10.1186/s40645-021-00425-8)
- The authors of the Indonesian IMERG extremes study conclude that IMERG-E and IMERG-L, with lower latency than IMERG-F, have strong potential for extreme-rain observation and flood modelling in the Indonesian Maritime Continent (from search summary of the paper) — [Ramadhan et al. 2022a](https://doi.org/10.3390/rs14020412)
- IMERG Early has about 4 h latency and Late about 14 h. Early uses forward propagation only, Late both forward and backward — [NASA GPM, IMERG Early Run](https://gpm.nasa.gov/taxonomy/term/1357) (agency documentation, not peer-reviewed)

### Inferences
- Seo 2023 evaluates continuous streamflow at basin scale; the thesis predicts binary flood-days per kecamatan. Ranking metrics (ROC-AUC, PR-AUC) do not depend on a constant wet bias the way KGE does, so a biased but well-ranked IMERG-Early can still help a classifier. Present this as an inference, not a finding.
- The thesis result (IMERG beats ERA5 on the same rows) is direct evidence that complements the hydrological literature. It shows the source matters for a data-driven flood-occurrence model as well.

### Gaps
- No peer-reviewed IMERG-driven ML flood-occurrence model for Jakarta or Indonesia was found. Conference work (e.g. an EGU 2025 LSTM abstract using near-real-time IMERG in the UK) exists but is not peer-reviewed.
- Peer-reviewed skill figures for IMERG-Late in flood forecasting were not found.

## Q3. Which papers document leakage or optimistic random cross-validation in environmental / hydrological ML and recommend temporal or spatial blocking?

### Takeaway
There is a well-established literature. Random cross-validation on dependent data underestimates prediction error (Roberts 2017). Spatial validation can turn an apparently good model into one with near-zero skill (Ploton 2020). Leakage is widespread across ML-based science, and fixing it can erase the advantage of complex models (Kapoor & Narayanan 2023). The thesis's 0.899 (random) vs 0.826 (by year) drop and its 0.812 -> 0.889 leakage inflation are local instances of these documented effects.

### Cited Findings
- Random cross-validation ignores dependence (temporal, spatial, hierarchical, phylogenetic) and underestimates predictive error. Block cross-validation is almost always more appropriate when predicting to new data or new predictor space. It is recommended wherever such structure exists, even when residuals look uncorrelated. Blocking can force extrapolation, so blocks must be chosen with care (classic) — [Roberts et al. 2017, Ecography](https://doi.org/10.1111/ecog.02881)
- Central African forest biomass from 11.8 million trees and a random forest: standard non-spatial validation suggested the model explained more than half of the biomass variation. Spatial validation that accounts for spatial autocorrelation revealed "quasi-null predictive power" (abstract) — [Ploton et al. 2020, Nature Communications](https://doi.org/10.1038/s41467-020-18321-y)
- Leakage was found in at least 294 papers across 17 fields (a lower bound). In a civil-war prediction case study, complex ML models did not clearly beat decades-old logistic regression once leakage was corrected. The authors propose "model info sheets" and a leakage taxonomy that includes features that would not be available at prediction time and non-independence between train and test — [Kapoor & Narayanan 2023, Patterns](https://doi.org/10.1016/j.patter.2023.100804)
- Leakage is defined formally as information in training or features that would not legitimately be available at prediction time (classic) — [Kaufman et al. 2012, ACM TKDD](https://doi.org/10.1145/2382577.2382579)
- Groundwater-level deep learning on 100 time series: blocked CV, repeated out-of-sample and simple out-of-sample validation were compared. The most common simple out-of-sample split gave the most uncertain performance estimate, and blocked CV the most representative (from search summary of abstract) — [Doll et al. 2026, GMD](https://doi.org/10.5194/gmd-19-2657-2026)

### Inferences
- The historical-frequency feature (0.812 -> 0.889) is target leakage in Kapoor & Narayanan's sense: it carried label information from the evaluation period. The fix (events from earlier years only) is the "feature available at prediction time" rule of Kaufman 2012.
- The random-split figure (0.899) vs the by-year figure (0.826) matches the temporal-dependence case in Roberts 2017. Kecamatan-months within the same year share weather regimes, so random splits put near-duplicates on both sides.

### Gaps
- No peer-reviewed paper found that quantifies random-vs-temporal-split inflation specifically for urban flood-occurrence classifiers. Hydrology examples (Doll 2026, groundwater) and ecology (Roberts, Ploton) are the closest.

## Q4. Do simple baselines (rain sums, antecedent rainfall, rainfall thresholds) match ML flood models?

### Takeaway
Hydrology has long recommended judging any forecast against simple benchmarks (Seibert 2001; Pappenberger 2015). Leakage-corrected comparisons outside hydrology show complex ML often does not beat simple models (Kapoor & Narayanan 2023). I found no peer-reviewed study showing that a plain rain sum matches an ML flood-occurrence model. The thesis's 2026 out-of-time result (0.844 vs 0.821, CI includes 0) is therefore a contribution, not a confirmation of a known result.

### Cited Findings
- Benchmarks are needed to show a hydrological model adds value over simple reference predictions (classic, short commentary) — [Seibert 2001, Hydrological Processes](https://doi.org/10.1002/hyp.446)
- Forecast skill should be reported relative to explicit benchmarks such as climatology or persistence. Whether a system looks skilful depends strongly on the benchmark chosen; the paper tests this on a hydrological ensemble prediction system (title and scope; full text not read) — [Pappenberger et al. 2015, J. Hydrology](https://doi.org/10.1016/j.jhydrol.2015.01.024)
- After leakage correction, complex ML did not clearly outperform logistic regression in the civil-war case study — [Kapoor & Narayanan 2023](https://doi.org/10.1016/j.patter.2023.100804)

### Inferences
- An out-of-time test against a 7-day rain sum is a Seibert/Pappenberger-style benchmark. The finding that the model ties with it (CI of the difference includes 0) should be reported as the main honest result, not hidden.
- A plausible reading, consistent with Q1: once the rain source is good (IMERG), much of the skill is already in recent rain. Place and season add skill in the by-year tests but did not separate from the rain sum on 2026.

### Gaps
- No peer-reviewed flood-occurrence study comparing ML with an antecedent-rain or rain-sum baseline in a tropical city was found in the searches run. Search results surfaced only preprints (EGUsphere) and a Shenzhen threshold study whose citation was not verified.

## Q5. What research gap do these findings fill?

### Takeaway
Three gaps remain open in the literature, and the thesis results address each one directly.

### Cited Findings
- Satellite-rain evaluations over Indonesia stop at rainfall accuracy (Ramadhan 2022a, 2022b; Da Silva 2021) or hydraulic replays (Priyambodoho 2021). ERA5's tropical weakness is documented only against gauges (Lavers 2022). — [Ramadhan 2022a](https://doi.org/10.3390/rs14020412); [Da Silva 2021](https://doi.org/10.1029/2021EA001738); [Priyambodoho 2021](https://doi.org/10.1186/s40645-021-00425-8); [Lavers 2022](https://doi.org/10.1002/qj.4351)
- The validation literature warns about random splits and leakage in general (Roberts 2017; Ploton 2020; Kapoor & Narayanan 2023) and asks for benchmarks (Seibert 2001; Pappenberger 2015). — [Roberts 2017](https://doi.org/10.1111/ecog.02881); [Ploton 2020](https://doi.org/10.1038/s41467-020-18321-y); [Kapoor & Narayanan 2023](https://doi.org/10.1016/j.patter.2023.100804); [Pappenberger 2015](https://doi.org/10.1016/j.jhydrol.2015.01.024)

### Inferences
- Research gap paragraph (draft for the thesis): Gauge studies show that IMERG, including its near-real-time Early and Late runs, captures heavy rain over Indonesia better than one would expect of ERA5, whose largest errors lie in the tropics and which cannot reach the highest daily totals. No study, however, has measured what this difference means for a data-driven flood-occurrence model in Jakarta. Separately, the validation literature shows that random splits and leaked features inflate apparent skill in environmental ML, and hydrologists have long asked that models be judged against simple benchmarks. Yet published urban flood models for Jakarta report neither year-blocked nor out-of-time scores against a plain rainfall baseline. This thesis fills both gaps on the same BPBD-labelled kecamatan-day data (2013-2025). It swaps only the rain source and finds a significant gain for IMERG (PR-AUC 0.087 -> 0.177). It also shows how much a random split (0.899 vs 0.826) and a leaky history feature (0.812 -> 0.889) inflate the score. Finally, it reports that on unseen 2026 days the model does not significantly beat a 7-day rain sum (0.844 vs 0.821), an honest benchmark result that the literature asks for but rarely reports.

### Gaps
- The claim that "published Jakarta flood ML models do not report year-blocked or out-of-time scores" rests on the absence of such papers in these searches. A dedicated survey of Jakarta flood ML papers (other researchers' scope) is needed before stating it as fact.
