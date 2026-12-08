# Bundled upstream resources

Senegal workflow integration: **Ahmany Dan-Baibe Sébastien**.

`functions.py`, `geodata/`, `solarpanel/`, and `windturbines/` were copied from the local `GENeSYS_MOD.tools-main/GIS_&_Timeseries_Tool` distribution. The parent distribution's Apache License 2.0 is retained in `LICENSE`. Existing notices and metadata in the resource files are retained.

The copied computational functions are unchanged apart from an attribution docstring. The surrounding notebooks provide project-relative resource paths, a local cache, and the Senegal 2025 workflow. They no longer import files from the original sibling repository. Geographic properties, place names, and upstream resource identifiers are preserved as source data.
