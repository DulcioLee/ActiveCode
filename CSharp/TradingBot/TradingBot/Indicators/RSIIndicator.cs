using System;
using System.Collections.Generic;
using System.Linq;

namespace TradingBot.Indicators
{
    public class RsiIndicator
    {
        /// <summary>
        /// Calculates the RSI for a series of closing prices.
        /// </summary>
        /// <param name="prices">List of closing prices, oldest to newest.</param>
        /// <param name="period">RSI lookback period (default 14).</param>
        /// <returns>The most recent RSI value, or null if not enough data.</returns>
        public double? Calculate(IList<double> prices, int period = 14)
        {
            if (prices == null || prices.Count < period + 1)
                return null;

            double gain = 0, loss = 0;
            // Calculate initial averages
            for (int i = 1; i <= period; i++)
            {
                double diff = prices[i] - prices[i - 1];
                if (diff > 0)
                    gain += diff;
                else
                    loss -= diff;
            }

            gain /= period;
            loss /= period;

            double rs = (loss == 0) ? double.PositiveInfinity : gain / loss;
            double rsi = 100 - (100 / (1 + rs));

            return rsi;
        }
    }
}
