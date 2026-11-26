# Bagré crop phenology: when observation gaps erase detected seasons

Independent learning project by Ibrahim Kabore, November 2026.

![QGIS synthesis](qgis/Bagre_Phenology.png)

## Experiment
100 ten-day Sentinel-2 NDVI composites, 40 m UTM 30N, two analysis years (2024–2025) with padding. WorldCover 2021 crop fraction ≥50% identifies 50,199 crop-dominated pixels. Weighted Whittaker and Savitzky–Golay reconstruction, threshold-crossing phenology, seasonal count sensitivity, and a controlled test of the 2024 observation mask imposed on 2025 measurements.

| Controlled mask experiment | Pixels or events |
|---|---:|
| Originally supported | 50,120 |
| Lost annual support | 21,955 (43.8%) |
| Paired supported | 28,165 |
| Fewer detected cycles | 26,902 (95.5% paired) |
| Positive-to-zero counts | 26,377 of 27,476 originally positive paired |
| Detected cycles on paired support | 28,248 → 1,355 (−95.2%) |

Holding observed 2025 NDVI fixed and removing observations shows a large detection bias. It does not demonstrate actual crop loss or quantify the exact cause of the real interannual difference. Missingness includes conservative quality masking and the intersection with existing 2025 gaps. No independent field validation.

## Reproduce
Copy `code/` and `notebooks/` into `MyDrive/Bagre_Phenology`; run notebooks 01–07 sequentially on CPU Colab. Replace `YOUR_EARTH_ENGINE_PROJECT_ID` in notebook 02 with your registered project. The acquisition caches batches of three bins. `results/` contains real output tables, `figures/` contains original PNG/PDF figures and a GIF animation, and `qgis/` contains a portable QGIS project and relative rasters. `BLOG_DRAFT.md` explains the research findings.

## Limitations
The crop mask is static, not an annual crop reference; 40 m cells may mix land cover. Detected complete spectral cycles are not validated planting, harvest, cropping intensity or irrigation labels. The artificial mask experiment isolates additional missingness for the 2025 trajectory only. Smoothing reconstruction error is not field date accuracy. Long unsupported observation gaps remain masked.

Data: [Sentinel-2 SR harmonized](https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S2_SR_HARMONIZED), [WorldCover 2021](https://developers.google.com/earth-engine/datasets/catalog/ESA_WorldCover_v200).
