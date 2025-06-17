using System;
using System.Collections.Generic;
using System.Net.Http;
using System.Net.Http.Headers;
using System.Text.Json;
using System.Threading.Tasks;

namespace TradingBot.ApiClients
{
    public class SchwabClient
    {
        private readonly HttpClient _httpClient;
        private readonly string accessToken;

        public SchwabClient(string accessToken, HttpClient? httpClient = null)
        {
            this.accessToken = accessToken;
            _httpClient = httpClient ?? SharedHttpClient.Instance;
        }

        // Shared static HttpClient for all SchwabClient instances
        private static class SharedHttpClient
        {
            public static readonly HttpClient Instance = CreateClient();

            private static HttpClient CreateClient()
            {
                var client = new HttpClient();
                client.BaseAddress = new Uri("https://api.schwabapi.com/");
                client.DefaultRequestHeaders.Accept.Clear();
                client.DefaultRequestHeaders.Accept.Add(
                    new MediaTypeWithQualityHeaderValue("application/json")
                );
                return client;
            }
        }

        // Helper for authorized GET requests
        private async Task<string?> GetAsync(string url)
        {
            var request = new HttpRequestMessage(HttpMethod.Get, url);
            request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", accessToken);
            var response = await _httpClient.SendAsync(request);
            var content = await response.Content.ReadAsStringAsync();
            if (response.IsSuccessStatusCode)
                return content;
            Console.WriteLine($"[ERROR] Request failed: {response.StatusCode} {response.ReasonPhrase}");
            Console.WriteLine($"[ERROR] Response body: {content}");
            return null;
        }

        public async Task<string?> GetAccountsAsync(string? fields = null)
        {
            var url = $"trader/v1/accounts";
            if (!string.IsNullOrEmpty(fields))
                url += $"?fields={fields}";
            return await GetAsync(url);
        }

        public async Task<string?> GetAccountDetailsAsync(string accountId)
        {
            return await GetAsync($"trader/v1/accounts/{accountId}");
        }

        public async Task<string?> GetAccountNumbersAsync()
        {
            return await GetAsync("trader/v1/accounts/accountNumbers");
        }

        public async Task<string?> GetTopMarketMoversRawJsonAsync(
            string symbol,
            string direction,
            string change
        )
        {
            var url = $"marketdata/v1/movers/{symbol}?direction={direction}&change={change}";
            return await GetAsync(url);
        }

        public async Task<List<MarketMover>?> GetTopMarketMoversParsedAsync(
            string symbol,
            string direction,
            string change
        )
        {
            var json = await GetTopMarketMoversRawJsonAsync(symbol, direction, change);
            if (json == null)
                return null;
            try
            {
                using var doc = JsonDocument.Parse(json);
                var root = doc.RootElement;
                // Schwab returns { "screeners": [ ... ] }
                if (root.ValueKind == JsonValueKind.Object && root.TryGetProperty("screeners", out var screenersArray) && screenersArray.ValueKind == JsonValueKind.Array)
                {
                    var result = new List<MarketMover>();
                    foreach (var moverElem in screenersArray.EnumerateArray())
                    {
                        var mover = new MarketMover();
                        if (moverElem.TryGetProperty("symbol", out var symProp))
                            mover.Symbol = symProp.GetString() ?? "";
                        if (moverElem.TryGetProperty("description", out var descProp))
                            mover.Description = descProp.GetString() ?? "";
                        if (moverElem.TryGetProperty("netChange", out var changeProp))
                            mover.Change = changeProp.GetDecimal();
                        if (moverElem.TryGetProperty("lastPrice", out var lastProp))
                            mover.Last = lastProp.GetDecimal();
                        if (moverElem.TryGetProperty("totalVolume", out var volProp))
                            mover.TotalVolume = volProp.GetInt32();
                        // netPercentChange or direction may not exist; skip if missing
                        if (moverElem.TryGetProperty("direction", out var dirProp))
                            mover.Direction = dirProp.GetString() ?? "";
                        result.Add(mover);
                    }
                    return result;
                }
                // fallback: if root is array (old logic)
                if (root.ValueKind == JsonValueKind.Array)
                {
                    var result = new List<MarketMover>();
                    foreach (var moverElem in root.EnumerateArray())
                    {
                        var mover = new MarketMover();
                        if (moverElem.TryGetProperty("symbol", out var symProp))
                            mover.Symbol = symProp.GetString() ?? "";
                        if (moverElem.TryGetProperty("description", out var descProp))
                            mover.Description = descProp.GetString() ?? "";
                        if (moverElem.TryGetProperty("change", out var changeProp))
                            mover.Change = changeProp.GetDecimal();
                        if (moverElem.TryGetProperty("last", out var lastProp))
                            mover.Last = lastProp.GetDecimal();
                        if (moverElem.TryGetProperty("totalVolume", out var volProp))
                            mover.TotalVolume = volProp.GetInt32();
                        if (moverElem.TryGetProperty("direction", out var dirProp))
                            mover.Direction = dirProp.GetString() ?? "";
                        result.Add(mover);
                    }
                    return result;
                }
                return null;
            }
            catch
            {
                return null;
            }
        }

        public async Task<decimal?> GetQuoteLastPriceAsync(string symbol)
        {
            var url = $"marketdata/v1/quotes?symbols={symbol}";
            var json = await GetAsync(url);
            if (json == null)
                return null;
            try
            {
                using var doc = JsonDocument.Parse(json);
                if (doc.RootElement.TryGetProperty(symbol.ToUpperInvariant(), out var quoteElem))
                {
                    if (
                        quoteElem.TryGetProperty("quote", out var quoteObj)
                        && quoteObj.TryGetProperty("lastPrice", out var lastPriceProp)
                        && lastPriceProp.TryGetDecimal(out var lastPrice)
                    )
                        return lastPrice;
                }
            }
            catch { }
            return null;
        }

        public class MarketMover
        {
            public decimal Change { get; set; }
            public string Description { get; set; } = string.Empty;
            public string Direction { get; set; } = string.Empty;
            public decimal Last { get; set; }
            public string Symbol { get; set; } = string.Empty;
            public int TotalVolume { get; set; }
        }
    }
}
