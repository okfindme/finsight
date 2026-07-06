from langchain_core.tools import tool

@tool
def add_numbers (a:int , b :int )-> str :
    """
    use this function we wanna add two number - a and b , you will get a and b from the parameter
    """
    return str(a+b)

print(add_numbers.name)
print(add_numbers.description)
print(add_numbers.invoke({"a": 3, "b": 5}))