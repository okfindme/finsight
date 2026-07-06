def divide(a, b):
    return a / b

def try_or_default(func , default):
    def wrapper(*args , **kwargs):
        try:
            return func(*args , **kwargs)
        except Exception:
            return default
        
    return wrapper

safe_divide = try_or_default(divide, "cannot divide")

print(safe_divide(10, 2))    # should print: 5.0
print(safe_divide(10, 0))    # should print: cannot divide
print(safe_divide(10, "x"))  # should print: cannot divide