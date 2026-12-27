import timeit

station_ids = [f"ST-{n:06d}" for n in range(100_000)]
id_set = set(station_ids)
needle = "ST-099999"  # the last element: worst case for a list scan

list_s = timeit.timeit(lambda: needle in station_ids, number=1_000)
set_s = timeit.timeit(lambda: needle in id_set, number=1_000)
print(f"list: {list_s / 1_000 * 1e6:9.3f} µs per lookup")
print(f" set: {set_s / 1_000 * 1e6:9.3f} µs per lookup")
print(f"the set is about {list_s / set_s:,.0f}x faster here")
