import urllib.request
import re

url = "https://dev.d-me.ly/dashboard/gis-sovereignty"
try:
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    resp = urllib.request.urlopen(req)
    html = resp.read().decode('utf-8')
    print("STATUS:", resp.status)
    print("BODY LENGTH:", len(html))
    if "مساحة العمل الهندسية" in html:
        print("FOUND: مساحة العمل الهندسية")
    else:
        print("NOT FOUND")
except Exception as e:
    print(e)
