using System;

public class Greeter
{
    public static string Greet(string name)
    {
        if (string.IsNullOrWhiteSpace(name))
        {
            return "Hello, stranger!";
        }
        return $"Hello, {name}!";
    }
}

Console.WriteLine(Greeter.Greet("Alice"));
Console.WriteLine(Greeter.Greet(""));
Console.WriteLine(Greeter.Greet(null));