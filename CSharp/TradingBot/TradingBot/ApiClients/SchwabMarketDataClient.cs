// NOTE: This class does NOT perform OAuth or token refresh. It only uses the access token provided to the constructor.
// The access token should be generated and managed elsewhere in the project (e.g., by SchwabAuth or a similar service).

using System;
using System.Collections.Generic;
using System.Net.Http;
using System.Net.Http.Headers;
using System.Threading.Tasks;

namespace TradingBot.ApiClients
{
    public class SchwabMarketDataClient
    {
        private readonly HttpClient _httpClient;
        private readonly string _accessToken;
        private static string? _globalAccessToken;

        public static void SetGlobalAccessToken(string accessToken)
        {
            _globalAccessToken = accessToken;
        }

        public SchwabMarketDataClient()
            : this(
                _globalAccessToken != null
                    ? _globalAccessToken
                    : throw new InvalidOperationException(
                        "Access token not set. Call SetGlobalAccessToken first."
                    )
            )
        {
        }

        public SchwabMarketDataClient(string accessToken)
        {
            _accessToken = accessToken;
            // Ensure automatic decompression is enabled
            var handler = new HttpClientHandler
            {
                AutomaticDecompression = System.Net.DecompressionMethods.GZip | System.Net.DecompressionMethods.Deflate,
            };
            _httpClient = new HttpClient(handler)
            {
                BaseAddress = new Uri("https://api.schwabapi.com/marketdata/v1/"),
            };
            _httpClient.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue(
                "Bearer",
                _accessToken
            );
            _httpClient.DefaultRequestHeaders.Accept.Clear();
            _httpClient.DefaultRequestHeaders.Accept.Add(
                new MediaTypeWithQualityHeaderValue("application/json")
            );
            // Print Accept-Encoding header and decompression status
            Console.WriteLine(
                $"[DEBUG] Accept-Encoding header: {_httpClient.DefaultRequestHeaders.AcceptEncoding}"
            );
            Console.WriteLine(
                $"[DEBUG] HttpClientHandler.AutomaticDecompression: {handler.AutomaticDecompression}"
            );
        }

        /// <summary>
        /// Gets the most recent closing prices for a symbol using the /pricehistory endpoint.
        /// </summary>
        /// <param name="symbol">Ticker symbol (e.g., "NVDA")</param>
        /// <param name="period">How many bars to fetch</param>
        /// <returns>Raw JSON string of price history response</returns>
        public async Task<string> GetHistoricalClosesAsync(string symbol, int period)
        {
            symbol = symbol.ToUpperInvariant();
            // Schwab only supports period values: 1, 5, 10, 15, 30
            int safePeriod = period;
            if (
                safePeriod != 1
                && safePeriod != 5
                && safePeriod != 10
                && safePeriod != 15
                && safePeriod != 30
            )
            {
                Console.WriteLine(
                    $"[WARN] Requested period {period} is not supported by Schwab. Using period=5."
                );
                safePeriod = 5;
            }
            // Schwab: when periodType=day, frequencyType must be minute
            string endpoint =
                $"pricehistory?symbol={symbol}&periodType=day&period={safePeriod}&frequencyType=minute&frequency=1";
            // Debug output for request
            Console.WriteLine($"[DEBUG] Request URL: {_httpClient.BaseAddress}{endpoint}");
            Console.WriteLine(
                $"[DEBUG] Authorization header: {_httpClient.DefaultRequestHeaders.Authorization}"
            );
            var response = await _httpClient.GetAsync(endpoint);
            var content = await response.Content.ReadAsStringAsync();
            if (!response.IsSuccessStatusCode)
            {
                Console.WriteLine($"[ERROR] Schwab API status: {response.StatusCode}");
                Console.WriteLine($"[ERROR] Response headers:");
                foreach (var header in response.Headers)
                {
                    Console.WriteLine($"  {header.Key}: {string.Join(", ", header.Value)}");
                }
                Console.WriteLine($"[ERROR] Response body: {content}");
                throw new Exception($"Schwab API error: {response.StatusCode} - {content}");
            }
            return content;
        }

        /// <summary>
        /// Simple test method to verify closes retrieval and print to console.
        /// </summary>
        public static async Task TestHistoricalClosesAsync(
            string accessToken,
            string symbol,
            int period = 5
        )
        {
            var client = new SchwabMarketDataClient(accessToken);
            try
            {
                var json = await client.GetHistoricalClosesAsync(symbol, period);
            }
            catch (Exception ex)
            {
                Console.WriteLine($"Error: {ex.Message}");
            }
        }

        // Schwab /pricehistory response model
        public class HistoricalBarsResponse
        {
            public List<Bar>? bars { get; set; }
        }

        public class Bar
        {
            public DateTime time { get; set; } // Will be parsed from EPOCH ms if mapped correctly
            public double open { get; set; }
            public double high { get; set; }
            public double low { get; set; }
            public double close { get; set; }
            public double volume { get; set; }
        }
    }
}
