"""Native MRMS desk masks. Requires NumPy only. Arrays are row=north->south, col=west->east."""
from pathlib import Path
from datetime import datetime, timezone
import numpy as np

ROOT=Path(__file__).resolve().parent
W,E,S,N=-90.59,-90.07,38.40,38.90
NC,NR=52,50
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
        assert np.all(np.diff(self.valid)==900) and self.mm.shape==(31,NR,NC) and np.all(self.archive>=self.valid)
    def at(self,t):
        t=sec(t);latest=np.flatnonzero((self.archive<=t)&(self.valid<=t))
        keys=('latest','age30','age60')
        zeros=np.zeros((len(self.lat),len(self.lon)),dtype=bool)
        if not len(latest):return {k:zeros.copy() for k in keys},zeros,None
        i=latest[-1];age=t-self.valid[i];out={};valids=[]
        for k,lim in zip(keys,(None,30,60)):
            ix=np.array([i]) if lim is None else np.where((self.valid>=t-60*lim)&(self.valid<=t)&(self.archive<=t))[0]
            a=self.mm[ix];ok=np.isfinite(a).all(axis=0) if len(ix) else zeros.copy()
            if age>22*60 or (len(ix)>1 and np.any(np.diff(ix)>1)):ok[:]=False
            out[k]=np.any(a>=6.35,axis=0)&ok;valids.append(ok)
        return out,np.logical_and.reduce(valids),str(self.valid_utc[i])
