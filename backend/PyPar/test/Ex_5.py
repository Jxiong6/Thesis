def cube(x):
    return x * x * x

def compute_cubes():
    data = [1, 2, 3, 4, 5]
    total = 0
    results = []
    for x in data:
        val = cube(x)
        results.append(val)
        total += val
    print("Total cubes:", total)
    return results, total