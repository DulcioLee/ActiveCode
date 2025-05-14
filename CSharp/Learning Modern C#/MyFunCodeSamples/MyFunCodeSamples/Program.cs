using System;
using MyFunCodeSamples;
using System.Collections.Generic;
using System.Linq;

var myNumber = 45ul;
var myNumbers = new []
{
    1, 
    4,
    8,
    16,
    32
};

Console.WriteLine("My numbers are:");
foreach (var number in myNumbers)
{
    Console.WriteLine(number);
}

MyFunctions myFunctions = new MyFunctions();
Console.WriteLine($"The sum of {myNumbers[0]} and {myNumbers[1]} is: {myFunctions.Add(myNumbers[0], myNumbers[1])}");
Console.WriteLine($"The difference of {myNumbers[3]} and {myNumbers[2]} is: {myFunctions.Subtract(myNumbers[3], myNumbers[2])}");
Console.WriteLine($"The product of {myNumbers[4]} and {myNumbers[0]} is: {myFunctions.Multiply(myNumbers[4], myNumbers[0])}");
Console.WriteLine($"The quotient of {myNumbers[3]} and {myNumbers[2]} is: {myFunctions.Divide(myNumbers[3], myNumbers[2])}");
Console.WriteLine($"The number is: {myNumber}");

MyArray myArray = new MyArray();
var someArrayStuff = myArray.SomeArrayStuff();
foreach (var number in someArrayStuff)
{
    Console.WriteLine($"The number is: {number}");
}
