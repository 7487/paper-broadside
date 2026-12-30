"""三种节点，无相邻重复。可选参数为指定版本的 utils.py。"""
import hashlib
import heapq
import itertools
import sys
from collections import Counter, defaultdict
from pathlib import Path


def counts(path):
    visits = Counter(path)
    first = next((x for j, x in enumerate(path) if x in path[:j]), None)
    return max(visits.values()) - 1, visits[first] - 1 if first is not None else 0


def original(path):
    # 只允许核过的提交。文件未匹配时不执行任何片段。
    blob = Path(path).read_bytes()
    digest = "07688e4171c4c835d9191af0f7ec8458537ec5d0bf06109d175aa31682cdd9ae"
    if hashlib.sha256(blob).hexdigest() != digest:
        raise ValueError("文件版本不符")
    scope = {"heapq": heapq, "defaultdict": defaultdict}
    src = "\n".join(blob.decode("utf-8").splitlines()[230:336])
    exec(compile(src, "utils.py:231-336", "exec"), scope)
    return scope["analyze_graph_v2"]


def main():
    fn = original(sys.argv[1]) if len(sys.argv) > 1 else None
    for s in [(0, 1, 0, 1, 2, 0), (0, 1, 0, 1, 2, 1)]:
        print(s, "最大重访次数与首个重复节点的重访次数", counts(s))
    for n in range(2, 8):
        total = mismatches = 0
        for path in itertools.product(range(3), repeat=n):
            if any(x == y for x, y in zip(path, path[1:])):
                continue
            maximum, first = counts(path)
            if fn is not None:
                value = fn(list(path), [1] * (n - 1))[1]
                if value != first:
                    raise ValueError((path, value, first))
            total += 1
            mismatches += maximum != first
        print("长度", n, "差异数/总数", mismatches, "/", total)
    print("原函数逐条一致" if fn is not None else "仅复算两种定义")


if __name__ == "__main__":
    main()
