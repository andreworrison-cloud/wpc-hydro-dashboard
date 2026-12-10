"""Native MRMS desk masks. Requires NumPy only. Arrays are row=north->south, col=west->east."""
from pathlib import Path
from datetime import datetime, timezone
import numpy as np

ROOT=Path(__file__).resolve().parent
W,E,S,N=-81.15,-80.50,34.90,35.55
NC,NR=65,65
def qualifies_mm(a,threshold):
    # Decimal GRIB values are represented by binary floats. Round only for equal-boundary comparisons, not for sums.
    return np.round(a,5)>=threshold
def sec(t):
    if isinstance(t, (str,np.str_)):
        return datetime.fromisoformat(str(t).replace('Z','+00:00')).timestamp()
    if isinstance(t,datetime):
        if t.tzinfo is None:raise ValueError('UTC timezone required')
        return t.timestamp()
    return float(t)
def iso(t):
    return datetime.fromtimestamp(t,timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')
class Radar:
    """The compact regional crop *is* the fixed metro rectangle and contains every eligible upstream basin."""
    def __init__(self,shift_id,metro=True):
        with np.load(ROOT/'fields'/f'{shift_id}.npz') as z:
            self.mm=z['mm'].astype('f8')
            self.lat,self.lon=z['lat'],z['lon'];self.valid_utc=z['valid_utc'];self.archive_utc=z['archive_utc']
        self.valid=np.array([sec(t) for t in self.valid_utc]);self.archive=np.array([sec(t) if t else np.inf for t in self.archive_utc])
        assert np.all(np.diff(self.valid)==900) and self.mm.shape==(38,NR,NC) and np.all(self.archive>=self.valid)
    def _frame(self,t):
        t=sec(t);c=np.where((self.valid<=t)&(self.archive<=t))[0]
        return int(c[-1]) if len(c) and t-self.valid[c[-1]]<=22*60 else None
    def latest(self,t):
        """Return newest archive-eligible (valid_utc,archive_utc) pair, or (None,None)."""
        i=self._frame(t);return (str(self.valid_utc[i]),str(self.archive_utc[i])) if i is not None else (None,None)
    def depths(self,t):
        """Desk-visible rolling amounts in inches, ending at latest published native quarter-hour (not wall-clock endpoint)."""
        t=sec(t);i=self._frame(t);nan=np.full((NR,NC),np.nan);out={}
        if i is None:return {k:nan.copy() for k in ('latest','h1','h3')},np.isfinite(nan),None
        for k,l in [('latest',1),('h1',4),('h3',12)]:
            # Require precisely l adjacent records and all object receipts by t. np.sum propagates every missing pixel.
            s=i-l+1
            out[k]=np.sum(self.mm[s:i+1],axis=0)/25.4 if s>=0 and np.all(self.archive[s:i+1]<=t) else nan.copy()
        common=np.logical_and.reduce([np.isfinite(a) for a in out.values()]);return out,common,str(self.valid_utc[i])
    def at(self,t):
        t=sec(t);i=self._frame(t);depth,common,v=self.depths(t);zeros=np.zeros((NR,NC),bool)
        if i is None:return {k:zeros.copy() for k in ('latest','age30','age60','h1','h3')},zeros,None
        out={}
        for key,lim in [('age30',30),('age60',60)]:
            ix=np.where((self.valid>=t-lim*60)&(np.arange(len(self.valid))<=i))[0]
            ok=len(ix)>0 and (self.archive[ix]<=t).all()
            good=np.isfinite(self.mm[ix]).all(0) if ok else zeros.copy();common&=good
            out[key]=np.any(qualifies_mm(self.mm[ix],6.35),axis=0)&good if ok else zeros.copy()
        out.update(latest=qualifies_mm(depth['latest']*25.4,6.35),h1=qualifies_mm(depth['h1']*25.4,12.7),h3=qualifies_mm(depth['h3']*25.4,25.4))
        return {k:out[k] for k in ('latest','age30','age60','h1','h3')},common,v
