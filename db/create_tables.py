import os
import psycopg

def get_conn():
  return psycopg.connect(
    host=os.getenv("SOIL_DB_HOST"),
    dbname=os.getenv("SOIL_DB_NAME"),
    user=os.getenv("SOIL_DB_USER"),
    password=os.getenv("SOIL_DB_PASSWORD"),
    port=5432
  )


def create_tables(conn):
  with conn.cursor() as cur:
    print("Creating tables...")

    cur.execute("""
      CREATE TABLE IF NOT EXISTS soil_polygons (
        id                SERIAL PRIMARY KEY,
        geometry          GEOMETRY(MultiPolygon, 4326),
        name              TEXT[],
        awc_pct           FLOAT,
        pwp_pct           FLOAT,
        depth_in          FLOAT
      )
    """)

    cur.execute("""
      CREATE TABLE IF NOT EXISTS sensor_networks (
        name              VARCHAR(32) PRIMARY KEY
      )
    """)

    cur.execute("""
      INSERT INTO sensor_networks (name) VALUES ('SCAN'), ('SNTL')
      ON CONFLICT DO NOTHING
    """)

    cur.execute("""
      CREATE INDEX IF NOT EXISTS soil_polygons_geom
        ON soil_polygons USING gist (geometry);
    """)

    cur.execute("""
      CREATE TABLE IF NOT EXISTS stations (
        id                        SERIAL PRIMARY KEY,
        state                     VARCHAR(2) NOT NULL DEFAULT 'CA',
        external_station_id       VARCHAR(32) NOT NULL,
        network_code              VARCHAR(32) NOT NULL REFERENCES sensor_networks(name),
        name                      VARCHAR(256),
        elevation_ft              FLOAT,
        geometry                  GEOMETRY(Point, 4326),
        probe_depths              INTEGER[],
        last_sms                  FLOAT,
        last_reading_at           TIMESTAMPTZ,
        entry_created_at          TIMESTAMPTZ DEFAULT NOW(),
        CONSTRAINT unique_triplet UNIQUE (state, external_station_id, network_code)
      );
    """)

    cur.execute("""
      CREATE TABLE IF NOT EXISTS station_soil_polygon (
        station_id                INTEGER PRIMARY KEY REFERENCES stations,
        soil_polygon_id           INTEGER NOT NULL REFERENCES soil_polygons
      );
    """)

if __name__ == "__main__":
  print("\nStarting database initialization...\n")

  with get_conn() as conn:
    create_tables(conn)

  print("\nDatabase initialization complete\n")
