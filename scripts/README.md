# Senegal calibration and hourly-data workflows

Author: **Ahmany Dan-Baibe Sébastien**

These workflows are maintained in English and use paths relative to the project. They can be launched from the project root or the notebook's own directory. No sibling GENeSYS-MOD tools repository is required.

## Layout

- `calibration/electricity/calibrate_electricity_2025.ipynb`: electricity calibration.
- `calibration/industry/calibrate_industry_2025.ipynb`: industrial calibration and demand projections.
- `calibration/transport/calibrate_transport_2025.ipynb`: transport calibration and demand projections.
- `calibration/sources/`: unchanged source workbook and archive, shared by all sectors.
- `hourly/download_hourly_2025.ipynb`: ERA5 download or cache reuse, followed by renewable profile calculation.
- `hourly/process_hourly_2025.ipynb`: regional aggregation and generation of `inputs/v2/Hourly_Data_Senegal_v5.xlsx`.
- `hourly/resources/`: bundled upstream functions, geographical data, solar-panel and turbine definitions, and upstream license.
- `hourly/data/`: reference v4 workbook, regional geometry, and validated 2025 CSVs.
- `hourly/cache/`: local ERA5 cache; regenerable and excluded from Git.
- `run_notebook.py`: optional sequential runner that saves notebook outputs.

## Execution

Install `scripts/requirements.txt` for calibration and processing. Downloading/recalculating weather profiles additionally requires `scripts/hourly/requirements.txt` and configured Copernicus CDS credentials. Credentials remain outside the repository. The copied local ERA5 cache avoids a new download; on another machine, the download notebook can recreate it. The bundled CSVs allow processing without downloading ERA5.

From the project root, using the appropriate Python environment:

```bash
python scripts/run_notebook.py scripts/calibration/electricity/calibrate_electricity_2025.ipynb
python scripts/run_notebook.py scripts/calibration/industry/calibrate_industry_2025.ipynb
python scripts/run_notebook.py scripts/calibration/transport/calibrate_transport_2025.ipynb
python scripts/run_notebook.py scripts/hourly/download_hourly_2025.ipynb
python scripts/run_notebook.py scripts/hourly/process_hourly_2025.ipynb
```

Calibration notebooks write only their sector's `exports/` workbook; they do not assemble or overwrite scenario inputs. The processing notebook regenerates the v5 hourly workbook in `inputs/v2`. Its optional additional-copy list is empty by default and accepts only project-relative destinations.

## Sources, language, and authorship

Source workbooks and archives are preserved byte-for-byte. Original worksheet names, field values, publication titles, geographical names, and archived document identifiers are retained where required to read and trace the data; these may be in French. English narrative does not reclassify reconstructed estimates as observations.

The notebooks and project scripts carry the author's signature. Third-party functions retain their upstream attribution and Apache-2.0 license; the signature identifies Senegal workflow integration rather than authorship of upstream code. See `hourly/resources/NOTICE.md`. The root repository license does not replace licenses retained with third-party components.

`reference_hashes.json` records the scenario and hourly input checksums at reorganization. It is a preservation record, not an instruction to force future regenerated data to match an older version.
