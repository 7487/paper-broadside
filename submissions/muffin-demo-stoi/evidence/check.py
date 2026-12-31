"""从指定版本的 codec 目录读取 45 个演示文件。默认离线，仅读取三组语音。"""
import argparse
import hashlib
import io
from pathlib import Path

import numpy as np
import soundfile as sf
from pystoi import stoi
from scipy.signal import correlate

# 样本来自 demos46/muffin 的 c9a2633e249c57da35e324571a678f76d940a06f。
# 每组按相对路径排序，再按 target、mimi、muffin125 的顺序串联文件摘要。
DIGEST = '6731ab18b702b68495668ea155f74aeeafb787f12ae79c9b23c7540656803c1b'


def lag(x, y):
    c = correlate(y - y.mean(), x - x.mean(), method="fft")
    k = len(x) - 1
    return int(np.argmax(np.abs(c[k-4800:k+4801]))) - 4800


def load(root):
    sha = hashlib.sha256()
    rows = []
    for group in ("testclean", "testother", "iemocap"):
        paths = sorted((root / group).glob("*/target.wav"))
        if len(paths) != 5:
            raise ValueError(f"{group} 需要 5 组，实际 {len(paths)} 组")
        for item in paths:
            signals = []
            for name in ("target", "mimi", "muffin125"):
                blob = item.with_name(name + ".wav").read_bytes()
                sha.update(hashlib.sha256(blob).digest())
                signal, rate = sf.read(io.BytesIO(blob))
                if rate != 24000 or signal.ndim != 1:
                    raise ValueError("输入应为 24 kHz 单声道")
                signals.append(signal)
            rows.append((group, *signals))
    print("音频摘要", sha.hexdigest())
    if sha.hexdigest() != DIGEST:
        raise ValueError("输入文件与本次固定版本不同")
    return rows


def compare(rows, trim):
    values = []
    for group, x, m, u in rows:
        n = min(len(x), len(m), len(u))
        end = n - trim
        if end + 512 > len(m):
            raise ValueError("Mimi 尾部不够 512 点，不能同段比较")
        ref = x[trim:end]
        s = [stoi(ref, v, 24000) for v in
             (m[trim:end], m[trim+512:end+512], u[trim:end])]
        values.append(s)
        print(group, np.round(s, 6))
    values = np.array(values)
    a, b, c = values.mean(axis=0)
    print("两端各裁", trim, "点。均值", a, b, c)
    print("差值与缩减百分比", c-a, c-b, 100*(b-a)/(c-a))
    print("Mimi 改善句数、MUFFIN 仍领先句数",
          sum(values[:, 1] > values[:, 0]), sum(values[:, 2] > values[:, 1]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("codec", type=Path, help="演示仓库中的 codec 目录")
    rows = load(parser.parse_args().codec)
    offsets = np.array([[lag(x, m), lag(x, u)] for _, x, m, u in rows])
    print("逐句峰位，依次为 Mimi 和 MUFFIN", offsets)
    print("test-clean 的中位数", np.median(offsets[:5], axis=0))
    print("Mimi 比原声多出的最少点数", min(len(m)-len(x) for _, x, m, _ in rows))
    blocks = []
    for _, x, m, u in rows:
        n = min(len(x), len(m), len(u))
        for start in range(0, n - 23999, 24000):
            t = slice(start, start+24000)
            blocks.append([lag(x[t], m[t]), lag(x[t], u[t])])
    print("完整秒数、各在指定位置前后 32 点内的数量", len(blocks),
          (np.abs(np.asarray(blocks) - [512, 0]) <= 32).sum(axis=0))
    compare(rows, 512)
    compare(rows, 0)


if __name__ == "__main__":
    main()
