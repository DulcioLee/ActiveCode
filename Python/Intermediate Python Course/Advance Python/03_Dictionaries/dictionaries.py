# create a dictionary with Key-Value pairs, Unordered, Mutable, No duplicates
myDict = {
    "name": "John",
    "age": 30,
    "city": "New York"
}       

print("myDict:", myDict)

value = myDict["name"]
print("value:", value)

myDict["email"] = "eelnice@gmail.com"
print("myDict after adding email:", myDict)

del myDict["age"]
print("myDict after deleting age:", myDict)

# when do I use pop() vs del?
# pop() removes the specified key and returns its value, while del simply removes the key-value

# find if a key is in the dictionary if "name" in myDict: print the value of the key if it exists, otherwise print a message that it does not exist
if "name" in myDict:
    print("Yes, 'name' is a key in the dictionary")
    print("Value of 'name':", myDict["name"])
else:
    print("No, 'name' is not a key in the dictionary")
    
# try and except block to find if a key is in the dictionary and print the value of the key if it exists, otherwise print a message that it does not exist
try:
    print("Value of 'name':", myDict["name"])
except KeyError:
    print("No, 'name' is not a key in the dictionary")
    
# lets loop through the dictionary and print the keys and values
print("Looping through myDict:")
for key, value in myDict.items():
    print(f"Key: {key}, Value: {value}")
    
# create a dictionary with more than 8 items and use a lambda function to multiply each value by 2 and print the result
myDict2 = {
    "a": 1,
    "b": 2,
    "c": 3,
    "d": 4,
    "e": 5,
    "f": 6,
    "g": 7,
    "h": 8,
    "i": 9
}

# use a lambda function to multiply each value by 2
myDict2 = {key: (lambda x: x * 2)(value) for key, value in myDict2.items()}
print("myDict2 after multiplying values by 2:", myDict2)    