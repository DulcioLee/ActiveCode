"""
# Tuples in Python

---

**Tuples** are ordered, immutable collections that allow duplicate elements.

- Ordered: The items have a defined sequence.
- Immutable: Once created, the tuple cannot be changed.
- Allow duplicates: Items can repeat.

## Common Operations
- Creation
- Indexing
- Slicing
- Looping
- Membership test
- Length/count/index methods
"""

# Section 1: Creating a tuple with duplicate elements
# This tuple contains strings and demonstrates that tuples allow duplicates.
myTuple = ("apple", "banana", "cherry", "apple")
print("myTuple:", myTuple)

# Section 2: Creating a tuple with mixed types
# Tuples can contain numbers and strings together.
myTuple2 = (1, 2, 3, "apple", "banana", "cherry")
print("myTuple2:", myTuple2)

# Section 3: Creating a tuple from a list
# The tuple() constructor converts a list to a tuple.
myList = ["apple", "banana", "cherry", "apple"]
myTuple3 = tuple(myList)
print("myTuple3 (from list):", myTuple3)

# Section 4: Tuple with mixed types (numbers and words)
# Demonstrates tuples can hold different data types.
myTuple4 = (1, "apple", 2, "banana", 3, "cherry")
print("myTuple4:", myTuple4)

# Section 5: Accessing the first item (indexing)
# Indexing starts at 0. This prints the first element.
print("First item of myTuple4:", myTuple4[0])

# Section 6: Creating a tuple from a list using tuple()
# Shows another way to create a tuple.
myTuple5 = tuple(["apple", "banana", "cherry"])
print("myTuple5:", myTuple5)

# Section 7: Accessing and saving the first item
# Assigns the first item to a variable and prints it.
firstItem = myTuple5[0]
print("firstItem:", firstItem)

# Section 8: Looping through the tuple
# Iterates over each item and prints it.
print("Looping through myTuple5:")
for item in myTuple5:
    print(item)

# Section 9: Membership test
# Checks if 'Max' is in the tuple and prints a verbose result.
if "Max" in myTuple5:
    print("Yes, 'Max' is in the tuple")
else:
    print("No, 'Max' is not in the tuple")

# Section 10: Length of the tuple
# Uses len() to find the number of items.
print("Length of myTuple5:", len(myTuple5))

# Section 11: Counting occurrences
# count() returns the number of times a value appears.
count_a = myTuple5.count("a")
print(f"The letter 'a' appears {count_a} times in the tuple.")

# Section 12: Finding index of an item
# index() returns the first index of a value, raises ValueError if not found.
index_banana = myTuple5.index("banana")
print(f"The index of 'banana' in the tuple is {index_banana}.")

# Section 13: Slicing tuples
# Slicing extracts a portion of the tuple: tuple[start:stop:step]
# Example: Get the first two items (indices 0 and 1)
slice_example = myTuple5[0:2]
print(f"The first two items of the tuple are {slice_example}.")

# Section 14: Indexing with negative numbers
# Negative indexing (-1) gets the last item.
last_item = myTuple5[-1]
print(f"The last item of the tuple is '{last_item}'.")


# can I compare a tuple to a list?
# Yes, but they are different types. A tuple is immutable, while a list is mutable. Comparing them directly will return False.
myList2 = ["apple", "banana", "cherry"]
print("Comparing tuple to list:", myTuple5 == myList2)

# compare the it using the size of the tuple and list make sure to print the size of the tuple and list as well
print("Length of myTuple5:", len(myTuple5))
print("Length of myList2:", len(myList2))

print("Comparing lengths of tuple and list:", len(myTuple5) == len(myList2))

# create a tuple with more then 8 items and use a lambda function to multiply each item by 2 and print the result
myTuple6 = (1, 2, 3, 4, 5, 6, 7, 8, 9)
multiply_by_2 = lambda x: x * 2
result = tuple(map(multiply_by_2, myTuple6))
print("Result of multiplying each item by 2:", result)

# explain this "evens = [n for n in numbers if n % 2 == 0]" and give me another example of a list comprehension that creates a list of squares of numbers from 1 to 10
# The line "evens = [n for n in numbers if n % 2 == 0]" is a list comprehension that creates a new list called 'evens' by iterating over each number 'n' in the 'numbers' list and including it in the 'evens' list only if it is even (i.e., if n % 2 == 0).
# Another example: Create a list of squares of numbers from 1 to 10
squares = [n**2 for n in range(1, 11)]
print("Squares of numbers from 1 to 10:", squares)

def hero(moveright):
    print("The hero moves right")