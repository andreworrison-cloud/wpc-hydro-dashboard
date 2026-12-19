from acquire import *
h=R/'la-20261201'
for date,pil in [('202612011436','FFWLOX'),('202612011515','FFWLOX'),('202612011943','FFWLOX')]:
 try:b,j=whole(h/(date+'-'+pil+'.html'),'https://mesonet.agron.iastate.edu/wx/afos/p.php?'+urlencode(dict(e=date,pil=pil)));print(date,len(b),flush=True)
 except Exception as e:print(date,repr(e),flush=True)
