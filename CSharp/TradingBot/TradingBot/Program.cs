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

            // Call the high-level screener processing method (all logic and config is outside Program.cs)
            await bot.ProcessScreenersAndAnalyzeSymbolsAsync(
                TradingBot.DefaultScreeners.ScreenerIds
            );

            // If you want to keep the console open after stopping the loop, uncomment:
            // Console.ReadLine();
        }
        catch (Exception ex)
        {
            Console.WriteLine($"[FATAL ERROR] {ex.Message}\n{ex.StackTrace}");
        }
    }
}
