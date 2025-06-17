using System;
using System.Collections.Generic;
using System.Linq;

namespace TradingBot.Filters
{
    /// <summary>
    /// Filters stocks based on average daily volume.
    /// </summary>
    public static class VolumeFilter
    {
        /// <summary>
        /// Returns true if the symbol passes the minimum volume filter.
        /// </summary>
        /// <param name="volumes">List of daily volumes (oldest to newest).</param>
        /// <param name="minAverageVolume">Minimum average volume required.</param>
        /// <param name="period">Number of days to use for the average (default 20).</param>
        /// <returns>True if average volume >= minAverageVolume, false otherwise.</returns>
        public static bool PassesFilter(IList<long> volumes, long minAverageVolume, int period = 20)
        {
            if (volumes == null || volumes.Count < period)
                return false; // Not enough data

            double averageVolume = volumes.Skip(volumes.Count - period).Take(period).Average();

            return averageVolume >= minAverageVolume;
        }
    }
}
