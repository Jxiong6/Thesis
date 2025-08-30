def vector_norm(n=5000):
    total = 0.0
    for i in range(n):
        total += ((i * 0.001) ** 2)
    return total ** 0.5