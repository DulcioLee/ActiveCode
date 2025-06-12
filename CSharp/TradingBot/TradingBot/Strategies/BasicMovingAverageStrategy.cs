using System;
using System.Collections.Generic;
using System.Threading.Tasks;
using TradingBot.Indicators;
using TradingBot.ApiClients;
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
        private readonly SMAIndicator _sma;
        private readonly RsiIndicator _rsi;

        public BasicMovingAverageStrategy(SchwabMarketDataClient marketDataClient)
        {
            _marketDataClient = marketDataClient;
            _sma = new SMAIndicator();
            _rsi = new RsiIndicator();
        }

        public async Task<string> GetTradeSignalAsync(
            string symbol,
            int fastPeriod = 5,
            int slowPeriod = 10,
            int rsiPeriod = 5
        )
        {
            // Schwab only supports period values: 1, 5, 10, 15, 30
            int[] allowedPeriods = { 1, 5, 10, 15, 30 };
            // Clamp all periods to allowed values
            fastPeriod = allowedPeriods.Contains(fastPeriod) ? fastPeriod : 5;
            slowPeriod = allowedPeriods.Contains(slowPeriod) ? slowPeriod : 10;
            rsiPeriod = allowedPeriods.Contains(rsiPeriod) ? rsiPeriod : 5;
            int requiredBars = Math.Max(slowPeriod + 2, rsiPeriod + 1);
            // Clamp requiredBars to allowed values
            int safeBars = allowedPeriods.Contains(requiredBars)
                ? requiredBars
                : allowedPeriods.Where(p => p <= requiredBars).DefaultIfEmpty(1).Max();
            if (!allowedPeriods.Contains(requiredBars))
                Console.WriteLine(
                    $"[WARN] Requested period {requiredBars} is not supported by Schwab. Using period={safeBars}."
                );
            string json = await _marketDataClient.GetHistoricalClosesAsync(symbol, safeBars);
            List<double> closes = ParseClosesFromJson(json);

            if (closes.Count < requiredBars)
                return "NO_SIGNAL";

            double prevFastSma = _sma.Calculate(
                closes.GetRange(closes.Count - fastPeriod - 1, fastPeriod)
            );
            double prevSlowSma = _sma.Calculate(
                closes.GetRange(closes.Count - slowPeriod - 1, slowPeriod)
            );
            double currFastSma = _sma.Calculate(
                closes.GetRange(closes.Count - fastPeriod, fastPeriod)
            );
            double currSlowSma = _sma.Calculate(
                closes.GetRange(closes.Count - slowPeriod, slowPeriod)
            );

            double? currRsi = _rsi.Calculate(closes, rsiPeriod);

            // Print indicator values for debugging
            Console.WriteLine($"[DEBUG] prevFastSMA: {prevFastSma}, prevSlowSMA: {prevSlowSma}");
            Console.WriteLine($"[DEBUG] currFastSMA: {currFastSma}, currSlowSMA: {currSlowSma}");
            Console.WriteLine($"[DEBUG] currRSI: {(currRsi.HasValue ? currRsi.Value.ToString("F2") : "n/a")}");
            if (closes.Count > 0)
            {
                Console.WriteLine($"[DEBUG] Current price (last close): {closes[^1]}");
            }

            // Relaxed logic: BUY if fast SMA > slow SMA and RSI < 70, SELL if fast SMA < slow SMA and RSI > 30
            if (currFastSma > currSlowSma && currRsi.HasValue && currRsi.Value < 70)
            {
                return "BUY";
            }
            else if (currFastSma < currSlowSma && currRsi.HasValue && currRsi.Value > 30)
            {
                return "SELL";
            }
            else
            {
                return "HOLD";
            }
        }

        // Helper to parse closes from SchwabMarketDataClient JSON
        private List<double> ParseClosesFromJson(string json)
        {
            var closes = new List<double>();
            try
            {
                using var doc = JsonDocument.Parse(json);
                if (doc.RootElement.TryGetProperty("candles", out var candles))
                {
                    foreach (var candle in candles.EnumerateArray())
                    {
                        if (candle.TryGetProperty("close", out var closeProp))
                        {
                            if (closeProp.TryGetDouble(out double close))
                                closes.Add(close);
                        }
                    }
                }
            }
            catch { }
            return closes;
        }
    }
}
