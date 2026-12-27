readings = ["83.8", "120.4", "78.1"]

iterator = iter(readings)  # calls readings.__iter__()
while True:
    try:
        value = next(iterator)  # calls iterator.__next__()
    except StopIteration:  # the iterator is exhausted
        break
    print(float(value))
