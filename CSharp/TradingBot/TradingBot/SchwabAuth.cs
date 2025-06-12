using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Net;
using System.Net.Http;
using System.Text;
using System.Text.Json;
using System.Threading.Tasks;

public class SchwabAuth
{
    private readonly string clientId;
    private readonly string clientSecret;
    private readonly string redirectUri;
    private string? accessToken;
    private string? refreshToken;

    public SchwabAuth(string clientId, string clientSecret, string redirectUri)
    {
        this.clientId = clientId;
        this.clientSecret = clientSecret;
        this.redirectUri = redirectUri;
    }

    public string BuildAuthUrl()
    {
        try
        {
            // Schwab engineer's working format: client_id first, then redirect_uri
            return $"https://api.schwabapi.com/v1/oauth/authorize?client_id={Uri.EscapeDataString(clientId)}&redirect_uri={Uri.EscapeDataString(redirectUri)}";
            //$"https://api.schwabapi.com/v1/oauth/authorize?client_id=exbPbBofkHE4u1g5hHfPAizRi4y0KJli&redirect_uri=https://127.0.0.1:5000/callback";
        }
        catch (Exception ex)
        {
            Console.WriteLine($"[ERROR] Failed to build auth URL: {ex.Message}");
            throw;
        }
    }

    public async Task<string?> ListenForCodeAsync(int port = 5000, string path = "/callback")
    {
        try
        {
            var listener = new HttpListener();
            var prefix = $"https://127.0.0.1:{port}{path}/";
            listener.Prefixes.Add(prefix);
            listener.Start();
            Console.WriteLine($"Listening for OAuth callback at {prefix}");
            var context = await listener.GetContextAsync();
            var code = context.Request.QueryString["code"];
            if (!string.IsNullOrEmpty(code))
            {
                await using var writer = new StreamWriter(context.Response.OutputStream);
                await writer.WriteAsync("Authorization code received! You can close this window.");
                context.Response.Close();
                listener.Stop();
                return code;
            }
            else
            {
                await using var writer = new StreamWriter(context.Response.OutputStream);
                await writer.WriteAsync("No authorization code found.");
                context.Response.Close();
                listener.Stop();
                Console.WriteLine("[ERROR] No authorization code found in the callback request.");
                return null;
            }
        }
        catch (HttpListenerException hlex)
        {
            Console.WriteLine($"[ERROR] HttpListener failed: {hlex.Message}");
            if (hlex.ErrorCode == 5)
            {
                Console.WriteLine(
                    "[EXPLANATION] Access denied. Try running your application as administrator or check your HTTPS certificate binding."
                );
            }
            else if (hlex.ErrorCode == 32)
            {
                Console.WriteLine(
                    "[EXPLANATION] Address already in use. Another process may be listening on this port."
                );
            }
            else
            {
                Console.WriteLine(
                    "[EXPLANATION] A network or listener error occurred. Check your certificate, port, and permissions."
                );
            }
            return null;
        }
        catch (Exception ex)
        {
            Console.WriteLine($"[ERROR] Exception in ListenForCodeAsync: {ex.Message}");
            Console.WriteLine(
                "[EXPLANATION] This may be due to a misconfigured redirect URI, missing certificate, or network issue."
            );
            return null;
        }
    }

    public async Task<bool> ExchangeCodeForTokenAsync(string code)
    {
        using var httpClient = new HttpClient();
        var authHeader = Convert.ToBase64String(Encoding.UTF8.GetBytes($"{clientId}:{clientSecret}"));
        httpClient.DefaultRequestHeaders.Authorization = new System.Net.Http.Headers.AuthenticationHeaderValue("Basic", authHeader);
        var response = await httpClient.PostAsync(
            "https://api.schwabapi.com/v1/oauth/token",
            new FormUrlEncodedContent(
                new Dictionary<string, string>
                {
                    { "grant_type", "authorization_code" },
                    { "code", code },
                    { "redirect_uri", redirectUri },
                }
            )
        );
        var content = await response.Content.ReadAsStringAsync();
        if (response.IsSuccessStatusCode)
        {
            var doc = JsonDocument.Parse(content);
            accessToken = doc.RootElement.GetProperty("access_token").GetString();
            refreshToken = doc.RootElement.GetProperty("refresh_token").GetString();
            Console.WriteLine("Access token: " + accessToken);
            Console.WriteLine("Refresh token: " + refreshToken);
            return true;
        }
        else
        {
            Console.WriteLine($"Token exchange failed: {response.StatusCode}\n{content}");
            if (content.Contains("invalid_client"))
            {
                Console.WriteLine(
                    "[EXPLANATION] The client ID or redirect URI is incorrect or does not match the Schwab app registration."
                );
            }
            else if (content.Contains("invalid_grant"))
            {
                Console.WriteLine(
                    "[EXPLANATION] The authorization code is invalid, expired, or already used. Try authenticating again."
                );
            }
            else if (content.Contains("unauthorized_client"))
            {
                Console.WriteLine(
                    "[EXPLANATION] The client is not authorized for this grant type or scope. Check your Schwab app settings."
                );
            }
            else
            {
                Console.WriteLine(
                    "[EXPLANATION] Check your client ID, redirect URI, code, and Schwab app configuration."
                );
            }
            return false;
        }
    }

    public async Task<bool> RefreshTokenAsync()
    {
        if (string.IsNullOrEmpty(refreshToken))
            throw new InvalidOperationException("No refresh token available.");
        using var httpClient = new HttpClient();
        var authHeader = Convert.ToBase64String(Encoding.UTF8.GetBytes($"{clientId}:{clientSecret}"));
        httpClient.DefaultRequestHeaders.Authorization = new System.Net.Http.Headers.AuthenticationHeaderValue("Basic", authHeader);
        var response = await httpClient.PostAsync(
            "https://api.schwabapi.com/v1/oauth/token",
            new FormUrlEncodedContent(
                new Dictionary<string, string>
                {
                    { "grant_type", "refresh_token" },
                    { "refresh_token", refreshToken! },
                    { "redirect_uri", redirectUri },
                }
            )
        );
        var content = await response.Content.ReadAsStringAsync();
        if (response.IsSuccessStatusCode)
        {
            var doc = JsonDocument.Parse(content);
            accessToken = doc.RootElement.GetProperty("access_token").GetString();
            refreshToken = doc.RootElement.GetProperty("refresh_token").GetString();
            Console.WriteLine("Refreshed access token: " + accessToken);
            return true;
        }
        else
        {
            Console.WriteLine($"Token refresh failed: {response.StatusCode}\n{content}");
            if (content.Contains("invalid_grant"))
            {
                Console.WriteLine(
                    "[EXPLANATION] The refresh token is invalid or expired. You may need to re-authenticate."
                );
            }
            else if (content.Contains("invalid_client"))
            {
                Console.WriteLine(
                    "[EXPLANATION] The client ID or redirect URI is incorrect or does not match the Schwab app registration."
                );
            }
            else
            {
                Console.WriteLine(
                    "[EXPLANATION] Check your refresh token, client ID, and Schwab app configuration."
                );
            }
            return false;
        }
    }

    public string? GetAccessToken() => accessToken;

    public string? GetRefreshToken() => refreshToken;
}
