using System;
using System.Threading.Tasks;

Console.WriteLine("Starting asynchronous task...");

// Start an async method. It returns a Task<string> immediately without blocking.
Task<string> readDataTask = ReadDataAsync();

// You can do other work here while ReadDataAsync is running.
Console.WriteLine("Doing other work while data is being read...");

// Await the completion of the async task.
string result = await readDataTask;
Console.WriteLine($"Result: {result}");

// Define the async method globally.
static async Task<string> ReadDataAsync()
{
    // Simulate a delay of 2 seconds, as if reading data from a file or network.
    await Task.Delay(2000);
    return "Data read successfully!";
}
