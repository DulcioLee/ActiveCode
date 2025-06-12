using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;

namespace TradingBot.Indicators
{
    public class SMAIndicator
    {
        /// <summary>
        /// Calculates the simple moving average for the given prices.
        /// </summary>
        public double Calculate(IList<double> prices)
        {
            if (prices == null || prices.Count == 0)
                return 0;
            return prices.Average();
        }
    }
}