import requests

gnd_id = "64746"
#query = f'contribution.agent.id:"https://d-nb.info/gnd/{gnd_id}"'
#http://www.historische-kommission-muenchen-editionen.de/beacond/khm.php?pnd=1015325521;188443290
headers = {
    "User-Agent": "MyCustomClient/1.0 (+https://example.com/contact)"
}

# response = requests.get(
#     "https://lobid.org/resources/search",
#     params={"q": query, "format": "json"},
#     headers=headers,
#     timeout=10
# )

response = requests.get(
    "http://www.historische-kommission-muenchen-editionen.de/beacond/khm.php?pnd=1015325521;188443290"
    )

print("Final URL:", response.url)
print("Status:", response.status_code)

# 1) First check: did the HTTP request succeed?
response.raise_for_status()  # will raise if 4xx/5xx

data = response.json()
print(type(data))
print(data)  # inspect once to see structure
