"""
Load the CA SSURGO dataset and compute plant available water and permanent wilting point for each soil geometry
along the profiles from 0 - 20 inches depth.
(SMS − pwp) / paw x 100
"""

import os
import psycopg
import geopandas as gpd

from dotenv import load_dotenv

load_dotenv()

GDB_PATH = os.getenv("SOIL_GDB") or "./data/gSSURGO_CA.gdb"

CHUNK = 50_000
SOIL_DEPTH_CM = 20 * 2.54
CM_TO_INCHES = 1 / 2.54

def build_soil_values() -> gpd.GeoDataFrame:
  """
  Creates a weighted average of each map units plant available water (PAW) and permanent wilting point (PWP)
  for the top 20 inches of the soil profile across the units' components.
  """
  components = gpd.read_file(GDB_PATH, layer="component", columns=["mukey", "cokey", "comppct_r", "compname"])
  horizons = gpd.read_file(GDB_PATH, layer="chorizon", columns=["cokey", "hzdept_r", "hzdepb_r", "wfifteenbar_r", "awc_r"])

  # calculate the portion of each horizon that is within the top 20 inches of the soil profile
  horizons["depth_cm"] = horizons["hzdepb_r"].clip(upper=SOIL_DEPTH_CM) - horizons["hzdept_r"]
  # awc is estimate of available water content
  # wfifteenbar is permanent wilting point
  horizons = horizons[horizons["depth_cm"] > 0].dropna(subset=["awc_r", "wfifteenbar_r"])

  horizons["awc_"] = horizons["awc_r"] * horizons["depth_cm"]
  horizons["pwp_"] = horizons["wfifteenbar_r"] * horizons["depth_cm"]

  hc_subset = horizons.groupby("cokey")[["awc_", "pwp_", "depth_cm"]].sum()
  hc_subset["paw"] = hc_subset["awc_"] / hc_subset["depth_cm"]
  hc_subset["pwp"] = hc_subset["pwp_"] / hc_subset["depth_cm"]

  # weighted average for each map unit of its components paw & pwp
  comp_horizons = components.merge(hc_subset[["paw", "pwp", "depth_cm"]], on="cokey").dropna(subset=["comppct_r"])
  comp_horizons = comp_horizons.sort_values("comppct_r", ascending=False)

  comp_horizons["paw_"] = comp_horizons["paw"] * comp_horizons["comppct_r"] * 100
  comp_horizons["pwp_"] = comp_horizons["pwp"] * comp_horizons["comppct_r"]
  comp_horizons["depth_"] = comp_horizons["depth_cm"] * comp_horizons["comppct_r"]

  mu_comps = comp_horizons.groupby("mukey").agg({ "compname": list, "paw_": "sum", "pwp_": "sum", "depth_": "sum", "comppct_r": "sum" })
  mu_comps["paw_pct"] = mu_comps["paw_"] / mu_comps["comppct_r"]
  mu_comps["pwp_pct"] = mu_comps["pwp_"] / mu_comps["comppct_r"]
  mu_comps["depth_in"] = (mu_comps["depth_"] / mu_comps["comppct_r"]) * CM_TO_INCHES

  return mu_comps.dropna(subset=["paw_pct", "pwp_pct"])

def load_soil(conn: psycopg.Connection):
  info = gpd.read_file_info(GDB_PATH, layer="MUPOLYGON")
  feature_total = info["features"]
  if not feature_total:
    raise Exception("Failed to load GDB")

  soil_gdf = build_soil_values()

  for start in range(0, feature_total, CHUNK):
    polygons = gpd.read_file(GDB_PATH, layer="MUPOLYGON", columns=["MUKEY"], skip_features=start, max_features=CHUNK)
    if polygons.crs is None:
      raise ValueError("No CRS on SSURGO.")
    polygons = polygons.to_crs(epsg=4326).rename(columns={ "MUKEY": "mukey" })

    polygons_soil_gdf = polygons.merge(soil_gdf, on="mukey")
    polygons_soil_gdf["wkt"] = polygons_soil_gdf["geometry"].to_wkt()

    rows = polygons_soil_gdf[["wkt", "compname", "paw_pct", "pwp_pct", "depth_in"]]
    with conn.cursor() as cur:
      with cur.copy("COPY soil_polygons (geometry, name, paw_pct, pwp_pct, depth_in) FROM STDIN") as copy:
        for row in rows.itertuples(index=False):
          copy.write_row(row)
    print(f"polygons: {min(start + CHUNK, feature_total)}/{feature_total}")

def get_conn() -> psycopg.Connection:
  return psycopg.connect(
    host=os.getenv("SOIL_DB_HOST"),
    dbname=os.getenv("SOIL_DB_NAME"),
    user=os.getenv("SOIL_DB_USER"),
    password=os.getenv("SOIL_DB_PASSWORD"),
    port=5432,
  )

if __name__ == "__main__":
  with get_conn() as conn:
    with conn.cursor() as cur:
      cur.execute("SELECT EXISTS (SELECT 1 FROM soil_polygons)")
      exists = cur.fetchone()
      if exists[0]:
        print("Soil already loaded.")
      else:
        load_soil(conn)

# layers = gpd.list_layers(gdb_path)

# # for r, d in layers.iterrows():
# #   print(f"{r}")
# #   print(f"{d}\n")

# # select the layers -> MUpolygon only needs geometry, mukey; component -> mukey, comppct_r, comp_name, cokey
# # join mupolygon to component on mukey, where comppct_r is highest

# import pyogrio; help(pyogrio.read_dataframe)
# chorizon = gpd.read_file(gdb_path, layer="chorizon")
# mapunit = gpd.read_file(gdb_path, layer="mapunit")
# component = gpd.read_file(gdb_path, layer="component")
# MUPOLYGON = gpd.read_file(gdb_path, layer="MUPOLYGON")
# chorizon.to_csv("chorizon.csv", index=False)
# mapunit.to_csv("mapunit.csv", index=False)
# component.to_csv("component.csv", index=False)
# MUPOLYGON.to_csv("MUPOLYGON.csv", index=False)
# for r, d in layers.iterrows():
#   print(f"{r}")
#   print(f"{d}\n")