from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from ledger import race, submit

times = []
with TemporaryDirectory() as root:
    for i in range(10):
        path = f"{root}/{i}.db"
        submit(path, "demo", "draft")
        start = perf_counter()
        assert race(path, 32) == 1
        times.append(1000 * (perf_counter() - start))
print(
    f"10 races, 32 requests each, one winner per race. Median batch time {median(times):.2f} ms."
)
