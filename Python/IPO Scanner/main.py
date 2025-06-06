import requests

# Fetch IPO data from Nasdaq API
url = "https://api.nasdaq.com/api/ipo/calendar"
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.3",
    "Accept": "application/json, text/plain, */*"
}
response = requests.get(url, headers=headers)
response.raise_for_status()
data = response.json()

# Extract and print IPOs
ipos = data.get("data", {}).get("priced", [])
for ipo in ipos:
    print(f"{ipo.get('companyName', 'N/A')} | Symbol: {ipo.get('symbol', 'N/A')} | Date: {ipo.get('pricedDate', 'N/A')}")
