# create a tuple ordered, immutable, allows duplicate elements.
myTuple = ("apple", "banana", "cherry", "apple")
print(myTuple)
# create a tuple of numbers and words
myTuple2 = (1, 2, 3, "apple", "banana", "cherry")
print(myTuple2) 

# create a tuple from a list and print the tuple
myList = ["apple", "banana", "cherry", "apple"] 
myTuple3 = tuple(myList)
print(myTuple3)

# create a variable that will hold a tuble with a mix of numbers and words and print the variable
myTuple4 = (1, "apple", 2, "banana", 3, "cherry")

# now print a splice of the tuple for the first item
print(myTuple4[0])

# can i create a tuple like this "myTuple5 = tuple(["apple", "banana", "cherry"]) and print the tuple
myTuple5 = tuple(["apple", "banana", "cherry"])
# I want it to print the first item of the tuple and save it to a variable called firstItem and print the variable
firstItem = myTuple5[0]
print(firstItem)

#now loop through the tuple and print each item
for item in myTuple5:
    print(item)