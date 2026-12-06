def is_prime(n):
    if n < 2:
        return False
    for i in range(2, int(n**0.5) + 1):
        if n % i == 0:
            return False
    return True

# Write prime numbers to the file
with open("prime.txt", "w") as f:
    for num in range(1, 31):
        if is_prime(num):
            f.write(f"{num}\n")

# Read using read()
print("Output using read():")
with open("prime.txt", "r") as f:
    print(f.read())

# Read using readline()
print("Output using readline():")
with open("prime.txt", "r") as f:
    line = f.readline()
    while line:
        print(line.strip())
        line = f.readline()

print("Output using readlines():")
with open("prime.txt", "r") as f:
    lines = f.readlines()
    for line in lines:
        print(line.strip())