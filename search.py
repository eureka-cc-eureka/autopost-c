import requests

API_KEY = "YOUR_API_KEY"

url = "https://generativelanguage.googleapis.com/v1beta/models"
headers = {
    "x-goog-api-key": 'AIzaSyB2tTIGj1Nxgpb_lbdY2zoii9pTUNGRtds'
}

res = requests.get(url, headers=headers, timeout=30)
res.raise_for_status()

data = res.json()

for m in data.get("models", []):
    name = m.get("name")
    methods = m.get("supportedGenerationMethods", [])
    print(name, "=>", methods)
