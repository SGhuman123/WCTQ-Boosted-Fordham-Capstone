"""Calendar-quarter helpers. Quarters are written like 2024Q3."""


def split_quarter(q: str) -> tuple[int, int]:
    year = int(q[:4])
    n = int(q[-1])
    if q[4] != "Q" or n < 1 or n > 4:
        raise ValueError("quarter must look like 2024Q3, got " + q)
    return year, n


def quarter_end(q: str) -> str:
    year, n = split_quarter(q)
    ends = {1: "03-31", 2: "06-30", 3: "09-30", 4: "12-31"}
    return str(year) + "-" + ends[n]


def prev_quarter(q: str) -> str:
    year, n = split_quarter(q)
    if n == 1:
        return str(year - 1) + "Q4"
    return str(year) + "Q" + str(n - 1)


def year_ago(q: str) -> str:
    year, n = split_quarter(q)
    return str(year - 1) + "Q" + str(n)
