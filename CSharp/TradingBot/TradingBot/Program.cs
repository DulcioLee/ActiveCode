using System;
using System.Threading.Tasks;
using TradingBot.Services;

class Program
{
    static async Task Main()
    {
        try
        {
            // Schwab credentials
            const string clientId = TradingBot.Secrets.ClientId;
            const string clientSecret = TradingBot.Secrets.ClientSecret;
            const string redirectUri = TradingBot.Secrets.RedirectUri;

            var auth = new SchwabAuth(clientId, clientSecret, redirectUri);
            var bot = new TradingBotService(auth);
            if (!await bot.AuthenticateAsync())
                return;

            await bot.PrintAccountsAsync();
            await bot.PrintMarketMoversAsync();

            // Run and print the result of the BasicMovingAverageStrategy for AAPL with Schwab-supported periods
            await bot.PrintMovingAverageTradeSignalAsync(
                "AAPL",
                fastPeriod: 5,
                slowPeriod: 10,
                rsiPeriod: 5
            );

            // Keep the console open for user review
            Console.ReadLine();
        }
        catch (Exception ex)
        {
            Console.WriteLine($"[FATAL ERROR] {ex.Message}\n{ex.StackTrace}");
        }
    }
}
