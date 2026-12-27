import geopandas as gpd

gdb_path = "./data/gSSURGO_CA.gdb"

layers = gpd.list_layers(gdb_path)

for r, d in layers.iterrows():
  print(f"{r}")
  print(f"{d}\n")


chorizon =