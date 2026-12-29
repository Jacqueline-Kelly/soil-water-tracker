-- Station & Polygon Links
SELECT sp.id, sp.name, sp.awc_pct, sp.pwp_pct, sp.depth_in, s.state, s.external_station_id, s.network_code, s.name, s.probe_depths
FROM soil_polygons sp
JOIN station_soil_polygon ssp ON sp.id = ssp.soil_polygon_id
JOIN stations s ON s.id = ssp.station_id;