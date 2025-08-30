import numpy as np

def parallel_write_array(n=100):
    arr = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            arr[i][j] = i + j
    return arr