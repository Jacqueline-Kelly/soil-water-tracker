import os
import psycopg
from psycopg.rows import dict_row

def get_conn():
  return psycopg.connect(
    host=os.getenv("SOIL_DB_HOST"),
    dbname=os.getenv("SOIL_DB_NAME"),
    user=os.getenv("SOIL_DB_USER"),
    password=os.getenv("SOIL_DB_PASSWORD"),
    port=5432,
    row_factory=dict_row,
  )
def create_tables(conn):
  with conn.cursor() as cur:
    print("Creating tables...")

    cur.execute("""
      CREATE TABLE IF NOT EXISTS soil_polygons (
        id                SERIAL PRIMARY KEY,
        geometry          GEOMETRY(MultiPolygon, 4326),
        name              TEXT[],
        paw_pct           FLOAT,
        pwp_pct           FLOAT,
        depth_in          FLOAT
      )
    """)
    cur.execute("""
      CREATE INDEX IF NOT EXISTS soil_polygons_geom
        ON soil_polygons USING gist (geometry);
    """)

    cur.execute("""
      CREATE TABLE IF NOT EXISTS stations (
        id                        SERIAL PRIMARY KEY,
        triplet                   VARCHAR(32) NOT NULL UNIQUE,
        external_station_id       VARCHAR(32),
        name                      VARCHAR(256),
        elevation_ft              FLOAT,
        geometry                  GEOMETRY(Point, 4326),
        probe_depths              INTEGER[],
        last_sms                  FLOAT,
        last_reading_at           TIMESTAMPTZ
      );
    """)

    cur.execute("""
      CREATE TABLE IF NOT EXISTS station_soil (
        station_id                INTEGER PRIMARY KEY REFERENCES stations,
        soil_polygon_id           INTEGER NOT NULL REFERENCES soil_polygons
      );
    """)

if __name__ == "__main__":
  print("\nStarting database initialization...\n")

  with get_conn() as conn:
    create_tables(conn)

  print("\nDatabase initialization complete\n")