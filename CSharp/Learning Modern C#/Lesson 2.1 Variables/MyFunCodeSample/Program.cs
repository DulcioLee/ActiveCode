

var myNumber = new int[]
{
    1,
    2,
    3,
    18,
    58,
};

Console.WriteLine(myNumber);
Console.WriteLine(myNumber.GetType());

public class MyFunctions
{
    private MyFunctions<int, int, int> MyPrivateAdd = 
        (int x, int y) => x + y;
    public int Add(int a, int b)
    {
        return MyPrivateAdd(a, b);
    }
}