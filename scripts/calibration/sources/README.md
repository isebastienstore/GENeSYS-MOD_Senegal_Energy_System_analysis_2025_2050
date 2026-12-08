# Calibration source provenance

Author: **Ahmany Dan-Baibe Sébastien**

This folder contains the frozen evidence used by the electricity, industry, and transport calibration notebooks. It combines published statistics, transcribed reference tables, modeling assumptions, and an archived calibration run. It is not a single official dataset of observed conditions in 2025.

## Files and traceability

| File | Contents |
|---|---|
| [source_data.xlsx](source_data.xlsx) | 37 worksheets containing transcribed data, technical assumptions, and provenance registers. Formerly named `donnees_sources.xlsx`. |
| [original_sources.zip](original_sources.zip) | Nine archived documents and model files. Formerly named `originaux.zip`; member filenames are unchanged. |
| [source_catalog.csv](source_catalog.csv) | Worksheet-by-worksheet origin, reference locator, calibration use, and qualifications, in English. |
| [reference_links.csv](reference_links.csv) | Publication links and the identifiers used in the workbook registers. |
| [archive_inventory.csv](archive_inventory.csv) | Archive member sizes and verified SHA-256 checksums. |
| [provenance.json](provenance.json) | Dated local audit, file checksums, historical-file comparisons, and unresolved provenance limitations. |
| [verify_sources.py](verify_sources.py) | Standalone integrity check for the two source files and all archive members. |

Both source files were moved unchanged from `inputs/v2/base_year_2025/sources/`. Source worksheet names, original publication titles, and archive member identifiers are preserved for traceability. The notebooks and project documentation are in English. The provenance audit checks local documentary evidence and file identity; it does not constitute fresh online authentication of every publication or independent validation of every transcribed value.

## Published references and how they are used

| Data family | Source and locator | Role and qualification |
|---|---|---|
| Industrial and transport energy | [AFREC African Energy Balances 2025](https://au-afrec.org/sites/default/files/2026-03/Bilan%20Energ%C3%A9tique%202025%20%28FR%29.pdf), Senegal 2022 balance, p. 94 | Historical national energy anchors. The data year is 2022, not the publication vintage or the 2025 calibration year. |
| Manufacturing and GDP | [ANSD Q4 2025 national accounts](https://www.ansd.sn/sites/default/files/2026-03/Rapport%20T4%202025_30_03_2025_22h_20_pp.pdf), table 9, March 2026 vintage, 2014 prices | Updates industrial energy and transport petroleum to 2025. The assumed elasticity is not an observed energy trend. |
| Regional allocation | [ANSD regional accounts 2021–2023](https://www.ansd.sn/sites/default/files/2025-10/Rapport%20Comptes%20regionaux_2021-2023_version_30_09_2025%20OK.pdf), annex table 5 | Secondary-sector activity is a spatial proxy, not regional heat or traffic measurement. |
| Population | [ANSD demographic projections 2023–2073](https://www.ansd.sn/sites/default/files/2024-12/Projections-demographiques_2023-2073-.pdf) | Regional 2023–2025 population projections support passenger allocation and TER updating. The PDF is archived. |
| Historical transport activity | [Transport Starter Data Kit for Senegal](https://zenodo.org/records/10411135) | Historical/imputed activity guides the passenger/freight ratio and minor modes. It is not observed 2025 mobility. The workbook and accompanying Senegal paper are archived. |
| Petroleum sales | [CRSE annual report 2022–2023](https://www.crse.sn/wp-content/uploads/2024/11/RAPPORT-ACTIVITES-CRSE-2022-2023_COMPRESSED-2.PDF.pdf), table 26, p. 73 | Fuel proportions and the canoe-gasoline boundary adjustment. Sales categories and transport consumption have different scopes. |
| Fuel properties | [IPCC 2006 Guidelines, Volume 2, Chapter 1](https://www.ipcc-nggip.iges.or.jp/public/2006gl/pdf/2_Volume2/V2_1_Ch1_Introduction.pdf), tables 1.2 and 1.4 | International default calorific values and combustion factors, not measured Senegalese parameters. |
| TER trips | [ANSD SESN 2024](https://www.ansd.sn/sites/default/files/2026-10/Section-E_Systeme-productif_SESN2024.pdf), pp. 184–185 | Annual ridership; conversion to services also assumes trip length. |
| TER electricity, plant and substation references | [SENELEC annual report 2024](https://www.senelec.sn/media/rapports/pdf/rapport-annuel-senelec-20241760024319_1.pdf), pp. 18–35 | TER delivery of 16,401 MWh is used for reconstruction; plant/substation data support allocation rather than replacing national 2025 totals. |
| BRT operations | [World Bank ISR05542](https://documents1.worldbank.org/curated/en/099100125171039446/pdf/P156186-09845e2c-8f26-4aeb-8553-d832bcfa7258.pdf), p. 3 | Mid-2025 weekday trips and vehicle-kilometers. Annualization, trip length, and energy intensity remain study assumptions. |
| Electricity generation | [SENELEC production statistics](https://www.senelec.sn/nos-metiers/production/) | Thermal, hydro, solar, and wind totals for 2025. Regional and thermal fuel allocations are estimated. |
| Industry comparator | [IEA Senegal country profile](https://iea.blob.core.windows.net/assets/f9450799-68eb-4b17-b49d-59f9d59feaf1/CountryProfileSenegal.pdf), p. 1 | A separate comparison with rounded shares and potentially different boundaries; no adjustment forces agreement. |
| Long-term framing | [Senegal 2050](https://formation.gouv.sn/wp-content/uploads/2024/11/Vision-Se%CC%81ne%CC%81gal-2050.pdf), p. 5, and [SND 2025–2029](https://www.economie.gouv.sn/sites/default/files/2025-04/snd.pdf), p. 115 | Economy-wide growth motivates, but does not directly measure or officially forecast, the assumed industrial heat-demand trajectory. |

Additional contextual references, including partial regional fleet data, plant locations, and project descriptions, are identified in `reference_links.csv` and the workbook's `References` and `E_References` sheets. A source URL does not imply that its full publication is included in the archive.

## Origin of the archived files

| Archive member | Immediate origin and use | Verification and remaining limit |
|---|---|---|
| `TSDK_Senegal.xlsx` | Transport Starter Data Kit; historical service references. | Checksum matches `Originaux`. The registered public source is Zenodo record 10411135; its current remote file was not re-downloaded in this audit. |
| `Senegal.pdf` | Accompanying paper, *Transport Starter Data Kit: Historical socio-transport data for Senegal*, by Naomi Tan and co-authors. | Title and authors identified from the archived PDF; checksum verified. |
| `ANSD_Projections_demographiques_2023_2073.pdf` | ANSD demographic projections used for population proxies. | Document identity inspected and checksum verified. |
| `bilan_energetique_fourni_historique.xlsx` | Supplied historical energy-balance workbook, used for industrial electricity allocation by branch and comparisons. | Byte-identical to the local historical file `inputs/v1/calibration/industry/sources/Modèle BILAN_ENERGETIQUE 2022 .xlsx`. Its institutional provenance remains unauthenticated; it is not substituted for the AFREC national anchor. |
| `profils_electricite_reference.xlsx` | Selected cells from the historical `Run_folder/Inputdata/Hourly_Data_Senegal_v4.xlsx`. | All four archived sheets match the first 8,760 rows and eight archived columns of v4 (numeric dtype differences ignored). This establishes extraction lineage, not original meteorological provenance or validation of each hour of 2025. |
| `calage_BAU_2025_capacity.csv` | Archived `Results_BAU/244/output_capacity_Senegal_BAU_BAU_inv_run.csv`. | Frozen calibration output, not the current file at that path. Used for equivalent initial stocks. |
| `calage_BAU_2025_annual_production.csv` | Archived `Results_BAU/244/output_annual_production_Senegal_BAU_BAU_inv_run.csv`. | Frozen calibration output used for target/consumption checks, not an independent statistical observation. |
| `calage_BAU_2025_run.log` | Archived `Results_BAU/244/Run_122_2026-11-03.log`. | Contains a transition from suboptimal termination to an optimal status after crossover. |
| `calage_BAU_2025_input.xlsx` | Archived `Inputdata/input_senegal_base_year_2025_BAU.xlsx`. | Input snapshot associated with the calibration, distinct from the current scenario input. |

Paths beginning with `Inputdata/` or `Results_BAU/` in the workbook registers are relative to the historical `Run_folder`. They are provenance identifiers, not runtime dependencies. The calibration notebooks read the bundled archive.

## What was confirmed in Run_folder

The three historical `v3_up` scenario workbooks match the SHA-256 values recorded in `Provenance_modele`. The four records in `E_Provenance` also match: the historical BAU workbook, hourly v4 workbook, and the referenced model equation and bounds files. In addition, three original industry transcription CSVs were found under the local historical `inputs/v1/calibration/industry/sources/` directory and match their recorded hashes: AFREC industry, ANSD manufacturing activity, and the IEA comparator.

The four **current** files at the paths recorded in `C_Run_calage` have different checksums from the archived copies. Consequently, the verified archive is the reproducible calibration snapshot. Replacing it with the current contents of `Run_folder` would change the evidence. All nine archive members match the checksums recorded in the source workbook.

The calibration register records a 2025 base year and a sampling step of **122**, despite the historical results directory being named `244`. The archived run predates later TER intensity and initial-stock corrections, as explained in the sector notebooks. Exact reproduction of imposed targets checks calibration implementation; it is not independent validation of the final model.

## Reproduce the integrity check

From the project root:

```bash
python scripts/calibration/sources/verify_sources.py
```

This standard-library check verifies the frozen source files and all nine archive members against `provenance.json`. It does not require `Run_folder`, the historical `inputs/v1` directory, or internet access. The dated historical comparisons remain available in `provenance.json`; their `match` or `changed` status refers to the audit date, not to every future version of those external files.
