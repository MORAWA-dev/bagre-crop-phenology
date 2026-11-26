# When clouds erase growing seasons

## Quantifying observation bias in Sentinel-2 crop phenology in Bagré, Burkina Faso

Ibrahim Kabore | November 2026 | Independent exploratory study

Can satellite-derived crop calendars distinguish real agricultural change from missing optical observations? A striking difference between 2024 and 2025 prompted a controlled experiment: remove 2025 observations according to the 2024 availability mask, keeping all remaining NDVI values unchanged.

### Methods

100 ten-day Sentinel-2 NDVI composites from August 2023 to May 2026 cover two analysis years with temporal padding. The fixed 40 m grid has 102,256 cells; 50,199 have WorldCover 2021 crop fraction ≥50%. Conservative SCL masking, weighted Whittaker smoothing (λ=10), a 25% relative amplitude crossing, peak separation ≥80 days and supported rise/fall crossings define complete spectral cycles. Long gaps are not extrapolated. No annual crop or field phenology labels are available.

### Smoothing and annual results

In an artificial three-bin gap test (300 sampled pixels, 900 held-out observations), Savitzky–Golay achieved NDVI RMSE 0.0530, Whittaker λ=3 0.0541, λ=10 0.0602 and λ=30 0.0701. This tests NDVI reconstruction, not accuracy of phenological dates. The predefined λ=10 remains the primary method.

2024 had 37,138 supported pixels (only 2,085 with at least one detected complete cycle). 2025 had 50,120 supported pixels, including 42,834 single-cycle and 5,265 multiple-cycle pixels. Median strongest-cycle length was 105 and 155 days, respectively. On common annual support, 34,857 of 37,122 pixels showed increased detected counts; the 2024 rainy-season optical gap makes actual intensification uninterpretable.

The 2025 sensitivity comparison gave 88.9% count agreement for Savitzky–Golay and 97.7% for a Whittaker threshold of 40%. Median absolute strongest matched season SOS differences were 12.5 and 14.3 days; LOS differences 22.1 and 31.2 days. These are method disagreements, not validated error bars.

### Controlled observation-gap experiment

Match each 2025 bin to the nearest 2024 bin at the same seasonal phase (maximum offset five days), then intersect the masks. Original padding remains unchanged. After recomputing the same detector, 21,955 of 50,120 originally supported pixels lost annual support (43.8%). Among 28,165 still supported, 26,902 had fewer complete cycles (95.5%), 1,204 unchanged, 59 more. Of 27,476 originally positive paired pixels, 26,377 became zero (96.0%). Total detected cycles on paired support fell from 28,248 to 1,355 (95.2%).

No retained NDVI measurement was altered. Thus missingness alone can cause dramatic detection loss for this 2025 trajectory. This does not quantify the true contribution of cloud masking to the actual 2024–2025 difference; genuine vegetation dynamics may also differ. Observed missingness includes quality masking, not necessarily clouds alone.

### Figure guide

* `01_synthetic_phenology`: conceptual smoothing and complete-cycle rules.
* `02_smoke_test` and `02_coverage`: spatial and temporal observation availability.
* `03_gap_test`: held-out contiguous NDVI reconstruction.
* `04_phenology_maps`: annual detected counts and strongest-season dates.
* `05_cycle_change`: apparent interannual count changes, confounded by observation availability.
* `06_example_profiles` and `06_ndvi_2025.gif`: illustrative time series and 36-frame NDVI animation.
* `07_cloud_gap_impact`: paired mask experiment, support loss and count changes.
* `qgis/Bagre_Phenology.png`: cartographic synthesis; white means masked or unsupported, purple zero in cycle-count panels means no complete cycle detected.

### Conclusion

Observation availability should accompany every satellite-derived phenology map. Stronger temporal support alone can produce apparent increases in season counts. Dry-window peaks are candidates for further investigation, not proof of irrigation. Future work should incorporate independent field dates and complementary cloud-penetrating SAR observations.
