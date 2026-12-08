# Base-year calibration: 2025

Author: **Ahmany Dan-Baibe Sébastien**

| Sector | Notebook | Regenerated export |
|---|---|---|
| Electricity | [Notebook](electricity/calibrate_electricity_2025.ipynb) | [Parameters](electricity/exports/electricity_parameters_2025.xlsx) |
| Industry | [Notebook](industry/calibrate_industry_2025.ipynb) | [Parameters](industry/exports/industry_parameters_2025.xlsx) |
| Transport | [Notebook](transport/calibrate_transport_2025.ipynb) | [Parameters](transport/exports/transport_parameters_2025.xlsx) |

All three notebooks use [source_data.xlsx](sources/source_data.xlsx) and [original_sources.zip](sources/original_sources.zip). Their calculations require no external scenario-input workbook. Original source schemas and archived filenames are retained verbatim for provenance. The archived calibration run predates some later input corrections; each notebook states the relevant comparison limits.

The model horizon is 2025–2050. Useful industrial services grow at an assumed 6.5% annually, passenger services at 5.5%, and freight at 5%. These are scenario assumptions, not independent observed forecasts. Regional industrial allocations evolve according to the documented assumptions. Transport services are not energy production or vehicle counts.

Initial industry and transport stocks are equivalent capacities from the archived calibration run, filtered to positive-service pairs and increased by 10%. The retained fraction is 100/90/60/30/0% at 0/25/50/75/100% of technical lifetime, with interpolation. This is a retirement assumption, not an observed stock-age inventory.

Electricity targets use SENELEC's national generation categories. Regional allocations and the thermal fuel split are estimated. Hydropower is represented by 200 MW Large plus 200 MW Small in MTKK. Equivalent-capacity checks are diagnostics, not new physical plant inventories. Archived generation reproduction checks implementation of imposed targets, not independent validation of all regional allocations, losses, or consumption. The archived calibration uses a time-sampling step of 122 despite a historical archive folder named `244`.

Scenario assembly and model execution are outside this folder's scope. No scenario input is rebuilt merely by running these notebooks. The detailed notebooks retain the equations, source links, assumptions, uncertainty statements, and exported parameter checks.

Detailed source origins, publication links, archive inventory, and historical Run_folder checks are documented in [sources/README.md](sources/README.md).
