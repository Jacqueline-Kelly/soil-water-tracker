Current plant available tracker for CA using the SCAN sensor network and the Soil Survey Geographic Database from the Natural Resources Conservation Service at the USDA.

Download the database from the USDA portal here: https://www.nrcs.usda.gov/resources/data-and-reports/ssurgo-portal#geoPackage

### Further Tasks
1. Record modified sensor values and track quality control using the qc flag.

# References
## Science & Data
1. https://agwater.extension.wisc.edu/articles/diving-deep-into-plant-available-water/
2. Soil Survey Staff, Natural Resources Conservation Service, United States Department of Agriculture. Web Soil Survey. Available online at https://websoilsurvey.nrcs.usda.gov/. Accessed 12/26/2026
https://www.nrcs.usda.gov/resources/data-and-reports/soil-survey-geographic-database-ssurgo
3. https://www.nrcs.usda.gov/sites/default/files/2023-03/AWDB%20Web%20Service%20User%20Guide.pdf
4. https://wcc.sc.egov.usda.gov/awdbRestApi/swagger-ui/index.html#/Data/getData
5. https://sdmdataaccess.nrcs.usda.gov/documents/TableColumnDescriptionsReport.pdf
6. https://casoilresource.lawr.ucdavis.edu/software/postgis-spatially-enabled-relational-database-sytem/analysis-ssurgo-data-postgis-overview/profile-water-storage-calculated-ssurgo
7. https://www.nrcs.usda.gov/state-offices/montana/montana-snow-survey/frequently-asked-snow-survey-questions-montana

## Dagster
1. https://dagster.io/docs/deployment/oss/deployment-options/docker
2. https://dagster.io/docs/guides/build/projects/workspaces/workspace-yaml
3. https://dagster.io/docs/deployment/oss/dagster-yaml
4. https://dagster.io/docs/guides/operate/managing-concurrency
5. https://github.com/CHART-Scope/CHART/pull/241

## PostGIS
1. https://www.postgresql.org/docs/current/sql-alterdefaultprivileges.html
2. https://www.psycopg.org/psycopg3/docs/basic/params.html

## Analysis
1. https://geopandas.org/en/stable/docs/reference/api/geopandas.list_layers.html#geopandas.list_layers
2. https://www.psycopg.org/psycopg3/docs/basic/copy.html