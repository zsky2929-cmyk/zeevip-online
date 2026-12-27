#!/usr/bin/env python3
"""Small command-line admin client for the ZEEVIP online server."""
import os, sys, json, requests
BASE=os.getenv('ZEE_SERVER_URL','').rstrip('/')
TOKEN=os.getenv('ZEE_ADMIN_TOKEN','')
def call(method,path,**kw):
    if not BASE or not TOKEN:
        print('Set ZEE_SERVER_URL and ZEE_ADMIN_TOKEN environment variables first.'); sys.exit(2)
    r=requests.request(method,BASE+path,headers={'X-Admin-Token':TOKEN},timeout=15,**kw)
    try: data=r.json()
    except ValueError: data={'error':r.text}
    if not r.ok: print('ERROR:',data); sys.exit(1)
    print(json.dumps(data,indent=2))
if len(sys.argv)<2:
    print('Commands: stats | devices | create [days] | revoke KEY | reset KEY'); sys.exit(0)
a=sys.argv[1]
if a=='stats': call('GET','/admin/stats')
elif a=='devices': call('GET','/admin/devices')
elif a=='create': call('POST','/admin/keys',params={'days':int(sys.argv[2]) if len(sys.argv)>2 else 30})
elif a=='revoke' and len(sys.argv)>2: call('POST','/admin/revoke/'+sys.argv[2])
elif a=='reset' and len(sys.argv)>2: call('POST','/admin/reset/'+sys.argv[2])
else: print('Invalid command. See: python admin.py')
