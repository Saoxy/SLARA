"""Download the exact public FEMA NRI Florida snapshot used in this study."""
from pathlib import Path
import requests,json,hashlib
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'data/raw';OUT.mkdir(parents=True,exist_ok=True)
BASE='https://services.arcgis.com/XG15cJAlne2vxtgt/arcgis/rest/services/National_Risk_Index_Counties/FeatureServer/0'
params={'where':"STATEABBRV='FL'",'outFields':'*','returnGeometry':'true','outSR':4326,
        'f':'geojson','resultRecordCount':1000}
r=requests.get(BASE+'/query',params=params,timeout=180);r.raise_for_status();data=r.json()
assert len(data['features'])==67
assert all(f['properties']['NRI_VER']=='December 2025' for f in data['features'])
path=OUT/'fema_nri_florida.geojson';path.write_text(json.dumps(data))
meta=requests.get(BASE,params={'f':'json'},timeout=60).json()
(OUT/'fema_nri_service_metadata.json').write_text(json.dumps(meta,indent=2))
sha=hashlib.sha256(path.read_bytes()).hexdigest()
(OUT/'SHA256SUMS.txt').write_text(f'{sha}  fema_nri_florida.geojson\n')
print('Downloaded 67 Florida counties; SHA256:',sha)
