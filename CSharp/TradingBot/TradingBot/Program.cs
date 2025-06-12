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

            // Example: check for market movers for any symbol (user can change this symbol)
            string userSymbol = "$DJI"; // Change this to any Schwab-supported symbol, e.g. "AAPL", "$SPX.X", etc.
            await bot.PrintMarketMoversRawJsonAsync(userSymbol);

            // Keep the console open for user review
            Console.ReadLine();
        }
        catch (Exception ex)
        {
            Console.WriteLine($"[FATAL ERROR] {ex.Message}\n{ex.StackTrace}");
        }
    }
}
