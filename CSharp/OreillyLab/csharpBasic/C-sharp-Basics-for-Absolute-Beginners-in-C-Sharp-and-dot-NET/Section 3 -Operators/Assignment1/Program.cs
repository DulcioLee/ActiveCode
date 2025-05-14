using System;

namespace Assignment1
{
    class Program
    {
        static void Main(string[] args)
        {
            // Write a C# program to calculate (a-b)^2 by reading the values of a and b from the console. 
            // For eg., 
            //    (5-3)^2 = 4
            //    (10-6)^2 = 16
            // Note: The formula of (a-b)^2 = (a x a) + (b x b) - (2 x a x b)
                
            // TODO.
            Console.WriteLine("Enter the value of a: ");
            int a = Convert.ToInt32(Console.ReadLine());
            Console.WriteLine("Enter the value of b: ");
            int b = Convert.ToInt32(Console.ReadLine());

            int result = (a * a) + (b * b) - (2 * a * b);
            Console.WriteLine($"The result of (a-b)^2 is: {result}");

        }
    }
}
