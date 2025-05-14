using System;

namespace MyFunCodeSamples
{
    public class MyFunctions
    {
        private Func<int, int, int> MyPrivateAdd = (a, b) => a + b;
        private Func<int, int, int> MyPrivateSubtract = (a, b) => a - b;
        private Func<int, int, int> MyPrivateMultiply = (a, b) => a * b;
        private Func<int, int, int> MyPrivateDivide = (a, b) => a / b;

        private Action<int> MyPrivateReportNumber = a => Console.WriteLine($"The number is: {a}");
        
        // This code defines a class with private functions for basic arithmetic operations.
        // The functions are defined using lambda expressions and are assigned to private variables.

        public int Add(int a, int b) => MyPrivateAdd(a, b);
        public int Subtract(int a, int b) => MyPrivateSubtract(a, b);
        public int Multiply(int a, int b) => MyPrivateMultiply(a, b);
        public int Divide(int a, int b) => MyPrivateDivide(a, b);
        

        public void ReportNumber(int a)
        {
            MyPrivateReportNumber(a);
        }
    }
}
   
