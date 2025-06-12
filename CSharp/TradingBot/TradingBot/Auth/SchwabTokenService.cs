using System;
using System.Collections.Generic;
using System.Net.Http;
using System.Threading.Tasks;
using System.Net.Http.Headers;

namespace TradingBot.Auth
{
    public class SchwabTokenService
    {
        public class TokenResponse
        {
            public string? access_token { get; set; }
            public string? refresh_token { get; set; }
            public int expires_in { get; set; }
            public string? token_type { get; set; }
        }

        public static async Task<TokenResponse> ExchangeAuthorizationCodeAsync(
            string clientId,
            string clientSecret,
            string code,
            string redirectUri)
        {
            using var client = new HttpClient();
            var values = new Dictionary<string, string>
            {
                { "grant_type", "authorization_code" },
                { "code", code },
                { "redirect_uri", redirectUri },
                { "client_id", clientId },
                { "client_secret", clientSecret },
            };
            var content = new FormUrlEncodedContent(values);
            var response = await client.PostAsync(
                "https://api.schwabapi.com/v1/oauth/token",
                content
            );
            var responseString = await response.Content.ReadAsStringAsync();
            if (!response.IsSuccessStatusCode)
                throw new Exception(
                    $"Token exchange failed: {response.StatusCode} - {responseString}"
                );
            var tokenResponse = System.Text.Json.JsonSerializer.Deserialize<TokenResponse>(
                responseString,
                new System.Text.Json.JsonSerializerOptions { PropertyNameCaseInsensitive = true }
            );
            Console.WriteLine(
                "[DEBUG] SchwabTokenService access_token: " + tokenResponse?.access_token
            );
            Console.WriteLine(
                "[DEBUG] SchwabTokenService refresh_token: " + tokenResponse?.refresh_token
            );
            if (tokenResponse == null || string.IsNullOrEmpty(tokenResponse.access_token))
                throw new Exception("[ERROR] No access_token returned from Schwab token exchange!");
            return tokenResponse;
        }
    }
}
