"""Spatial footprint denominator for exploratory rain cues; every valid MRMS cell in the extracted 1.2 x 1.2 degree study box (not verified negatives)."""
from pathlib import Path
import json, numpy as np
P=Path(__file__).resolve().parent
z=np.load(P/'rain/derived/rainfall-native-crops.npz'); result={}
for cutoff in ['17:24','18:21','18:25']:
 product='RadarOnly_QPE_15M'; valid=z[product+'_valid']; posted=z[product+'_archive']; t='2026-12-04T'+cutoff+':00Z'
 keep=(posted!='')&(posted<=t)&(valid<=t);k=z[product][keep]; mask=np.all(np.isfinite(k),axis=0)
 assert mask.sum()>0
 result[cutoff]={'latest_valid':str(valid[keep][-1]),'latest_posted':str(posted[keep][-1]),'valid_cells':int(mask.sum()),'grid_cell_footprint_not_area_weighted':{}}
 for inch in [.25,.5]:
  exceed=k>=inch*25.4
  result[cutoff]['grid_cell_footprint_not_area_weighted'][str(inch)+' in / 15 min']={'ever_since_16Z':int((np.any(exceed,axis=0)&mask).sum()),'current':int((exceed[-1]&mask).sum())}
(P/'rain-footprint.json').write_text(json.dumps(result,indent=2)+'\n')
