"""Check incomplete evidence, series identity, provisional status and response censoring."""
from verify_oregon import BEGIN,H,iso,SERIES,flow

def samples(site):
    for i in range(-12,49):
        yield {'properties':dict(time=iso(BEGIN+H*i/4),monitoring_location_id='USGS-'+site,
            time_series_id=SERIES[site],parameter_code='00060',statistic_id='00011',
            approval_status='Provisional' if i==48 else 'Approved',unit_of_measure='ft^3/s',
            value=100+max(i,0),qualifier=None)}

def test():
    k=list(SERIES)[0]
    rows=list(samples(k))
    res=flow(rows,k,10)
    assert res['last30m_peak'] and res['status']=='includes provisional'
    assert res['peak_approval']=='Provisional' and res['rise_cfs_mi2']==4.8
    assert res['largest_hour_cfs_mi2']==.4
    for bad in (rows[2:],rows[:22]+rows[25:],rows[:-2],list(samples(list(SERIES)[1]))):
        assert flow(bad,k,10)['rise_cfs_mi2'] is None
    try:flow(rows+rows[-1:],k,10)
    except ValueError:pass
    else:raise AssertionError('accepted duplicate')
    rows[-1]['properties']['approval_status']='Approved'
    assert flow(rows,k,10)['status']=='approved'
    print('Flow coverage, timestamps, status and peak checks passed')

if __name__=='__main__':test()
