"""Describe how often the basin placed first had the largest measured rise.
Exploratory only. A rank is not an event or a hazard threshold.
"""

from diagnostics import ROOT, csvrows, ranking, table
import numpy as np


def main():
    predictions = csvrows(ROOT / "heldout.csv")
    result = []
    for wet in [False, True]:
        for shift in sorted({r["shift"] for r in predictions}):
            for fields in (2, 4, 5):
                g = [
                    r
                    for r in predictions
                    if r["shift"] == shift
                    and int(r["fields"]) == fields
                    and r["edge"] == "0"
                    and (not wet or float(r["pass2_in"]) >= 0.2)
                ]
                pred = np.array([float(i["pred_log"]) for i in g])
                obs = np.array([float(i["obs_log"]) for i in g])
                rho = ranking(pred, obs)
                rec = dict(
                    shift=shift,
                    wet_only=int(wet),
                    fields=fields,
                    sites=len(g),
                    rho=rho,
                    first_site=None,
                    measured_max_site=None,
                    observed_rank=None,
                    first_match=None,
                    mae=float(abs(pred - obs).mean()) if g else None,
                )
                if rho is not None and (pred == pred.max()).sum() == (obs == obs.max()).sum() == 1:
                    j, k = int(pred.argmax()), int(obs.argmax())
                    rec.update(
                        first_site=g[j]["site"],
                        measured_max_site=g[k]["site"],
                        observed_rank=1 + int((obs > obs[j]).sum()),
                        first_match=int(j == k),
                    )
                result.append(rec)
            assert len(set(i["sites"] for i in result[-3:])) == 1
    table("basin-ranks", result)
    for wet in (0, 1):
        for n in (2, 4, 5):
            r = [
                i
                for i in result
                if i["wet_only"] == wet and i["fields"] == n and i["first_match"] is not None
            ]
            print(
                wet,
                n,
                len(r),
                sum(i["first_match"] for i in r),
                len(set(i["measured_max_site"] for i in r)),
                round(float(np.median([i["rho"] for i in r])), 4),
            )


if __name__ == "__main__":
    main()
