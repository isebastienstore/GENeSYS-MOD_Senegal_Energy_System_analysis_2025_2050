# Senegal Energy System Analysis, 2025–2050

Data, calibration workflows, hourly profile preparation, and analysis notebooks for **Integrated Multi-Sector Energy Transition Pathways for Senegal by 2050**.

The study uses GENeSYS-MOD to examine electricity, industrial heat, and transport across seven modeling regions. Three pathways share the same energy service demands and combine different technology and climate commitments.

| Pathway | Description |
| --- | --- |
| BAU | Business-as-Usual |
| ID | Intermediate Decarbonization |
| NZ | Net Zero, defined as zero direct CO₂ emissions in the modeled sectors in 2050 |

**Author and workflow maintainer:** Ahmany Dan-Baibe Sébastien.

## Repository contents

| Directory | Contents |
| --- | --- |
| [analysis/](analysis/) | Analysis notebooks and their Python dependencies |
| [inputs/v2/](inputs/v2/) | Three scenario workbooks with base year 2025 and the v5 hourly workbook |
| [outputs/](outputs/) | Model exports and solver logs for BAU, ID, and NZ |
| [scripts/calibration/](scripts/calibration/) | Electricity, industry, and transport calibration notebooks, sources, and parameter exports |
| [scripts/hourly/](scripts/hourly/) | ERA5 download and processing notebooks, bundled dependencies, and reference data |

The planning horizon covers 2025, 2030, 2035, 2040, 2045, and 2050. The current model exports use 120 time slices per year, sampled every 73 hours.

## Analyze the existing results

Use Python 3.10 or later. From a terminal:

```bash
git clone https://github.com/isebastienstore/GENeSYS-MOD_Senegal_Energy_System_analysis_2025_2050.git
cd GENeSYS-MOD_Senegal_Energy_System_analysis_2025_2050
python -m venv .venv
source .venv/bin/activate
python -m pip install -r analysis/requirements.txt -r scripts/requirements.txt
```

Start with either of the main notebooks:

- [English analysis notebook](analysis/analyse_senegal_en.ipynb)
- [French analysis notebook](analysis/analyse_senegal.ipynb)
- [Additional descriptive analysis](analysis/analyse_descriptive_scenarios.ipynb), in French

Open the notebooks in a Jupyter-compatible editor and run cells in order. To execute a main analysis notebook from the command line and save its outputs:

```bash
python analysis/execute_notebook.py analyse_senegal_en.ipynb
```

Execution saves tables and figures in the notebook and can generate local analysis files. It reads the scenario inputs and existing model outputs. Paths are resolved relative to the project.

## Base-year calibration

The three sector notebooks document the reconstruction of energy references, regional allocation, and model parameters for 2025. Follow the [calibration guide](scripts/calibration/README.md) for assumptions and exports, and the [source documentation](scripts/calibration/sources/README.md) for publication references, archived evidence, and checksums.

For example:

```bash
python scripts/calibration/sources/verify_sources.py
python scripts/run_notebook.py scripts/calibration/electricity/calibrate_electricity_2025.ipynb
```

Calibration notebooks write sector-specific workbooks under their own `exports/` directories. Scenario workbook assembly is a separate step.

## ERA5 hourly profiles

The [download notebook](scripts/hourly/download_hourly_2025.ipynb) obtains weather data or reuses a local cache, then calculates renewable availability profiles. The [processing notebook](scripts/hourly/process_hourly_2025.ipynb) aggregates regional data and regenerates `inputs/v2/Hourly_Data_Senegal_v5.xlsx`.

To process the bundled regional CSV files:

```bash
python scripts/run_notebook.py scripts/hourly/process_hourly_2025.ipynb
```

Weather downloading and profile recalculation additionally require the packages listed in [scripts/hourly/requirements.txt](scripts/hourly/requirements.txt), an appropriate geospatial environment, and Copernicus CDS credentials configured on your machine. The weather cache is excluded from Git. See the [workflow guide](scripts/README.md) and the [upstream dependency notice](scripts/hourly/resources/NOTICE.md).

## Model and data release

The optimization model is available from the [GENeSYS-MOD Senegal case-study repository](https://github.com/jonathanhanto/OM4A_GENeSYS_MOD_Training/tree/T_5_2_Senegal_Case_Study). This repository provides the associated data preparation and analysis workflows. Running an optimization requires the model environment and solver configuration.

The published dataset for the revised 2025–2050 configuration is available on [Zenodo, DOI 10.5281/zenodo.24978797](https://doi.org/10.5281/zenodo.24978797). It contains the scenario inputs, hourly data, and result archive. Please cite that release when using the dataset and record the repository commit used for analysis.

## Interpretation conventions

- Electricity generation shares exclude storage discharge to avoid double counting.
- Passenger and freight services retain their respective units and are analyzed separately.
- Battery power in GW is distinct from energy capacity in GWh and annual discharge in PJ.
- Emissions refer to direct CO₂ from the modeled energy activities. The accounting boundary excludes a full life-cycle footprint.
- Scenario comparisons describe configurations under different commitments. The notebooks compare realized activities with prescribed minima to support interpretation.

## License and attribution

The root [LICENSE](LICENSE) specifies CC0 1.0. Third-party components and source publications retain their own licenses and attribution. In particular, the bundled GIS and time-series resources include an [Apache-2.0 license](scripts/hourly/resources/LICENSE) and a [provenance notice](scripts/hourly/resources/NOTICE.md).
