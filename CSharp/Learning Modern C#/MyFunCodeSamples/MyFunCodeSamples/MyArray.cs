

namespace MyFunCodeSamples
{
    public class MyArray
    {
        public IEnumerable<int> SomeArrayStuff()
        {
            var myArray = new[]
            {
                1, 2, 4, 8, 16, 32, 54, 64, 128, 256, 512, 1024
            };

            
            return myArray.ToList();
        }
    }
}