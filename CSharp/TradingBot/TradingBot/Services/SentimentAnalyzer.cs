using System;
using System.Net.Http;
using System.Text;
using System.Text.Json;
using System.Threading.Tasks;

namespace TradingBot.Services
{
    public class SentimentAnalyzer
    {
        private readonly string apiKey;
        private static readonly HttpClient httpClient = new HttpClient();
        private static bool quotaExceeded = false;

        public SentimentAnalyzer(string openAiApiKey)
        {
            apiKey = openAiApiKey;
        }

        public async Task<double?> GetSentimentAsync(string headline)
        {
            if (quotaExceeded)
            {
                // Optionally log: Console.WriteLine("[SentimentAnalyzer] Skipping sentiment analysis due to quota exceeded.");
                return null;
            }
            try
            {
                var request = new HttpRequestMessage(
                    HttpMethod.Post,
                    "https://api.openai.com/v1/completions"
                );
                request.Headers.Clear();
                request.Headers.Add("Authorization", $"Bearer {apiKey}");
                var prompt =
                    $"Rate the sentiment of this headline from -1 (very negative) to 1 (very positive). Just return a single number:\n\"{headline}\"";
                var requestBody = new
                {
                    model = "gpt-3.5-turbo-instruct",
                    prompt = prompt,
                    max_tokens = 4,
                };
                var json = JsonSerializer.Serialize(requestBody);

                request.Content = new StringContent(json, Encoding.UTF8, "application/json");

                var response = await httpClient.SendAsync(request);
                var result = await response.Content.ReadAsStringAsync();
                if (!response.IsSuccessStatusCode)
                {
                    if (result.Contains("quota", StringComparison.OrdinalIgnoreCase))
                    {
                        quotaExceeded = true;
                        Console.WriteLine("[SentimentAnalyzer] OpenAI quota exceeded. Skipping further sentiment analysis.");
                    }
                    Console.WriteLine($"[SentimentAnalyzer] OpenAI API error: {response.StatusCode} {result}");
                    return null;
                }
                Console.WriteLine($"[SentimentAnalyzer] OpenAI API raw response: {result}");
                using var doc = JsonDocument.Parse(result);
                var choices = doc.RootElement.GetProperty("choices");
                if (choices.GetArrayLength() == 0)
                {
                    Console.WriteLine("[SentimentAnalyzer] No choices returned in response.");
                    return null;
                }
                var sentimentStr = choices[0].GetProperty("text").GetString();
                Console.WriteLine($"[SentimentAnalyzer] Extracted sentiment string: '{sentimentStr}'");
                if (double.TryParse(sentimentStr, out double sentimentScore))
                    return sentimentScore;
            }
            catch (Exception ex)
            {
                Console.WriteLine($"[SentimentAnalyzer] Exception: {ex.Message}");
            }
            return null;
        }
    }
}
