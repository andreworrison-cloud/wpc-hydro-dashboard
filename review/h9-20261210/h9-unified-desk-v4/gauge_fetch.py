from probe import *
from urllib.parse import urlencode
import re
urls={'hen-meta':'https://cdec.water.ca.gov/dynamicapp/staMeta?station_id=HEN'}
for date in ('2025-02-13','2025-01-26'):
 for st in ('HEN','XWP'):
  urls[f'{st}-{date}']='https://cdec.water.ca.gov/dynamicapp/req/CSVDataServlet?'+urlencode(dict(Stations=st,SensorNums=2,dur_code='E',Start=date,End=str(datetime.date.fromisoformat(date)+datetime.timedelta(days=1))))
with concurrent.futures.ThreadPoolExecutor(5)as p:list(p.map(get,urls.items()))
