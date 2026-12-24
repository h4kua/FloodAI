# Jakarta flood ML literature and limits of DEM/HAND susceptibility mapping in dense, pumped, subsiding cities

Verification note: every DOI below was resolved against the Crossref API on 2026-12-01 (title, authors, journal, volume, pages and year match). Details on data, validation and metrics come from abstracts or publisher/indexer pages fetched the same day. Items marked "needs verification" are only partly confirmed.

## Q1. Which studies predict floods in Jakarta with ML or statistical models? What labels, inputs, time step, validation and metrics?

### Takeaway
Published Jakarta flood ML work is thin and recent. Most of it is in Indonesian national journals (2024-2026). It uses either static GIS layers (susceptibility maps) or rainfall-only daily series. Validation is usually random, and the labels are municipal or BNPB records. The one study with official labels and a chronological split (Rizky et al. 2026) shows rainfall-only daily models are weak: ROC-AUC 0.74 and precision 0.05, and Random Forest finds no flood at all. None of these studies tests a model out of time on a later season or runs it live.

### Cited Findings
- **Wibowo & Achadi (2026), Jurnal Teknik Informatika (UIN Jakarta) 19(1):38-51, DOI 10.15408/jti.v19i1.49010.** Urban flood risk map for Jakarta.
  - Inputs: satellite rainfall, topography, land use/land cover, NDVI and IoT river water levels, 2023-2025.
  - Labels: municipal flood records combined with satellite-derived inundation.
  - Results: XGBoost AUC 0.91, Gradient Boosting 0.89, Random Forest 0.87. SHAP ranks rainfall intensity, elevation, distance to river and built-up share highest.
  - The validation scheme and time step are not stated. The authors note uncertainty in flood labels and missing high-resolution drainage data. — [Jurnal Teknik Informatika](https://journal.uinjkt.ac.id/index.php/ti/article/view/49010); [DOI](https://doi.org/10.15408/jti.v19i1.49010)
- **Rizky, Umam & Handayani (2026), Information Technology Education Journal 5(3):60-77, DOI 10.59562/intec.v5i3.13107.** Next-day flood-risk detection for Jakarta with LSTM, Random Forest and a hybrid LSTM-RF.
  - Inputs and labels: ERA5-Land rainfall only (lagged, rolling and seasonal features). Labels are official BNPB DIBI records.
  - Data: daily, 4,134 days, of which 132 are flood days. Train, validation and test are split chronologically.
  - LSTM at threshold 0.5: ROC-AUC 0.736, recall 0.74, precision 0.055.
  - RF and the hybrid reach accuracy 0.967 but detect no flood on the test set.
  - Conclusion: accuracy misleads for rare events. Rainfall-only models need threshold calibration, more labels and hydrological predictors. — [ScholarBro summary](https://scholarbro.com/p/42825-a-rainfall-only-hybrid-lstm-random-forest-framework-for-data-driven-ur); [DOI](https://doi.org/10.59562/intec.v5i3.13107)
- **Haris et al. (2024), J-ICOM 5(1):43-49, DOI 10.55377/j-icom.v5i1.8153.** K-Means plus Random Forest on 2020 Jakarta water-level data. It classifies observed flood conditions (accuracy about 0.95) rather than forecasting them. — [J-ICOM PDF](https://ejurnalunsam.id/index.php/jicom/article/download/8153/4697/); [DOI](https://doi.org/10.55377/j-icom.v5i1.8153)
- **Wardoyo (2026), Sci-tech Journal 5(1), DOI 10.56709/stj.v5i1.961.** Compares XGBoost and Random Forest for flood potential in DKI Jakarta. Only the title and DOI were confirmed (Crossref). Data, validation and metrics: needs verification.
- **Hybrid LSTM-RF study in INTECOMS (2025).** Five Indonesian provinces including Jakarta. It uses PetaBencana.id crowdsourced reports from Jan 2018 to Feb 2024 as the flood record. Full citation and DOI: needs verification. — [INTECOMS PDF](https://journal.ipm2kpe.or.id/index.php/INTECOM/article/download/13991/8947/125969)
- **Budiyono et al. (2015), Natural Hazards 75:389-413, DOI 10.1007/s11069-014-1327-9 (online 2014).** "Flood risk assessment for delta mega-cities: a case study of Jakarta." A model-based risk assessment (hazard × exposure × vulnerability), not ML. It is the standard Jakarta flood-risk reference. — [DOI](https://doi.org/10.1007/s11069-014-1327-9)
- **Ogie et al. (2019), Computers, Environment and Urban Systems 73:108-117, DOI 10.1016/j.compenvurbsys.2018.09.002.** Lessons from three years of PetaJakarta.org: citizens' social-media flood reports passed to BPBD DKI Jakarta, with more than 3,000 users per hour at peak. Documents what crowdsourced labels can and cannot provide. — [UOW repository](https://ro.uow.edu.au/articles/journal_contribution/Crowdsourced_social_media_data_for_disaster_management_Lessons_from_the_PetaJakarta_org_project/27757980); [DOI](https://doi.org/10.1016/j.compenvurbsys.2018.09.002)

### Inferences
- In the Jakarta studies found, labels are static flood points or inundation maps, BNPB DIBI daily records, or PetaBencana reports. None uses BPBD DKI per-kelurahan/RW event records from 2013 onward joined to IMERG at kecamatan-day level.
- The headline AUCs (0.87-0.91) come from susceptibility designs whose validation is not stated or is random. The thesis can contrast this with its by-year out-of-sample tests (ROC-AUC about 0.84) and its 2026 out-of-time replay.
- Rizky et al. is the closest comparator: daily, official labels, chronological split. Its result (rain-only AUC 0.74, RF predicting no floods) matches the thesis's finding that rain alone gives about 0.74-0.75. It also supports the thesis's case for place and season, water-level features and calibration.

### Gaps
- No Q1/Q2 international journal paper was found that applies ML to Jakarta flood occurrence with temporal validation. Searches covered Google-indexed results, ResearchGate and Crossref. Google Scholar and Garuda were not queried directly, so a SINTA paper may have been missed.
- The INTECOMS hybrid paper and Wardoyo (2026) have no confirmed metrics or validation design.
- Wibowo & Achadi (2026): the SINTA rank of the journal was not checked.

## Q2. Are there Jakarta studies that use river water level (TMA/DSDA) or satellite rain for warnings? Any that evaluate the official Siaga levels?

### Takeaway
Water-level work for Jakarta forecasts the Katulampa level hourly with LSTMs. It does not predict flood occurrence. Satellite-rain work evaluates GSMaP or IMERG as rainfall inputs, not as flood predictors. None of the studies found evaluates the official DSDA Siaga 1/2/3 statuses against recorded floods.

### Cited Findings
- **Kardhana, Valerian, Rohmat & Kusuma (2022), Water 14(9):1469, DOI 10.3390/w14091469.**
  - Method: LSTM on 13 LAPAN Sadewa satellite fields (cloud, rain, water vapour, wind) to predict the hourly Katulampa Barrage water level.
  - Results: R² about 0.86 at the current time and above 0.80 up to 24 h ahead, with a random 70/30 split.
  - Limits: it missed many high-water events (15 of 26 test events above +80 cm). The goal is a lead time longer than the 13-14 h Katulampa-to-Jakarta travel time. — [MDPI](https://www.mdpi.com/2073-4441/14/9/1469); [DOI](https://doi.org/10.3390/w14091469)
- **Kardhana, Deno, Rohmat & Wijayasari (2026), Environmental Challenges 23:101464, DOI 10.1016/j.envc.2026.101464.** "From unreliable observations to reliable forecasts: Enhancing Jakarta flood prediction using HEC-HMS-assisted LSTM modeling."
  - An LSTM trained on raw Katulampa observations did poorly because of low-quality gauge data.
  - The HEC-HMS-assisted LSTM forecasts up to 6 h ahead. These details come from a search snippet; the full text returned 403. — [ScienceDirect](https://www.sciencedirect.com/science/article/pii/S2667010026000594); [DOI](https://doi.org/10.1016/j.envc.2026.101464)
- **Priyambodoho, Kure, Yagi & Januriyadi (2021), Progress in Earth and Planetary Science 8:34, DOI 10.1186/s40645-021-00425-8.**
  - Compared GSMaP NRT and Gauge V7 with 5 hourly gauges in the Ciliwung basin, then drove a rainfall-runoff-inundation model.
  - Result: GSMaP Gauge reproduces past floods but has no real-time feed, and GSMaP NRT is hard to use for real-time Jakarta forecasting.
  - The abstract cites short concentration times in an urbanized basin and sparse gauges. — [Crossref abstract via DOI](https://doi.org/10.1186/s40645-021-00425-8)
- **Ramadhan, Marzuki et al. (2022), Remote Sensing 14(2):412, DOI 10.3390/rs14020412.** "Capability of GPM IMERG Products for Extreme Precipitation Analysis over the Indonesian Maritime Continent." Finds IMERG captures extreme-rain variability over the region. It is regional, not Jakarta-specific. — [MDPI](https://mdpi.com/2072-4292/14/2/412); [DOI](https://doi.org/10.3390/rs14020412)
- The Jakarta Flood Early Warning System (J-FEWS) has been operational since the 2012-2013 floods. It uses telemetry, radar, satellite and NWP data. Source: a ResearchGate item, not peer-reviewed; needs verification. — [ResearchGate](https://www.researchgate.net/publication/390019680_SISTEM_PERINGATAN_DINI_BANJIR_JAKARTA)

### Inferences
- The thesis appears to be the first to:
  - score DSDA Siaga statuses (2016-2021 archive plus 2025) as a flood-day classifier against BPBD records;
  - show that gate-operated and tidal posts (P.A. Hek, Jembatan Merah, Istiqlal) sit at Siaga 3+ on 58-94 % of days;
  - combine the statuses with an IMERG-driven daily model in a learned decision layer.
- Priyambodoho et al. directly motivates the thesis's choice of IMERG Early (latency about 4 h) over gauge-corrected products for live use.

### Gaps
- No peer-reviewed evaluation of the official Siaga thresholds against flood occurrence was found. This is a negative search result, not proof that none exists.
- No Jakarta study was found that uses IMERG Early operationally for flood warnings.

## Q3. What literature reports HAND/DEM flood mapping failing in urban areas (buildings in DSMs, drainage, pumps, polders, subsidence)? Is a bare-earth DEM the remedy?

### Takeaway
HAND assumes water drains by gravity to the nearest channel, and its skill depends on the DEM's vertical accuracy. It degrades in low-relief terrain and where the DEM contains buildings. DEMNAS is a mixed DSM/DTM product, and Jakarta's north is subsiding, pumped polder where gravity drainage no longer holds. Together these explain why elevation and HAND rank kelurahan the wrong way. FABDEM (buildings and forests removed) is the standard partial remedy. It cannot represent pumps, seawalls or polder boundaries.

### Cited Findings
- **Nobre et al. (2011), Journal of Hydrology 404:13-29, DOI 10.1016/j.jhydrol.2011.03.051.** The original HAND paper: terrain height normalised to the nearest drainage along flow paths. This is the gravity-drainage assumption that fails in pumped polders. — [DOI](https://doi.org/10.1016/j.jhydrol.2011.03.051)
- **Johnson, Munasinghe, Eyelade & Cohen (2019), NHESS 19:2405-2420, DOI 10.5194/nhess-19-2405-2019.**
  - Tested against 28 remotely sensed inundation maps and 54 reaches.
  - NWM-HAND does not capture inundated cells accurately. It underpredicts on low-order reaches.
  - Errors persist in low-relief regions and where streamflow is badly biased.
  - It only flags regions at risk along 4th-order and larger streams. — [NHESS](https://nhess.copernicus.org/articles/19/2405/2019/); [DOI](https://doi.org/10.5194/nhess-19-2405-2019)
- **Aristizabal, Chegini, Petrochenkov, Salas & Judge (2024), HESS 28:1287-1315, DOI 10.5194/hess-28-1287-2024.**
  - Lidar (3DEP) DEMs improved HAND flood-map extent in about 80 % of catchments. Skill dropped significantly at 60-90 m.
  - The review section notes vertical-accuracy limits under vegetation, buildings and bridges. It also notes that extents in low-relief areas are very sensitive to vertical error. — [HESS](https://hess.copernicus.org/articles/28/1287/2024/); [DOI](https://doi.org/10.5194/hess-28-1287-2024)
- **Hawker et al. (2022), Environmental Research Letters 17:024016, DOI 10.1088/1748-9326/ac4d4f.**
  - FABDEM: Copernicus GLO-30 with buildings and trees removed by machine learning.
  - Mean absolute error in built-up areas fell from 1.61 m to 1.12 m. Residual metre-level error remains, which matters in a flat delta. — [IOP](https://iopscience.iop.org/article/10.1088/1748-9326/ac4d4f); [DOI](https://doi.org/10.1088/1748-9326/ac4d4f)
- **Julzarika & Harintaka (2019), "Indonesian DEMNAS: DSM or DTM?", IEEE AGERS 2019, pp. 31-36, DOI 10.1109/agers48446.2019.9034351 (conference).**
  - Concludes DEMNAS lies between a DSM and a DTM, so it partly carries building and canopy heights.
  - Independent vertical-accuracy checks of DEMNAS range from LE90 about 1.8 m (Medan) to about 8.2 m. These come from secondary papers found in search and need verification. — [DOI](https://doi.org/10.1109/agers48446.2019.9034351); [Vilnius Tech GAC paper](https://journals.vilniustech.lt/index.php/GAC/article/view/18168)
- **Abidin et al. (2011), Natural Hazards 59:1753-1771, DOI 10.1007/s11069-011-9866-9.** Jakarta land subsidence and its relation to urban development. — [DOI](https://doi.org/10.1007/s11069-011-9866-9)
- **Abidin et al. (2015), Proc. IAHS 370:15-20, DOI 10.5194/piahs-370-15-2015 (conference proceedings).**
  - Subsidence rates are typically about 3-10 cm/yr and vary in space and time.
  - Subsidence worsens coastal flooding and also riverine flooding along rivers, by changing canal flow and breaking drainage. — [PIAHS](https://piahs.copernicus.org/articles/370/15/2015/); [DOI](https://doi.org/10.5194/piahs-370-15-2015)
- **Budiyono, Marfai, Aerts, de Moel & Ward (2017), "Flood Risk in Polder Systems in Jakarta: Present and Future Analyses", in *Disaster Risk Reduction* (Springer), pp. 517-537, DOI 10.1007/978-3-319-54466-3_21 (book chapter).** Models flood risk per polder under subsidence scenarios and finds polders sharply reduce risk. Shows that north Jakarta's flood exposure is set by polder and pump operation, not by terrain. — [VU repository PDF](https://research.vu.nl/ws/portalfiles/portal/305246701/Flood_risk_in_polder_systems_in_Jakarta_present_and_future_analyses.pdf); [DOI](https://doi.org/10.1007/978-3-319-54466-3_21)
- **World Bank (2020), Jakarta Urgent Flood Mitigation Project (grey literature).**
  - The Sentiong pumping station was built where gravity drainage no longer works because of severe subsidence.
  - Existing pump capacity had not been updated for predicted subsidence. — [World Bank PDF](https://documents1.worldbank.org/curated/en/645041582041426391/pdf/Indonesia-Jakarta-Urgent-Flood-Mitigation-Project.pdf)
- **Bennett et al. (2023), Natural Hazards 118:277-305, DOI 10.1007/s11069-023-06001-1.** Compound flooding in north Jakarta.
  - Floods arise from river-inlet bank overspill when surge and wind/wave setup block drainage, not from overtopping of sea defences.
  - With subsidence, most of the city falls below mean sea level by 2100.
  - A search snippet says a Jakarta compound-flood study treated DEMNAS (8.5 m) as a DSM that includes buildings and seawalls. Attribution to Bennett et al. needs verification. — [DOI](https://doi.org/10.1007/s11069-023-06001-1)

### Inferences
- Three mechanisms explain the thesis's negative result: points at the 0.43-0.51 mean percentile and Spearman -0.13 to -0.39 for kelurahan.
  1. DEMNAS carries building heights, which adds metre-scale noise in a city where relief is a few metres (Julzarika & Harintaka 2019; Hawker et al. 2022; Aristizabal et al. 2024).
  2. HAND's gravity-to-nearest-channel assumption (Nobre et al. 2011) fails where water is pumped over seawalls (Budiyono et al. 2017; World Bank 2020). Low terrain is then protected rather than exposed.
  3. Subsidence makes any static DEM stale and turns elevation into a proxy for polder protection (Abidin et al. 2011, 2015).
  Recorded floods sit in river valleys (Ciliwung, Kampung Melayu), consistent with riverine overbank flow, not terrain lows.
- FABDEM would reduce the building bias. Given residual error of about 1.1 m and the polder effect, it is unlikely to reverse the ranking. Testing FABDEM would make a reasonable robustness check in the thesis.

### Gaps
- No peer-reviewed study was found that measures HAND skill specifically inside a pumped polder city. The argument combines general HAND limitations with Jakarta polder and subsidence literature.
- No paper quantifying DEMNAS building-induced error in Jakarta was found.

## Q4. Where is the gap relative to deFlood.ai?

### Takeaway
No reviewed study combines the following:
- a daily kecamatan model on satellite rain;
- BPBD event labels from 2013 onward;
- by-year and out-of-time (2026) testing with calibration;
- an evaluation of official river-post Siaga statuses;
- a live 15-minute operational system with a learned decision layer behind safety rules.

### Cited Findings
- Static susceptibility ML with unstated validation (Wibowo & Achadi 2026) and rainfall-only daily ML with a chronological split (Rizky et al. 2026) are the nearest ML comparators. — [JTI](https://doi.org/10.15408/jti.v19i1.49010); [INTEC](https://doi.org/10.59562/intec.v5i3.13107)
- Water-level ML predicts the Katulampa level, not flood occurrence, and uses a random split (Kardhana et al. 2022). — [Water](https://doi.org/10.3390/w14091469)
- Satellite rain has been judged too uncertain in near-real time for Jakarta forecasting with GSMaP NRT (Priyambodoho et al. 2021). — [PEPS](https://doi.org/10.1186/s40645-021-00425-8)

### Inferences
**Research-gap paragraph (draft for the thesis):** Earlier machine-learning work on Jakarta floods falls into three groups.
1. Static susceptibility maps from terrain, land cover and rainfall layers, with labels from municipal records or inundation maps. These report AUC 0.87-0.91 without stating a temporal validation (Wibowo & Achadi, 2026).
2. Rainfall-only daily classifiers on BNPB DIBI labels. Under a chronological split these reach only ROC-AUC 0.74 at precision 0.05 (Rizky et al., 2026).
3. Hydrological forecasts of the Katulampa water level, which predict a river stage rather than flooding and are validated on random splits (Kardhana et al., 2022, 2026).

Satellite rainfall has been tested for Jakarta mainly as an input to physical models, with near-real-time products judged too uncertain (Priyambodoho et al., 2021). No study found evaluates the official DSDA Siaga statuses against recorded floods. None tests a model on a later, unseen flood season, and none reports the behaviour of an operating warning system.

Terrain-based indices such as HAND rest on gravity drainage and on a bare-earth DEM (Nobre et al., 2011; Johnson et al., 2019; Aristizabal et al., 2024). Neither assumption holds in Jakarta: DEMNAS partly carries building heights (Julzarika & Harintaka, 2019), and the north is a subsiding, pumped polder system (Abidin et al., 2011, 2015; Budiyono et al., 2017). This explains why elevation ranked kelurahan in the wrong direction in this study.

This thesis fills the gap with the following:
- a daily kecamatan model on IMERG and BPBD events since 2013, tested year by year and out of time on 2026;
- an assessment of the Siaga statuses, including gate and tidal posts that are almost always "on";
- a calibrated, learned decision layer behind deterministic safety rules, running live every 15 minutes.

### Gaps
- The claim that no comparable operational ML system exists for Jakarta rests on the searches above. Not searched: PetaBencana's own publications after 2022, BMKG/BNPB technical reports, and Garuda full-text search.
