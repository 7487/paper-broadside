"""复算表 1 和图 2。Python 3.12 标准库。检查 AUC 原尺度等权拟合及对数回归。"""
from decimal import Decimal as D, getcontext

getcontext().prec = 44
N = [2000, 5000, 10000, 20000, 40000, 80000, 125000, 180000, 225000, 291454]
Y = [D(t) / 100 for t in [75, 85, 80, 86, 88, 95, 93, 94, 95, 95]]
L = [v - D('.005') for v in Y]
U = [v + D('.005') for v in Y]
# 只用它指定一个固定的证明方向，不把它当论文原始数据。
W = [L[i] if i in (0, 1, 5) else U[i] for i in range(10)]


def center(x):
    return [v - sum(x) / len(x) for v in x]


def norm(x):
    return sum(t*t for t in x).sqrt()


def unit(x):
    u = center(x)
    length = norm(u)
    return [t / length for t in u]


def margin(v, w, lo, hi, bound):
    # 最大化 (v - sqrt(bound) w) 与观测的内积，逐坐标取端点。
    coeff = [a - bound.sqrt()*b for a, b in zip(v, w)]
    return max_box(coeff, lo, hi), -max_box([-a for a in v], lo, hi)


def max_box(coef, lo, hi):
    return sum(max(t*a, t*b) for t, a, b in zip(coef, lo, hi))


def certify(n):
    x = [(D(t)/n[0]).ln() for t in n]
    f = [1 - D('4.52') * D(t)**D('-.36') for t in n]
    sse = sum((a-b)**2 for a, b in zip(f, Y))
    sst = sum(a*a for a in center(Y))
    print('末点、误差平方和、总平方和、直接复算', n[-1], sse, sst, 1-sse/sst)
    # 原尺度。把自变量范围归一化到 [0,1]，幂指数取遍正负实数。
    def shape(b):
        if not b:
            return [p/x[-1] for p in x]
        return [(1-(-b*t).exp())/(1-(-b*x[-1]).exp()) for t in x]

    # shape 的每一项随 b 递增，等于密度正比于 exp(-b t) 的区间分布函数。
    # 两端无穷区间直接使用极限，有限区间若不够精确再二分。
    target = D('.926')
    w = unit(W)
    radius = norm([max(abs(i-D('.88')), abs(j-D('.88'))) for i, j in zip(L, U)])
    pending = [(None, D(-64), [D(0)]*9+[D(1)], shape(D(-64))),
               (D(-64), D(64), shape(D(-64)), shape(D(64))),
               (D(64), None, shape(D(64)), [D(0)]+[D(1)]*9)]
    verified = []
    while pending:
        a, b, u, v = pending.pop()
        mid = [(i+j)/2 for i, j in zip(u, v)]
        # 端点始终是 0 和 1，中心化向量范数至少为 1/sqrt(2)。
        # 对中心化再单位化带来的内积偏差作保守放宽。
        gap = norm([(j-i)/2 for i, j in zip(u, v)])*D(2).sqrt()*radius+D('1e-22')
        upper, lower = margin(unit(mid), w, L, U, target)
        if upper + gap < 0 and lower - gap > 0:
            verified.append((upper + gap, lower - gap))
        else:
            assert a is not None and b is not None and b-a > D('1e-12'), (a,b,upper,lower)
            m = (a+b)/2
            z = shape(m)
            pending.extend([(a,m,u,z),(m,b,z,v)])
    print('相关平方严格小于',target,'区间数',len(verified),'最大余量',max(t[0] for t in verified),
          '符号下界',min(t[1] for t in verified))
    # 对数尺度。把 -ln(1-AUC) 对 ln n 做普通含截距回归。
    def logerr(x):
        return [-(1-t).ln() for t in x]
    direction = W[:]
    direction[8] = D('.952075')
    hi, lo = margin(unit(x),unit(logerr(direction)),logerr(L),logerr(U),D('.929'))
    assert hi < -D('1e-22') and lo > D('1e-22')
    print('对数回归 R² 小于 0.929，余量和符号下界', hi, lo)



def weighted_control():
    # 为反向检查而选的示例权重，按表 1 的行顺序。与论文方法无已知对应关系。
    weights = [191, 100, 396, 178, 100, 100, 100, 175, 396, 396]
    def avg(values):
        return sum(a*b for a, b in zip(weights, values))/sum(weights)

    x = [D(n).ln() for n in N]
    z = [(1-y).ln() for y in Y]
    mx, mz = avg(x), avg(z)
    k = avg([(a-mx)*(b-mz) for a, b in zip(x,z)]) / avg([(a-mx)**2 for a in x])
    intercept = mz - k*mx
    residual = avg([(b-intercept-k*a)**2 for a, b in zip(x,z)])
    r2 = 1 - residual/avg([(b-mz)**2 for b in z])
    print("人为加权的对数回归示例", intercept.exp(), -k, r2)


if __name__ == '__main__':
    certify(N)
    certify(N[:-1]+[291000])
    weighted_control()
