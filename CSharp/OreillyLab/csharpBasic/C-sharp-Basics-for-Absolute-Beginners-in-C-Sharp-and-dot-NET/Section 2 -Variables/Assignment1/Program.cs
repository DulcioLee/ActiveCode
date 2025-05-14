using System;

namespace Assignment1
{
    class Program
    {
        static void Main(string[] args)
        {
            // Exercise 1
            // Write C# code snippet to declare a character and assign value 'C'. 
            // Print the same to the Console.
            char character = 'C';
            Console.WriteLine(character);



            // Exercise 2
            // Write C# code snippet to read a name as string from console
            // and print "Hello, " along with the name to the Console.
            string firstName;
            Console.Write("What is your first name? ");
            firstName = Console.ReadLine();
            Console.WriteLine("Hello, " + firstName);
            
            

            // Exercise 3
            // Rewrite the solution of Exercise 2 to use string interpolation ('$')
            // to combine two strings instead of using the '+' symbol. 
            string fName;
            System.Console.WriteLine("What is your first name? ");
            fName = Console.ReadLine();
            Console.WriteLine($"Hello, {fName}");
           


        }
    }
}
