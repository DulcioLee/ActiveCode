using System;
using System.Collections.Generic;
using System.Linq;

namespace TradingBot.Indicators
{
    public class VwapIndicator
    {
        /// <summary>
        /// Calculates the VWAP for the given price and volume data.
        /// Each entry represents one bar (typically 1 minute), oldest to newest.
        /// </summary>
        /// <param name="highs">List of high prices.</param>
        /// <param name="lows">List of low prices.</param>
        /// <param name="closes">List of closing prices.</param>
        /// <param name="volumes">List of volumes.</param>
        /// <returns>The latest VWAP value, or null if not enough data.</returns>
        public double? Calculate(
            IList<double> highs,
            IList<double> lows,
            IList<double> closes,
            IList<long> volumes)
        {
            int count = Math.Min(Math.Min(highs.Count, lows.Count), Math.Min(closes.Count, volumes.Count));
            if (count == 0) return null;

            double cumulativePV = 0;
            double cumulativeVolume = 0;

            for (int i = 0; i < count; i++)
            {
                double typicalPrice = (highs[i] + lows[i] + closes[i]) / 3.0;
                cumulativePV += typicalPrice * volumes[i];
                cumulativeVolume += volumes[i];
            }

            if (cumulativeVolume == 0) return null;
            return cumulativePV / cumulativeVolume;
        }
    }
}
