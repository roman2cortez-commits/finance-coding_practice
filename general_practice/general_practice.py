# General practice
# API practice: get currency exchange rates (no API key needed)
import requests

url = "https://api.frankfurter.dev/v1/latest"
params = {"base": "USD", "symbols": "EUR,GBP"}

response = requests.get(url, params=params)
print("Status code:", response.status_code)

if response.status_code == 200:
    data = response.json()
    print(data)
    print("1 USD =", data["rates"]["EUR"], "EUR")
    print("1 USD =", data["rates"]["GBP"], "GBP")
else:
    print("Something went wrong:", response.status_code)
