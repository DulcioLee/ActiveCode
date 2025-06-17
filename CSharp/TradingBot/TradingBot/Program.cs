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
            var clientId = TradingBot.Secrets.ClientId;
            var clientSecret = TradingBot.Secrets.ClientSecret;
            var redirectUri = TradingBot.Secrets.RedirectUri;

            var auth = new SchwabAuth(clientId, clientSecret, redirectUri);

            var openAiApiKey = Environment.GetEnvironmentVariable("OPENAI_API_KEY") ?? TradingBot.Secrets.OpenAIApiKey;
            var sentimentAnalyzer = new SentimentAnalyzer(openAiApiKey);
            var bot = new TradingBotService(auth, sentimentAnalyzer);
            if (!await bot.AuthenticateAsync())
                return;

            // Test all screeners and print debug output and summary
            await bot.TestScreenersAndPrintSummaryAsync(TradingBot.DefaultScreeners.ScreenerIds);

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
