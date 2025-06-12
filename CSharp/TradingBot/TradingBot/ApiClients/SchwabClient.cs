using System;
using System.Net.Http;
using System.Net.Http.Headers;
using System.Text.Json;
using System.Threading.Tasks;
using System.Collections.Generic;

namespace TradingBot.ApiClients
{
    public class SchwabClient
    {
        private readonly string baseUrl = "https://api.schwabapi.com/trader/v1";
        private readonly string marketDataBaseUrl = "https://api.schwabapi.com/marketdata/v1";
        private readonly string accessToken;

        public SchwabClient(string accessToken)
        {
            this.accessToken = accessToken;
        }

        public async Task<string?> GetAccountsAsync(string? fields = null)
        {
            using var httpClient = new HttpClient();
            httpClient.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", accessToken);
            var url = $"{baseUrl}/accounts";
            if (!string.IsNullOrEmpty(fields))
                url += $"?fields={fields}";
            var response = await httpClient.GetAsync(url);
            var content = await response.Content.ReadAsStringAsync();
            if (response.IsSuccessStatusCode)
            {
                return content;
            }
            else
            {
                return null;
            }
        }

        public async Task<string?> GetAccountDetailsAsync(string accountId)
        {
            using var httpClient = new HttpClient();
            httpClient.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", accessToken);
            var response = await httpClient.GetAsync($"{baseUrl}/accounts/{accountId}");
            var content = await response.Content.ReadAsStringAsync();
            if (response.IsSuccessStatusCode)
            {
                return content;
            }
            else
            {
                return null;
            }
        }

        public async Task<string?> GetAccountNumbersAsync()
        {
            using var httpClient = new HttpClient();
            httpClient.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", accessToken);
            var url = $"{baseUrl}/accounts/accountNumbers";
            var response = await httpClient.GetAsync(url);
            var content = await response.Content.ReadAsStringAsync();
            if (response.IsSuccessStatusCode)
            {
                return content;
            }
            else
            {
                return null;
            }
        }

        public async Task<string?> GetTopMarketMoversRawJsonAsync(string symbol, string direction, string change)
        {
            using var httpClient = new HttpClient();
            httpClient.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", accessToken);
            var url = $"{marketDataBaseUrl}/movers/{symbol}?direction={direction}&change={change}";
            var response = await httpClient.GetAsync(url);
            var content = await response.Content.ReadAsStringAsync();
            if (response.IsSuccessStatusCode)
            {
                return content;
            }
            else
            {
                return null;
            }
        }

        public async Task<List<MarketMover>?> GetTopMarketMoversParsedAsync(string symbol, string direction, string change)
        {
            var json = await GetTopMarketMoversRawJsonAsync(symbol, direction, change);
            if (json == null)
                return null;
            try
            {
                using var doc = JsonDocument.Parse(json);
                var root = doc.RootElement;
                if (root.ValueKind != JsonValueKind.Array)
                    return null;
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
            catch
            {
                return null;
            }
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
