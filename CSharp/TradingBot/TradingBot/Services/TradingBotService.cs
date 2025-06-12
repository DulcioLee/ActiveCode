using System;
using System.Collections.Generic;
using System.Threading.Tasks;
using TradingBot.Auth;
using TradingBot.ApiClients;

namespace TradingBot.Services
{
    public class TradingBotService
    {
        private readonly SchwabAuth _auth;
        private SchwabClient? _client;

        public TradingBotService(SchwabAuth auth)
        {
            _auth = auth;
        }

        public async Task<bool> AuthenticateAsync()
        {
            var authUrl = _auth.BuildAuthUrl();
            System.Diagnostics.Process.Start(
                new System.Diagnostics.ProcessStartInfo
                {
                    FileName = authUrl,
                    UseShellExecute = true,
                }
            );
            var code = await _auth.ListenForCodeAsync(5000, "/callback");
            if (string.IsNullOrEmpty(code))
            {
                Console.WriteLine("No authorization code received. Exiting.");
                return false;
            }
            if (!await _auth.ExchangeCodeForTokenAsync(code))
            {
                Console.WriteLine("Token exchange failed. Exiting.");
                return false;
            }
            _client = new SchwabClient(_auth.GetAccessToken()!);
            return true;
        }

        public async Task<List<(string Id, string Description)>> GetAccountsAsync()
        {
            if (_client == null) throw new InvalidOperationException("Not authenticated");
            var accountsJson = await _client.GetAccountsAsync();
            var result = new List<(string, string)>();
            if (accountsJson == null)
                return result;
            try
            {
                using var doc = System.Text.Json.JsonDocument.Parse(accountsJson);
                var root = doc.RootElement;
                if (root.ValueKind == System.Text.Json.JsonValueKind.Array)
                {
                    foreach (var account in root.EnumerateArray())
                    {
                        if (account.TryGetProperty("securitiesAccount", out var secAcct))
                        {
                            var idValue = secAcct.GetProperty("accountNumber").GetString();
                            string desc = secAcct.TryGetProperty("type", out var typeProp)
                                ? typeProp.GetString() ?? ""
                                : "";
                            if (!string.IsNullOrEmpty(idValue))
                                result.Add((idValue, desc));
                        }
                    }
                }
                else if (root.TryGetProperty("accounts", out var accountsArray))
                {
                    if (accountsArray.ValueKind == System.Text.Json.JsonValueKind.Array)
                    {
                        foreach (var account in accountsArray.EnumerateArray())
                        {
                            if (account.TryGetProperty("securitiesAccount", out var secAcct))
                            {
                                var idValue = secAcct.GetProperty("accountNumber").GetString();
                                string desc = secAcct.TryGetProperty("type", out var typeProp)
                                    ? typeProp.GetString() ?? ""
                                    : "";
                                if (!string.IsNullOrEmpty(idValue))
                                    result.Add((idValue, desc));
                            }
                        }
                    }
                }
            }
            catch (Exception)
            {
                // Optionally log or handle parsing errors in production
            }
            return result;
        }

        public async Task<string?> GetRawAccountsJsonAsync()
        {
            if (_client == null)
                throw new InvalidOperationException("Not authenticated");
            return await _client.GetAccountsAsync();
        }

        public async Task<List<SchwabClient.MarketMover>?> GetTopMarketMoversAsync(
            string symbol,
            string direction,
            string change)
        {
            if (_client == null)
                throw new InvalidOperationException("Not authenticated");
            return await _client.GetTopMarketMoversParsedAsync(symbol, direction, change);
        }

        public async Task<string?> GetTopMarketMoversRawJsonAsync(
            string symbol,
            string direction,
            string change)
        {
            if (_client == null)
                throw new InvalidOperationException("Not authenticated");
            return await _client.GetTopMarketMoversRawJsonAsync(symbol, direction, change);
        }

        public async Task PrintAccountsAsync()
        {
            var accounts = await GetAccountsAsync();
            if (accounts.Count == 0)
            {
                Console.WriteLine("No accounts data returned.");
            }
            else
            {
                foreach (var (id, desc) in accounts)
                    Console.WriteLine($"Account ID: {id}  Description: {desc}");
            }
        }

        public async Task PrintMarketMoversAsync()
        {
            string[] moverSymbols = ["INDEX_ALL"];
            foreach (var symbol in moverSymbols)
            {
                var movers = await GetTopMarketMoversAsync(symbol, "up", "percent");
                if (movers != null && movers.Count > 0)
                {
                    Console.WriteLine($"Top Market Movers (Up, % Change, {symbol}):");
                    foreach (var m in movers)
                    {
                        Console.WriteLine(
                            $"Symbol: {m.Symbol}, Description: {m.Description}, Change: {m.Change}, Last: {m.Last}, Volume: {m.TotalVolume}, Direction: {m.Direction}"
                        );
                    }
                }
            }
        }

        public async Task PrintMarketMoversRawJsonAsync(string symbol)
        {
            // No output: raw JSON suppressed as requested
            await Task.CompletedTask;
        }

        public async Task PrintMarketMoverNamesAsync()
        {
            // No output: raw JSON suppressed as requested
            await Task.CompletedTask;
        }

        public async Task PrintMarketMoversDescriptionsJsonAsync(string symbol)
        {
            // No output: raw JSON suppressed as requested
            await Task.CompletedTask;
        }

        public async Task PrintMarketMoversScreenersDescriptionsJsonAsync(string symbol)
        {
            // No output: raw JSON suppressed as requested
            await Task.CompletedTask;
        }

        public async Task PrintMarketMoversDescriptionsArrayAsync(string symbol)
        {
            // No output: raw JSON suppressed as requested
            await Task.CompletedTask;
        }

        public async Task PrintMarketMoversDescriptionsScreenersObjectAsync(string symbol)
        {
            // No output: raw JSON suppressed as requested
            await Task.CompletedTask;
        }

        /// <summary>
        /// Runs the BasicMovingAverageStrategy for a given symbol and returns the trade signal (BUY/SELL/HOLD/NO_SIGNAL).
        /// </summary>
        /// <param name="symbol">Ticker symbol (e.g., "AAPL")</param>
        /// <param name="fastPeriod">Fast SMA period</param>
        /// <param name="slowPeriod">Slow SMA period</param>
        /// <param name="rsiPeriod">RSI period</param>
        /// <returns>Trade signal string</returns>
        public async Task<string> GetMovingAverageTradeSignalAsync(
            string symbol,
            int fastPeriod = 50,
            int slowPeriod = 200,
            int rsiPeriod = 14
        )
        {
            var accessToken = _auth.GetAccessToken();
            if (string.IsNullOrEmpty(accessToken))
                throw new InvalidOperationException(
                    "No access token available. Authenticate first."
                );

            var marketDataClient = new TradingBot.ApiClients.SchwabMarketDataClient(accessToken);
            var strategy = new TradingBot.Strategies.BasicMovingAverageStrategy(marketDataClient);
            return await strategy.GetTradeSignalAsync(symbol, fastPeriod, slowPeriod, rsiPeriod);
        }

        /// <summary>
        /// Runs the BasicMovingAverageStrategy for a given symbol and prints the trade signal (BUY/SELL/HOLD/NO_SIGNAL).
        /// </summary>
        public async Task PrintMovingAverageTradeSignalAsync(
            string symbol,
            int fastPeriod = 50,
            int slowPeriod = 200,
            int rsiPeriod = 14
        )
        {
            string signal = await GetMovingAverageTradeSignalAsync(
                symbol,
                fastPeriod,
                slowPeriod,
                rsiPeriod
            );
            Console.WriteLine($"Trade signal for {symbol}: {signal}");
        }
    }
}
