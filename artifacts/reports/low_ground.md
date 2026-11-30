# Low ground from DEMNAS (height above the nearest river or canal)

Simplified HAND: elevation minus the water-surface elevation of the nearest river or canal cell (OSM), ~25 m cells.
Jakarta cells with elevation data: 100% (the south-west DEMNAS tile 106.5-106.75 / -6.25 to -6.5 is missing).

- Share of Jakarta at <= 1 m above its nearest river: 16%; <= 3 m: 34%.
- BPBD flood-prone points (154): mean percentile of their HAND among all Jakarta cells 0.509 (95 % CI [0.47, 0.544]; 0.5 = random, lower = the points sit on lower ground); with raw elevation 0.474.
- Kelurahan (94): Spearman of BPBD flood days 2013-2025 with the share of ground <= 3 m above the river within ~500 m: -0.246; with low raw elevation: -0.385.

Straight-line nearest river, not the flow path; small drains are not in OSM's river/canal set; the DEM is from before
recent land subsidence. Low ground is where water collects first, not a forecast.

## Other shapes of the same DEM (same checks)

| Measure | BPBD points, mean percentile (0.5 = random) | Kelurahan, Spearman of "lower" with flood days |
|---|---|---|
| Raw elevation | 0.474 | -0.386 |
| HAND <= 3 m share (above) | 0.509 [0.470, 0.544] | -0.246 |
| Local hollow (TPI), 300 m | 0.447 | -0.215 |
| Local hollow (TPI), 1 km | 0.431 | -0.180 |
| Local hollow (TPI), 2 km | 0.433 | -0.127 |

Spot values: Kampung Melayu and Bidara Cina (Ciliwung banks, among the most flooded kelurahan) come out 12-14 m above
their nearest river; Pluit (a pumped polder) 1.5 m. DEMNAS in a dense city carries buildings, and the low north is
drained by polders and pumps, so BPBD's flood days sit in the river valleys of the south and east, not on the lowest
ground. Result: no measure from this DEM marks flood-prone places better than chance (the TPI's 0.43 is the closest),
and every one ranks kelurahan the wrong way round. The layer is NOT on the site; the overlay is not committed.
