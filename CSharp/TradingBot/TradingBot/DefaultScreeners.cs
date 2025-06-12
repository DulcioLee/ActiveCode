namespace TradingBot
{
    /// <summary>
    /// Provides default screener IDs for the trading bot.
    /// </summary>
    public static class DefaultScreeners
    {
        public static readonly string[] ScreenerIds = new[]
        {
            "$DJI",
            "$COMPX",
            "$SPX",
            "NYSE",
            "NASDAQ",
            "OTCBB",
            "INDEX_ALL",
            "EQUITY_ALL",
            "OPTION_ALL",
            "OPTION_PUT",
            "OPTION_CALL",
        };
    }
}
