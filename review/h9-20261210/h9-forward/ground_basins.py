from ground import *
jobs=[]
for s in S:
 a=geo(s['geometry']).GetEnvelope()
 b=','.join(str(fn((v-15)/30)*30+15) for fn,v in zip([math.floor]*2+[math.ceil]*2,[a[0]-300,a[2]-300,a[1]+300,a[3]+300]))
 jobs.extend((s['site'],tag,b)for tag in ('land','imperv'))
with ThreadPoolExecutor(3)as p:list(p.map(one,jobs))
