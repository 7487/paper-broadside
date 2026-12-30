"""按附录 J.3 表 2 给出的查询次数和每次耗时核算。"""
from fractions import Fraction as F

steps, width = 50, 32
seconds = 15
baseline = steps * width
calibration = 64
reported = (102400, 960)
times = (baseline * seconds, calibration * seconds)
for n, t, s in zip((baseline, calibration), times, reported):
    print("次数", n, "复算秒数", t, "表列秒数", s, "隐含单次秒数", F(s, n))
ratio = F(*times)
printed = F(*reported)
print("复算耗时比", ratio, "表列耗时比", printed, "后者除以前者", printed / ratio)
assert times[1] == reported[1] and times[0] != reported[0]
assert ratio == F(baseline, calibration)
