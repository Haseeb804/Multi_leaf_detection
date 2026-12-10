"""LeafCare backend package initialization."""

import os


# Avoid OpenBLAS trying to create one worker per reported CPU core in constrained
# Windows/container environments before the inference semaphore can take effect.
for _thread_variable in (
    "OPENBLAS_NUM_THREADS",
    "OMP_NUM_THREADS",
    "MKL_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
):
    os.environ[_thread_variable] = "1"

del _thread_variable