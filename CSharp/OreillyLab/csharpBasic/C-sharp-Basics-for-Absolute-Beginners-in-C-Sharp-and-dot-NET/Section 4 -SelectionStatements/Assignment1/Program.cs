using System;

namespace Assignment1
{
    class Program
    {
        static void Main(string[] args)
        {
            // Write C# code snippet to read an integer and print it if it is divisble by 3.
            // Note that you can use int.Parse(string) function to convert a string to integer.

            // TODO.
            Console.WriteLine("Please enter an integer: ");
            string input = Console.ReadLine();
            int number = int.Parse(input);

            if (number % 3 == 0)
            {
                Console.WriteLine($"The number {number} is divisible by 3.");
            }
            else
            {
                Console.WriteLine($"The number {number} is not divisible by 3.");
            }
        }
    }
}
