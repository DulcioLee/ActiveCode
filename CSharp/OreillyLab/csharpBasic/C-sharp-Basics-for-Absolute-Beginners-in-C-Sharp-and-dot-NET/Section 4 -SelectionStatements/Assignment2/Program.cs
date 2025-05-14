using System;

namespace Assignment2
{
    class Program
    {
        static void Main(string[] args)
        {
            // Assume a variable phonePrice of type integer holding the price of a phone in dollars.
            // Write a sequence of C# selection statements to print “budget” or “mid-range” or “high end”  based on the 
            // price range of the phone - less than 300, between 300 and 800, and more than 800 - respectively

            // TODO.
            
            int phonePrice = 0; // Initialize the phone price variable
            switch (phonePrice)
            {
                case int n when (n < 300):
                    Console.WriteLine("budget");
                    break;
                case int n when (n >= 300 && n <= 800):
                    Console.WriteLine("mid-range");
                    break;
                case int n when (n > 800):
                    Console.WriteLine("high end");
                    break;
                default:
                    Console.WriteLine("Invalid price range");
                    break;
            }

            // Read the input from the console
            string input = Console.ReadLine(); m,l.l/.  b n

        }
    }
}
