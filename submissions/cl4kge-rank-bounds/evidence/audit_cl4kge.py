"""Python 3. Run offline on CL4KGE v2 tables 5.2–5.4, arxiv.org/pdf/2408.14840v2.
Each group contains MRR, H1, H3, H10 in thousandths. MR is omitted.
The first group is Original, second CL4KGE. A dash is an unreported value.
Only tests a necessary condition assuming common ranks >=1 and weights.
"""
from fractions import Fraction as F
rows = """
5.2 DisMult 241 155 263 419 246 159 268 429
5.2 ComplEX 247 158 275 428 255 165 292 448
5.2 DihEdral 320 230 353 502 335 241 373 534
5.2 QuatE 311 221 342 495 322 224 355 500
5.2 TuckER 353 260 387 536 357 280 399 556
5.2 ConvE 325 237 356 501 330 256 366 509
5.2 TransE 294 - - 465 306 - - 495
5.2 RotatE 336 241 373 530 339 281 398 542
5.2 MQuadE 356 260 392 549 402 293 433 572
5.2 DensE 351 256 386 544 379 272 400 555
5.2 HousE 361 266 399 551 366 286 411 558
5.3 ComplEX 941 936 945 947 939 939 946 951
5.3 DihEdral 946 942 949 954 950 944 952 955
5.3 TuckER 953 949 955 958 951 951 959 963
5.3 ConvE 943 935 946 956 945 940 949 956
5.3 TransE 495 113 888 943 572 332 890 949
5.3 RotatE 949 944 952 959 947 949 960 966
5.3 MQuadE 897 893 926 941 904 904 955 964
5.3 HousE 954 948 957 964 955 951 960 968
5.4 DisMult 443 403 453 534 446 411 466 550
5.4 ComplEX 472 432 488 550 474 434 502 555
5.4 DihEdral 486 443 505 557 489 446 511 558
5.4 TuckER 470 443 482 526 474 448 502 557
5.4 ConvE 430 400 440 520 413 409 445 531
5.4 TransE 226 - - 501 466 425 - 557
5.4 RotatE 476 428 492 571 472 432 510 572
5.4 MQuadE 426 427 462 564 476 412 505 584
5.4 DensE 492 443 509 586 495 438 511 588
5.4 HousE 511 465 528 602 515 470 532 609
"""
count = bad = 0
kept = []
for row in rows.strip().splitlines():
    table, name, *values = row.split()
    previous = bad
    assert len(values) == 8
    for side, group in [('Original',values[:4]), ('CL4KGE',values[4:])]:
        count += 1
        last = lower = F(0)
        for k,h in zip([1,3,10],group[1:]):
            if h != '-':
                hit = F(int(h),1000)
                assert last <= hit <= 1
                lower += (hit-last)/k
                last = hit
        mrr = F(int(group[0]),1000)
        # Nonnegative coefficients sum to at most 1. Allow 0.0005 each side.
        if lower-mrr > F(1,1000):
            bad += 1
            print(table,name,side,group,'lower bound',round(float(lower),7))
    if bad == previous and (table,name)!=('5.4','TransE'):
        kept.append(int(values[-1])-int(values[3]))
print('Sensitivity: omit pairs with either violation and WN18RR TransE')
print(len(kept),'pairs;',sum(x>0 for x in kept),'displayed gains;',sum(x==0 for x in kept),'ties;',sum(x>1 for x in kept),'gains > .001')
print(bad,'violations out of',count,'groups')
