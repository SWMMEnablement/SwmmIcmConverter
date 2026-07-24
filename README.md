SWMM to ICM Converter

SWMM to ICM Converter is a Streamlit tool that reads EPA SWMM5 binary output files (.out) and exports the time series as ICM InfoWorks-compatible CSV files. It automatically discovers the nodes and links in an uploaded file, and supports single-element, batch, and multi-variable extraction modes.

Before export, users can filter to a specific time window, resample to intervals from 5 minutes to 1 day using mean, max, min, or sum aggregation, and convert between CFS and CMS or feet and meters, producing output aligned with ICM flow-survey import conventions.

Released under the MIT License (see LICENSE).
