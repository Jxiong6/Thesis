import numpy as np

def matmul_py(X, Y):
    N = X.shape[0]
    C = np.zeros((N, N))
    for i in range(N):
        for j in range(N):
            for k in range(N):
                C[i, j] += X[i, k] * Y[k, j]
    return C