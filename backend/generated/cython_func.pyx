# cython: boundscheck=False, wraparound=False
from cython.parallel import prange, threadid, parallel
from libc.math cimport sqrt
import numpy as np
cimport numpy as np

def cython_func(int n):
    cdef int num_threads = 4
    cdef np.ndarray[np.double_t, ndim=1] local_sums = np.zeros(num_threads, dtype=np.float64)

    cdef int i, tid
    cdef double x

    with nogil, parallel(num_threads=num_threads):
        tid = threadid()
        for i in prange(n, schedule="static"):


    return local_sums.sum() ** 0.5
