import numpy as np
def not_parallel_dp(n=100):
    dp = np.zeros((n,))
    for i in range(n):
        for j in range(i):  # 内层依赖 i
            dp[i] += dp[j]
    return dp