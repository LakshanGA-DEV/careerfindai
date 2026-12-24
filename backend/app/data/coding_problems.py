"""Coding practice. Submitted code runs in the visitor's own browser sandbox, never on the server."""

from dataclasses import dataclass

from app.data.coding_problems_more import MORE


@dataclass(frozen=True)
class CodingProblem:
    key: str
    skill: str
    level: int
    title: str
    statement: str
    constraints: tuple[str, ...]
    function: str
    starter: str
    examples: tuple[tuple[list, object], ...]  # shown to the candidate
    tests: tuple[tuple[list, object], ...]  # also run in the browser, inputs hidden until they fail
    time: str
    space: str
    approach: str
    solution: str


PROBLEMS: list[CodingProblem] = [
    CodingProblem(
        "two-sum", "dsa", 1, "Pair with a target sum",
        "Given a list of integers and a target, return the indices of the two different positions whose values add up to the target, smallest index first. Exactly one answer exists.",
        ("2 to 100,000 numbers", "Values fit in 32 bits", "Do not use the same position twice"),
        "pair_with_sum", "def pair_with_sum(numbers, target):\n    # Return [i, j] with i < j\n    pass\n",
        (([[4, 9, 1, 7], 11], [0, 3]), ([[3, 3], 6], [0, 1])),
        (([[-5, 2, 8, 12], 7], [0, 3]), ([[1, 2, 3, 4, 5], 9], [3, 4]), ([[0, 4, 3, 0], 0], [0, 3])),
        r"o\(n\)|linear", r"o\(n\)|linear|extra space|dictionary|hash",
        "Remember each value's index in a dictionary and look for the value that completes the pair. One pass, O(n) time and O(n) space.",
        "def pair_with_sum(numbers, target):\n    seen = {}\n    for i, value in enumerate(numbers):\n        if target - value in seen:\n            return [seen[target - value], i]\n        seen[value] = i\n",
    ),
    CodingProblem(
        "balanced-brackets", "dsa", 1, "Balanced brackets",
        "Return True when every bracket in the text is closed by the right type in the right order. Ignore every other character.",
        ("0 to 100,000 characters", "Brackets are (), [] and {}"),
        "is_balanced", "def is_balanced(text):\n    pass\n",
        ((["a(b[c]{d})"], True), (["(]"], False)),
        (([""], True), (["(("], False), (["}{"], False), (["([)]"], False)),
        r"o\(n\)|linear", r"o\(n\)|stack|linear",
        "Push opening brackets on a stack. Each closing bracket must match the top. The stack must be empty at the end. O(n) time and space.",
        "def is_balanced(text):\n    pairs = {')': '(', ']': '[', '}': '{'}\n    stack = []\n    for ch in text:\n        if ch in '([{':\n            stack.append(ch)\n        elif ch in pairs:\n            if not stack or stack.pop() != pairs[ch]:\n                return False\n    return not stack\n",
    ),
    CodingProblem(
        "longest-unique", "dsa", 2, "Longest run without repeats",
        "Return the length of the longest part of the text in which no character appears twice.",
        ("0 to 100,000 characters", "Upper and lower case are different"),
        "longest_unique", "def longest_unique(text):\n    pass\n",
        ((["abcabcbb"], 3), (["bbbb"], 1)),
        (([""], 0), (["pwwkew"], 3), (["abba"], 2), (["dvdf"], 3)),
        r"o\(n\)|linear", r"o\(\w+\)|set|dictionary|constant",
        "Slide a window and remember where each character was last seen. When a repeat is inside the window, move the start past it. O(n) time.",
        "def longest_unique(text):\n    last, start, best = {}, 0, 0\n    for i, ch in enumerate(text):\n        if last.get(ch, -1) >= start:\n            start = last[ch] + 1\n        last[ch] = i\n        best = max(best, i - start + 1)\n    return best\n",
    ),
    CodingProblem(
        "merge-ranges", "dsa", 2, "Merge overlapping bookings",
        "Given bookings as [start, end] pairs, merge the ones that overlap or touch, and return them sorted by start.",
        ("0 to 50,000 bookings", "start is never after end"),
        "merge_bookings", "def merge_bookings(bookings):\n    pass\n",
        (([[[1, 3], [2, 6], [8, 10]]], [[1, 6], [8, 10]]), ([[[1, 4], [4, 5]]], [[1, 5]])),
        (([[]], []), ([[[5, 6], [1, 2]]], [[1, 2], [5, 6]]), ([[[1, 10], [2, 3], [4, 5]]], [[1, 10]])),
        r"n ?log ?n", r"o\(n\)|linear|output",
        "Sort by start, then extend the last merged booking while the next one begins before it ends. Sorting dominates: O(n log n).",
        "def merge_bookings(bookings):\n    merged = []\n    for start, end in sorted(bookings):\n        if merged and start <= merged[-1][1]:\n            merged[-1][1] = max(merged[-1][1], end)\n        else:\n            merged.append([start, end])\n    return merged\n",
    ),
    CodingProblem(
        "count-islands", "dsa", 2, "Count the islands",
        "A grid contains 1 for land and 0 for water. Return how many separate islands there are. Land connects up, down, left and right.",
        ("Up to 300 by 300 cells", "The grid may be empty"),
        "count_islands", "def count_islands(grid):\n    pass\n",
        (([[[1, 1, 0], [0, 0, 0], [0, 1, 1]]], 2), ([[[1, 0, 1]]], 2)),
        (([[]], 0), ([[[1, 1], [1, 1]]], 1), ([[[1, 0], [0, 1]]], 2)),
        r"rows|cells|m ?[*x×] ?n|o\(n\)|o\(mn\)", r"rows|cells|stack|queue|visited|m ?[*x×] ?n|recurs",
        "Scan the grid. When you meet unvisited land, count it and flood fill the whole island with a stack or queue. Every cell is visited a constant number of times. Each cell is visited once, so time and space are O(rows x columns).",
        "def count_islands(grid):\n    seen, count = set(), 0\n    for r, row in enumerate(grid):\n        for c, cell in enumerate(row):\n            if not cell or (r, c) in seen:\n                continue\n            count += 1\n            stack = [(r, c)]\n            seen.add((r, c))\n            while stack:\n                y, x = stack.pop()\n                for ny, nx in ((y+1, x), (y-1, x), (y, x+1), (y, x-1)):\n                    if 0 <= ny < len(grid) and 0 <= nx < len(row) and grid[ny][nx] and (ny, nx) not in seen:\n                        seen.add((ny, nx))\n                        stack.append((ny, nx))\n    return count\n",
    ),
    CodingProblem(
        "min-coins", "dsa", 3, "Fewest coins",
        "Given coin values and an amount, return the smallest number of coins that adds up to it, or -1 when that is impossible. Each coin can be used many times.",
        ("1 to 12 coin values", "Amount from 0 to 10,000"),
        "fewest_coins", "def fewest_coins(coins, amount):\n    pass\n",
        (([[1, 2, 5], 11], 3), ([[2], 3], -1)),
        (([[1], 0], 0), ([[1, 3, 4], 6], 2), ([[5, 7], 1], -1)),
        r"amount|coins ?[*x×]|o\(\w+ ?[*x×]? ?\w+\)", r"amount|o\(n\)|array",
        "Greedy fails for coins 1, 3, 4 and amount 6. Build answers from 0 upwards: best[a] is one more than the smallest best[a - coin]. O(amount x coins) time.",
        "def fewest_coins(coins, amount):\n    best = [0] + [float('inf')] * amount\n    for a in range(1, amount + 1):\n        for coin in coins:\n            if coin <= a:\n                best[a] = min(best[a], best[a - coin] + 1)\n    return best[amount] if best[amount] != float('inf') else -1\n",
    ),
]

PROBLEMS += [CodingProblem(*fields) for fields in MORE]
PROBLEM_BY_KEY = {p.key: p for p in PROBLEMS}
