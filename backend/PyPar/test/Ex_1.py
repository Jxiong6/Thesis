import numpy as np

def parallel_ok_3d_loop(n=50):
    result = 0.0
    for i in range(n):
        for j in range(n):
            for k in range(n):
                result += (i + j + k) * 0.000001
    return result