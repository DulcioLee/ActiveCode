using System;

namespace Chap5Part2.Program
{
    class Name {
        private string first, middle, last;
        public Name(string first, string middle, string last) {
            this.first = first;
            this.middle = middle;
            this.last = last;
        }
        public string toString() {
            return first + " " + middle + " " + last;
        }
    }
    class Program
    {
        static void Main(string[] args)
        {       
            Name name = new Name("Lee", "C", "Dulcio");
            Console.WriteLine(name.toString());
        }
    }
}

