"""Retrospective screening only: train in one metro, test in the other, then reverse."""
import csv
from pathlib import Path
import numpy as np
from scipy.stats import spearmanr
HERE=Path(__file__).resolve().parent


def xy(records, columns):
    a=np.array([[float(r[k]) for k in columns] for r in records])
    a[:,:2]=np.log1p(a[:,:2])
    return a,np.log1p([max(0,float(r['peak'])) for r in records])


def compare(train,test,cols):
    x,y=xy(train,cols)
    q,z=xy(test,cols)
    mean=x.mean(axis=0)
    sd=x.std(axis=0)
    assert np.all(sd>0)
    x=(x-mean)/sd
    q=(q-mean)/sd
    w=np.linalg.solve(x.T@x+5*np.eye(x.shape[1]),x.T@(y-y.mean()))
    return np.maximum(0,y.mean()+q@w), z


def main():
    with (HERE/'cases.csv').open() as f:
        rows=[r for r in csv.DictReader(f) if r['peak']!='']
    assert len(rows)==111
    summary=[]
    for mode in ('eligible','no_estimated_or_edge'):
        cohort=[r for r in rows if mode=='eligible' or (r['estimated']=='0' and r['edge']=='0')]
        for city in ('clt','stl'):
            train=[r for r in cohort if r['city']!=city]
            test=[r for r in cohort if r['city']==city]
            assert not ({r['site'] for r in test}&{r['site'] for r in train})
            keys=np.array([r['shift'] for r in test])
            cols=['radar_in','burst_in','sat_pct','imperv_pct','slope_pct']
            for n in [2,4,5]:
                pred,y=compare(train,test,cols[:n])
                loss=np.abs(pred-y)
                by_shift=[]
                for key in sorted(set(keys)):
                    sel=keys==key
                    assert sel.sum()>=3
                    rank=spearmanr(pred[sel],y[sel]).statistic
                    by_shift.append(dict(subset=mode,held_out=city,fields=n,shift=key,n_train=len(train),
                        n_test=int(sel.sum()),mae_log1p=round(float(loss[sel].mean()),5),
                        rank=round(float(rank),4)))
                agg=dict(subset=mode,held_out=city,fields=n,shift='ALL',n_train=len(train),
                         n_test=len(test),mae_log1p=round(float(loss.mean()),5),
                         rank=round(float(np.median([r['rank'] for r in by_shift])),4))
                summary.extend([*by_shift,agg])
                print(mode,city,n,len(test),agg['mae_log1p'],agg['rank'])
    with (HERE/'transfer.csv').open('w') as f:
        writer=csv.DictWriter(f,fieldnames=summary[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(summary)


if __name__=='__main__':
    main()
