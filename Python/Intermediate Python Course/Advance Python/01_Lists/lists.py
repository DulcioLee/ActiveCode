myList = ["apple", "banana", "cherry ", "orange", "kiwi", "melon", "mango"]

    
# Create a list of numbers and words
myList2 = [1, 2, 3, "apple", "banana", "cherry"]

# Print out the list using a for loop
#for item in myList2:
#    print(item)

# Print out the list using a while loop
i = 0   
while i < len(myList2):
    print(myList2[i])
    i += 1
    
# check is "banana" is in the list if not print "No, 'banana' is not in the list"
if "banana" in myList2:
    print("Yes, 'banana' is in the list")
else:
    print("No, 'banana' is not in the list")

# append "grape" to the list and print the list
myList2.append("grape")
print(myList2)

# remove "apple" from the list and print the list
myList2.remove("apple")
print(myList2)

# reverse the list and print the list
myList2.reverse()
print(myList2)

# sort the list in reverse order and print the list make sure that the list can be sorted before sorting it
# check if all items in the list are of the same type before sorting
if all(isinstance(item, type(myList2[0])) for item in myList2):
    myList2.sort(reverse=True)
    print(myList2)
else:
    print("The list contains items of different types and cannot be sorted.")
    
# if it contains any numbers multiply each number by 2 and print the list
if any(isinstance(item, (int, float)) for item in myList2):
    myList2 = [item * 2 if isinstance(item, (int, float)) else item for item in myList2]
    print(myList2)
    
# create a new list that will have 30 numbers that will all be a multiple of 3 and print the list
myList3 = [i * 3 for i in range(1, 31)]
print(myList3)

# no fuzz buzz the myList3 list and print the list
myList3 = ["fizzbuzz" if i % 3 == 0 and i % 5 == 0 else "fizz" if i % 3 == 0 else "buzz" if i % 5 == 0 else i for i in myList3]
print(myList3)

# create a Lists: ordered, mutable, allows duplicate elements.
myList4 = ["apple", "banana", "cherry", "apple"]    
print(myList4)