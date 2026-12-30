# Plant Available Water Tracker
Current plant available water tracker for CA using the SCAN & SNOTEL sensor network and the Soil Survey Geographic Database from the Natural Resources Conservation Service at the USDA.

## To Setup
### SSURGO Dataset
Download the SSURGO CA database (SSURGO_CA) from the USDA portal here:
https://www.nrcs.usda.gov/resources/data-and-reports/ssurgo-portal#geoPackage

Move the file to the ./data folder and unzip.

A direct link to the current version of the dataset is here:
https://nrcs.app.box.com/s/w0gtf7ooxqfcd0cgfht5zprcmc8qvu0i/file/2512116805955

### Running the App
From the project root, run

```bash
docker compose up --build -d
```

## Services
### Dagster
There is one dagster job, sms_sensors_job, that is set to run 15 minutes past every hour. This job queries the AWDB API and updates the PostGIS tables for tracking stations and which soil polygons these stations are located in. It also inserts soil moisture values to the InfluxDB. Dagster exposes a webserver UI on the port 3001.

### Influx
Influx stores the time series values for the SMS sensors in the SCAN & SNOTEL networks in California inserted by the Dagster sms_sensors_job. Influx also exposes a UI to view and query the data in a dashboard. This UI is exposed on the port 3002.

### API
A FastAPI-based API is exposed on the server service. The API serves to query the sensors data and retrieve plant available water data at the tracked California stations. The API is exposed on the port 3003.

## Using the API
There are three routes in the API.
### 1. GET /stations

Returns station information and the most recent data for all tracked stations within a bounding box. Defaults to the bbox in California.

| Query param | Type  | Default     |
|-------------|-------|-------------|
| `min_lon`   | float | -124.409591 |
| `min_lat`   | float | 32.534156   |
| `max_lon`   | float | -114.131211 |
| `max_lat`   | float | 42.009518   |

**Sample request**

```
GET http://localhost:3003/stations
```

**Sample response**

```json
[
  {
    "triplet": "2237:CA:SCAN",
    "external_station_id": "2237",
    "state": "CA",
    "network_code": "SCAN",
    "name": "Alabama Hills",
    "lon": -118.13562,
    "lat": 36.56295,
    "last_reading_at": "2026-12-29T19:00:00+00:00",
    "last_sms": 6.625,
    "paw_pct": 78.67702329076111
  }
]
```
### 2. GET /stations/{triplet}

Returns the most recent values for one station.

| Path param | Type   | Description                                       |
|------------|--------|---------------------------------------------------|
| `triplet`  | string | `id:state:network`, for example `2237:CA:SCAN`    |

**Sample request**

```
http://localhost:3003/stations/2237:CA:SCAN
```

**Sample response**

```json
{
    "name": "Alabama Hills",
    "last_reading_at": "2026-12-29T19:00:00+00:00",
    "last_sms": 6.625,
    "paw_pct": 78.67702329076111
}
```

### 3. GET /stations/{triplet}/history

Returns hourly readings for one station over a date range of up to 7 days.

| Param        | In    | Type   | Description                     |
|--------------|-------|--------|---------------------------------|
| `triplet`    | path  | string | `id:state:network`              |
| `begin_date` | query | date   | Required, `YYYY-MM-DD`          |
| `end_date`   | query | date   | Required, `YYYY-MM-DD`, inclusive |

**Sample request**

```
GET http://localhost:3003/stations/2237:CA:SCAN/history?begin_date=2026-12-24&end_date=2026-12-30
```

**Sample response**

```json
[
    {
        "time": "2026-12-28T00:00:00+00:00",
        "paw_pct": 87.04802137439953,
        "sms_by_depth": {
            "2": 4.7,
            "20": 6.8,
            "8": 11.9,
            "4": 4.5
        }
    }
]
```

### Further Work
1. Record modified sensor values and track quality control status updates using the qc flag.
2. Seeding Influx with sensors data.
3. Initializing the last recorded values in the stations database to the most recent value of the seed data
4. Develop frontend map that shows real-time plant water values at sensor locations that updates with new sms values.
5. Store versioned values when revisions occur instead of overwriting in influx.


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
