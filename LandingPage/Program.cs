/* var builder = WebApplication.CreateBuilder(args);
var app = builder.Build();

app.MapGet("/", () => "Hello World!");

app.Run(); */



var builder = WebApplication.CreateBuilder(args);
var app = builder.Build();

app.MapGet("/", () => Results.Content(
    "<h1>Welcome to gorillac.net</h1><p>Your ASP.NET Core server is running!</p><p>Lets hope this works!</p>",
    "text/html"));

app.Run("http://0.0.0.0:5000");
