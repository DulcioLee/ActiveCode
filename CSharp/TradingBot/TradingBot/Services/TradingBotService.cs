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
            var moversJson = await GetTopMarketMoversRawJsonAsync(symbol, "up", "percent");
            Console.WriteLine($"Market Movers for {symbol}:");
            Console.WriteLine(moversJson ?? "(null)");
        }

        public async Task PrintMarketMoverNamesAsync()
        {
            string[] moverSymbols = ["INDEX_ALL"];
            foreach (var symbol in moverSymbols)
            {
                var moversJson = await GetTopMarketMoversRawJsonAsync(symbol, "up", "percent");
                if (moversJson != null)
                {
                    try
                    {
                        using var doc = System.Text.Json.JsonDocument.Parse(moversJson);
                        var root = doc.RootElement;
                        if (root.ValueKind == System.Text.Json.JsonValueKind.Array)
                        {
                            foreach (var moverElem in root.EnumerateArray())
                            {
                                if (moverElem.TryGetProperty("description", out var descProp))
                                {
                                    Console.WriteLine(descProp.GetString() ?? "");
                                }
                            }
                        }
                        else if (root.TryGetProperty("screeners", out var screeners))
                        {
                            if (screeners.ValueKind == System.Text.Json.JsonValueKind.Array)
                            {
                                foreach (var moverElem in screeners.EnumerateArray())
                                {
                                    if (moverElem.TryGetProperty("description", out var descProp))
                                    {
                                        Console.WriteLine(descProp.GetString() ?? "");
                                    }
                                }
                            }
                        }
                    }
                    catch
                    {
                        // ignore parse errors
                    }
                }
            }
        }

        public async Task PrintMarketMoversDescriptionsJsonAsync(string symbol)
        {
            var moversJson = await GetTopMarketMoversRawJsonAsync(symbol, "up", "percent");
            if (moversJson != null)
            {
                try
                {
                    using var doc = System.Text.Json.JsonDocument.Parse(moversJson);
                    var root = doc.RootElement;
                    var descriptions = new List<string>();
                    if (root.ValueKind == System.Text.Json.JsonValueKind.Array)
                    {
                        foreach (var moverElem in root.EnumerateArray())
                        {
                            if (moverElem.TryGetProperty("description", out var descProp))
                            {
                                var desc = descProp.GetString();
                                if (!string.IsNullOrEmpty(desc))
                                    descriptions.Add(desc);
                            }
                        }
                    }
                    else if (root.TryGetProperty("screeners", out var screeners))
                    {
                        if (screeners.ValueKind == System.Text.Json.JsonValueKind.Array)
                        {
                            foreach (var moverElem in screeners.EnumerateArray())
                            {
                                if (moverElem.TryGetProperty("description", out var descProp))
                                {
                                    var desc = descProp.GetString();
                                    if (!string.IsNullOrEmpty(desc))
                                        descriptions.Add(desc);
                                }
                            }
                        }
                    }
                    string json = System.Text.Json.JsonSerializer.Serialize(descriptions);
                    Console.WriteLine(json);
                }
                catch
                {
                    Console.WriteLine("[]");
                }
            }
            else
            {
                Console.WriteLine("[]");
            }
        }

        public async Task PrintMarketMoversScreenersDescriptionsJsonAsync(string symbol)
        {
            var moversJson = await GetTopMarketMoversRawJsonAsync(symbol, "up", "percent");
            if (moversJson != null)
            {
                try
                {
                    using var doc = System.Text.Json.JsonDocument.Parse(moversJson);
                    var root = doc.RootElement;
                    if (
                        root.TryGetProperty("screeners", out var screeners)
                    )
                    {
                        if (screeners.ValueKind == System.Text.Json.JsonValueKind.Array)
                        {
                            var filtered = new System.Text.Json.Nodes.JsonArray();
                            foreach (var moverElem in screeners.EnumerateArray())
                            {
                                if (moverElem.TryGetProperty("description", out var descProp))
                                {
                                    var obj = new System.Text.Json.Nodes.JsonObject
                                    {
                                        ["description"] = descProp.GetString() ?? "",
                                    };
                                    filtered.Add(obj);
                                }
                            }
                            var result = new System.Text.Json.Nodes.JsonObject
                            {
                                ["screeners"] = filtered,
                            };
                            Console.WriteLine(result.ToJsonString());
                            return;
                        }
                    }
                }
                catch { }
            }
            // fallback: print empty screeners array if not found
            Console.WriteLine("{\"screeners\":[]}");
        }

        public async Task PrintMarketMoversDescriptionsArrayAsync(string symbol)
        {
            var moversJson = await GetTopMarketMoversRawJsonAsync(symbol, "up", "percent");
            var descriptions = new List<System.Text.Json.Nodes.JsonObject>();
            if (moversJson != null)
            {
                try
                {
                    using var doc = System.Text.Json.JsonDocument.Parse(moversJson);
                    var root = doc.RootElement;
                    if (root.ValueKind == System.Text.Json.JsonValueKind.Array)
                    {
                        foreach (var moverElem in root.EnumerateArray())
                        {
                            if (moverElem.TryGetProperty("description", out var descProp))
                            {
                                descriptions.Add(
                                    new System.Text.Json.Nodes.JsonObject
                                    {
                                        ["description"] = descProp.GetString() ?? "",
                                    }
                                );
                            }
                        }
                    }
                    else if (root.TryGetProperty("screeners", out var screeners))
                    {
                        if (screeners.ValueKind == System.Text.Json.JsonValueKind.Array)
                        {
                            foreach (var moverElem in screeners.EnumerateArray())
                            {
                                if (moverElem.TryGetProperty("description", out var descProp))
                                {
                                    descriptions.Add(
                                        new System.Text.Json.Nodes.JsonObject
                                        {
                                            ["description"] = descProp.GetString() ?? "",
                                        }
                                    );
                                }
                            }
                        }
                    }
                }
                catch { }
            }
            Console.WriteLine(System.Text.Json.JsonSerializer.Serialize(descriptions));
        }

        public async Task PrintMarketMoversDescriptionsScreenersObjectAsync(string symbol)
        {
            var moversJson = await GetTopMarketMoversRawJsonAsync(symbol, "up", "percent");
            var descriptions = new List<System.Text.Json.Nodes.JsonObject>();
            if (moversJson != null)
            {
                try
                {
                    using var doc = System.Text.Json.JsonDocument.Parse(moversJson);
                    var root = doc.RootElement;
                    List<System.Text.Json.JsonElement> elements = new();
                    if (root.ValueKind == System.Text.Json.JsonValueKind.Array)
                    {
                        elements.AddRange(root.EnumerateArray());
                    }
                    else if (root.TryGetProperty("screeners", out var screeners))
                    {
                        if (screeners.ValueKind == System.Text.Json.JsonValueKind.Array)
                        {
                            elements.AddRange(screeners.EnumerateArray());
                        }
                    }
                    foreach (var moverElem in elements)
                    {
                        if (moverElem.TryGetProperty("description", out var descProp))
                        {
                            descriptions.Add(
                                new System.Text.Json.Nodes.JsonObject
                                {
                                    ["description"] = descProp.GetString() ?? ""
                                }
                            );
                        }
                    }
                }
                catch { }
            }
            var result = new System.Text.Json.Nodes.JsonObject
            {
                ["screeners"] = new System.Text.Json.Nodes.JsonArray(descriptions.ToArray()),
            };
            Console.WriteLine(
                result.ToJsonString(
                    new System.Text.Json.JsonSerializerOptions { WriteIndented = true }
                )
            );
        }
    }
}
