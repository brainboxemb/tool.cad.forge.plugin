def calculate(width, height):
    return width * height

assert calculate(60, 40) == 2400
assert [x * 2 for x in range(4)] == [0, 2, 4, 6]
assert {"length": 60, "width": 40}["width"] == 40
try:
    raise ValueError("fixed probe")
except ValueError as error:
    assert str(error) == "fixed probe"
else:
    raise AssertionError("exception not caught")
