using System;
using System.Collections.Generic;
using System.Threading.Tasks;
using TradingBot.Indicators;
using TradingBot.ApiClients;
using TradingBot.Services;
using System.Text.Json;

namespace TradingBot.Strategies
{
    /// <summary>
    /// A simple moving average crossover strategy (e.g., 50/200 SMA).
    /// Generates "BUY" when fast SMA crosses above slow SMA, "SELL" when below.
    /// </summary>
    public class BasicMovingAverageStrategy
    {
        private readonly SchwabMarketDataClient _marketDataClient;
        private readonly RsiIndicator _rsi;
        private readonly VwapIndicator _vwap = new VwapIndicator();
        private readonly SentimentAnalyzer _sentimentAnalyzer;

        // Schwab-supported periods for /pricehistory (easy to update)
        private static readonly int[] SupportedSchwabPeriods = new[] { 0, 1, 2, 3, 4, 5, 10 };

        private static void EnsureSupportedPeriod(int period, string name)
        {
            if (!SupportedSchwabPeriods.Contains(period))
            {
                throw new ArgumentException(
                    $"Requested {name} period {period} is not supported by Schwab. Supported values: {string.Join(", ", SupportedSchwabPeriods)}"
                );
            }
        }

        public BasicMovingAverageStrategy(
            SchwabMarketDataClient marketDataClient,
            SentimentAnalyzer sentimentAnalyzer
        )
        {
            _marketDataClient = marketDataClient;
            _rsi = new RsiIndicator();
            _sentimentAnalyzer = sentimentAnalyzer;
        }

        public async Task<string> GetTradeSignalAsync(
            string symbol,
            int fastPeriod = 5,
            int slowPeriod = 10,
            int rsiPeriod = 5
        )
        {
            try
            {
                if (symbol.Length > 8 || symbol.Contains(" "))
                    return "NO_SIGNAL";

                EnsureSupportedPeriod(fastPeriod, "fast");
                EnsureSupportedPeriod(slowPeriod, "slow");
                EnsureSupportedPeriod(rsiPeriod, "RSI");
                int requiredBars = Math.Max(slowPeriod + 2, rsiPeriod + 1);
                int safeBars = SupportedSchwabPeriods.Contains(requiredBars)
                    ? requiredBars
                    : SupportedSchwabPeriods.Max();
                string json = await _marketDataClient.GetHistoricalClosesAsync(symbol, safeBars);
                if (string.IsNullOrWhiteSpace(json))
                    return "NO_SIGNAL";

                var closes = new List<double>();
                var highs = new List<double>();
                var lows = new List<double>();
                var volumes = new List<long>();
                try
                {
                    using var doc = JsonDocument.Parse(json);
                    if (
                        doc.RootElement.TryGetProperty("candles", out var candles)
                        && candles.ValueKind == JsonValueKind.Array
                    )
                    {
                        foreach (var candle in candles.EnumerateArray())
                        {
                            if (
                                candle.TryGetProperty("close", out var closeProp)
                                && closeProp.TryGetDouble(out double close)
                            )
                                closes.Add(close);
                            if (
                                candle.TryGetProperty("high", out var highProp)
                                && highProp.TryGetDouble(out double high)
                            )
                                highs.Add(high);
                            if (
                                candle.TryGetProperty("low", out var lowProp)
                                && lowProp.TryGetDouble(out double low)
                            )
                                lows.Add(low);
                            if (
                                candle.TryGetProperty("volume", out var volProp)
                                && volProp.TryGetInt64(out long vol)
                            )
                                volumes.Add(vol);
                        }
                    }
                }
                catch
                {
                    return "NO_SIGNAL";
                }

                if (
                    closes.Count < requiredBars
                    || highs.Count < requiredBars
                    || lows.Count < requiredBars
                    || volumes.Count < requiredBars
                )
                    return $"[SKIP] {symbol}: Insufficient or malformed market data (closes: {closes.Count}, highs: {highs.Count}, lows: {lows.Count}, volumes: {volumes.Count}, required: {requiredBars})";

                double lastCandleClose = closes[^1];
                double prevFastSma = SMAIndicator.Calculate(
                    closes.GetRange(closes.Count - fastPeriod - 1, fastPeriod),
                    fastPeriod
                );
                double prevSlowSma = SMAIndicator.Calculate(
                    closes.GetRange(closes.Count - slowPeriod - 1, slowPeriod),
                    slowPeriod
                );
                double currFastSma = SMAIndicator.Calculate(
                    closes.GetRange(closes.Count - fastPeriod, fastPeriod),
                    fastPeriod
                );
                double currSlowSma = SMAIndicator.Calculate(
                    closes.GetRange(closes.Count - slowPeriod, slowPeriod),
                    slowPeriod
                );
                double? currRsi = _rsi.Calculate(closes, rsiPeriod);
                double? sentimentScore = await _sentimentAnalyzer.GetSentimentAsync(symbol);
                string signal = "HOLD";
                if (currFastSma > currSlowSma && currRsi.HasValue && currRsi.Value < 70)
                    signal = "BUY";
                else if (currFastSma < currSlowSma && currRsi.HasValue && currRsi.Value > 30)
                    signal = "SELL";
                return $"{signal} (Last Candle Close: {lastCandleClose:F2}, Sentiment: {(sentimentScore.HasValue ? sentimentScore.Value.ToString("F2") : "N/A")})";
            }
            catch (Exception ex)
            {
                Console.WriteLine($"[SKIP] {symbol}: Exception during analysis: {ex.Message}");
                return "NO_SIGNAL";
            }
        }

        public IEnumerable<string> FilterSymbolsByVolume(
            Dictionary<string, List<long>> symbolVolumes,
            long minAverageVolume,
            int period = 20
        )
        {
            foreach (var kvp in symbolVolumes)
            {
                if (
                    TradingBot.Filters.VolumeFilter.PassesFilter(
                        kvp.Value,
                        minAverageVolume,
                        period
                    )
                )
                {
                    yield return kvp.Key;
                }
            }
        }
    }
}
