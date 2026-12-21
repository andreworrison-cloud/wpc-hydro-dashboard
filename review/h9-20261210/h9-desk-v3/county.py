from acquire import *
h=R/'la-20261201';u='https://dpw.lacounty.gov/wrd/rainfall/Home/ViewDuration?id=2520900&duration=15'
try:b,j=whole(h/'eaton-gauge-15.html',u);print(len(b));print(b[:100])
except Exception as e:print(repr(e))
