"""Prepare the authentic FEMA National Risk Index Florida county dataset.

The raw GeoJSON is obtained from the public National_Risk_Index_Counties
FeatureServer. No FEMA attribute is altered. Derived planning variables are
clearly labelled as model constructs, not observed emergency demand.
"""
from pathlib import Path
import json
import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/fema_nri_florida.geojson"
OUT = ROOT / "data/processed"
OUT.mkdir(parents=True, exist_ok=True)

gdf = gpd.read_file(RAW)
assert len(gdf) == 67, "Florida must contain 67 county records"
assert gdf["STCOFIPS"].nunique() == 67
assert gdf["NRI_VER"].eq("December 2025").all()

# Equal-area centroids are used only for representative county coordinates.
proj = gdf.to_crs(6933)
centres = proj.geometry.centroid.to_crs(4326)
gdf["longitude"] = centres.x
gdf["latitude"] = centres.y

keep = [
    "STCOFIPS", "COUNTY", "POPULATION", "BUILDVALUE", "AREA", "NRI_VER",
    "RISK_SCORE", "EAL_VALT", "SOVI_SCORE", "RESL_SCORE", "CRF_VALUE",
    "HRCN_EALT", "IFLD_EALT", "TRND_EALT", "WFIR_EALT",
    "HRCN_RISKS", "IFLD_RISKS", "TRND_RISKS", "WFIR_RISKS",
    "longitude", "latitude"
]
df = gdf[keep].copy()
df = df.rename(columns={
    "STCOFIPS":"fips", "COUNTY":"county", "POPULATION":"population",
    "BUILDVALUE":"building_value", "AREA":"area_sq_mi", "NRI_VER":"nri_release",
    "RISK_SCORE":"risk_score", "EAL_VALT":"expected_annual_loss_usd",
    "SOVI_SCORE":"social_vulnerability", "RESL_SCORE":"community_resilience",
    "CRF_VALUE":"community_risk_factor"
})
for c in df.columns:
    if c not in ["fips", "county", "nri_release"]:
        df[c] = pd.to_numeric(df[c], errors="raise").astype(float)

# Geodesic pairwise distance in km.
def haversine_matrix(lon, lat):
    lon = np.radians(np.asarray(lon)); lat = np.radians(np.asarray(lat))
    dlon = lon[:, None] - lon[None, :]
    dlat = lat[:, None] - lat[None, :]
    a = np.sin(dlat/2)**2 + np.cos(lat[:, None])*np.cos(lat[None, :])*np.sin(dlon/2)**2
    return 6371.0088 * 2 * np.arcsin(np.sqrt(np.clip(a, 0, 1)))

dist = haversine_matrix(df.longitude, df.latitude)
np.fill_diagonal(dist, 0.0)

# Derived, dimensionless security-logistics constructs.
eal_pc = df.expected_annual_loss_usd / df.population
loss_scale = np.log1p(eal_pc) / np.median(np.log1p(eal_pc))
vulnerability = (
    1.0 + 0.30 * df.social_vulnerability / 100
    + 0.20 * (1 - df.community_resilience / 100)
    + 0.15 * np.clip(loss_scale - 1, -0.5, 1.5)
)
df["loss_per_capita_usd"] = eal_pc
df["risk_demand_multiplier"] = vulnerability
# One planning demand unit represents 1,000 risk-adjusted residents.
df["planning_demand"] = df.population / 1000 * vulnerability
D = df.planning_demand.to_numpy()
total_demand = D.sum()
size_factor = (df.population / df.population.median()) ** 0.20
size_factor = size_factor / size_factor.mean()
# Scenario parameter: nominal relief capacity; it is not an observed stockpile.
df["planning_capacity"] = 1.10 * total_demand / 7 * size_factor

# Deterministic planning cost units, derived from log building exposure.
log_build = np.log(df.building_value)
df["planning_fixed_cost"] = 1 + 0.20 * (log_build-log_build.mean())/log_build.std()

# Preserve the input geometries separately for maps.
gdf[["STCOFIPS", "geometry"]].to_file(OUT/"florida_county_boundaries.geojson", driver="GeoJSON")
df.to_csv(OUT/"florida_planning_counties.csv", index=False)
pd.DataFrame(dist, index=df.fips, columns=df.fips).to_csv(OUT/"county_distance_km.csv")

summary = {
    "source": "FEMA National Risk Index, National_Risk_Index_Counties FeatureServer, layer NRI_Counties_Prod",
    "service_url": "https://services.arcgis.com/XG15cJAlne2vxtgt/arcgis/rest/services/National_Risk_Index_Counties/FeatureServer/0",
    "release": str(df.nri_release.iloc[0]),
    "counties": int(len(df)),
    "population": int(df.population.sum()),
    "expected_annual_loss_usd": float(df.expected_annual_loss_usd.sum()),
    "distance_definition": "Great-circle distance between equal-area county centroids, EPSG:6933 to EPSG:4326",
    "demand_unit": "1,000 risk-adjusted residents; model construct",
    "capacity_and_cost": "Scenario parameters derived from authentic exposure fields; not observed inventories or costs",
    "risk_multiplier_formula": "1 + 0.30*SOVI/100 + 0.20*(1-RESL/100) + 0.15*clip(log1p(EALpc)/median(log1p(EALpc))-1,-0.5,1.5)"
}
(OUT/"data_provenance.json").write_text(json.dumps(summary, indent=2))

stats = []
for col, label, unit in [
    ("population", "Population", "residents"),
    ("expected_annual_loss_usd", "Expected annual loss", "USD"),
    ("risk_score", "Composite risk score", "0--100"),
    ("social_vulnerability", "Social vulnerability", "0--100"),
    ("community_resilience", "Community resilience", "0--100"),
    ("planning_demand", "Risk-adjusted demand", "planning units")]:
    x=df[col]
    stats.append({"field":label,"unit":unit,"mean":x.mean(),"std":x.std(),"min":x.min(),"median":x.median(),"max":x.max()})
pd.DataFrame(stats).to_csv(OUT/"descriptive_statistics.csv",index=False)
print(json.dumps(summary,indent=2))
