using System;
using System.Collections.Generic;
using System.Linq;

namespace TradingBot.Indicators
{
    public static class SMAIndicator
    {
        /// <summary>
        /// Calculates the simple moving average for the given prices and period.
        /// </summary>
        public static double Calculate(IList<double> prices, int period)
        {
            if (prices == null || prices.Count < period)
                return 0;
            return prices.Skip(prices.Count - period).Take(period).Average();
        }
    }
}
