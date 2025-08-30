def test_4d_loop_py(n):
    result = 0.0
    for a in range(n):
        for b in range(n):
            for c in range(n):
                for d in range(n):
                    result += a + b + c + d
    return result