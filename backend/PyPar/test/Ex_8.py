def parallel_ok_3d_loop(n=100):
    result = 0.0
    for i in range(n):
        for j in range(n):
            for k in range(n):
                temp = (i + j + k) * (i - j + k)
                if temp > 0:
                    result += temp ** 0.5
    return result

