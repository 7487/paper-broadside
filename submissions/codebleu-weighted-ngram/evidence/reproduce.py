#!/usr/bin/env python3
"""CodeBLEU weighted n-gram order audit, no dependencies besides Python 3.

Usage: python3 reproduce.py [--source-dir /path/to/CodeBLEU]
Without a source directory, downloads three pinned source files and keyword list,
checks Git blob hashes, selects reviewed lines, and executes only that slice.
--reviewed-extract-dir is for the original offline review: text fragments copied
from the GitHub read API, checked against independently computed FNV-1a hashes.
It is not a substitute for full-blob verification in a fresh reproduction.
"""
import argparse
import hashlib
import math
import platform
from collections import Counter
from itertools import chain
from pathlib import Path
from urllib.request import urlopen

COMMIT = 'ac74a62802a0dd159b3258c78a2df8ad36cdf2b9'
BASE = ('https://raw.githubusercontent.com/microsoft/CodeXGLUE/' + COMMIT +
        '/Code-Code/code-to-code-trans/evaluator/CodeBLEU/')
BLOBS = {
    'utils.py': '9325999ac8221f4e8fd811a740a3c08523dcc053',
    'weighted_ngram_match.py': 'c9e6c0370e29b64d04a2c238fe9476531d06da34',
    'calc_code_bleu.py': '9d6bb6429382f8252a9443494e045b6a49fecfc1',
    'keywords/python.txt': '1744a83333c0cdb081bce923c99aeabda8b1b51a',
}
RANGES = {
    'utils.py': [(10,17),(40,45),(51,58),(89,106)],
    'weighted_ngram_match.py': [(94,100),(149,206),(209,209),(224,268),
        (271,271),(283,287),(290,290),(360,366),(369,369),(378,378),
        (415,417),(444,444),(448,453)],
    'calc_code_bleu.py': [(52,54)],
}
FRAGMENTS = {'utils.py': '24a83f55', 'weighted_ngram_match.py': '39719115',
             'calc_code_bleu.py': 'ccbe13a8'}


def git_blob(data):
    return hashlib.sha1(f'blob {len(data)}\0'.encode() + data).hexdigest()


def fnv1a(data):
    h = 2166136261
    for byte in data:
        h = ((h ^ byte) * 16777619) & 0xffffffff
    return f'{h:08x}'


def read_file(name, args):
    if args.reviewed_extract_dir:
        data = (args.reviewed_extract_dir / name).read_bytes()
        if name in RANGES:
            assert fnv1a(data) == FRAGMENTS[name], name
            print(f'  {name}: reviewed fragment FNV-1a={fnv1a(data)} (not full blob)')
            return data.decode()
    elif args.source_dir:
        data = (args.source_dir / name).read_bytes()
    else:
        with urlopen(BASE + name, timeout=30) as response:
            data = response.read()
    assert git_blob(data) == BLOBS[name], f'{name}: source blob differs'
    print(f'  {name}: git blob SHA-1={git_blob(data)}')
    if name not in RANGES:
        return data.decode()
    lines = data.decode().splitlines()
    selected = [s.rstrip() for a,b in RANGES[name] for s in lines[a-1:b]]
    fragment = '\n'.join(s for s in selected if s.strip() and not s.strip().startswith('#')) + '\n'
    assert fnv1a(fragment.encode()) == FRAGMENTS[name], name
    return fragment


def paper_unigram(ref, cand, keywords):
    """Independent Eq. (2)/(3) computation, N=1. Candidate denominator."""
    cr, cc = Counter(ref), Counter(cand)
    weight = lambda t: 5 if t in keywords else 1
    p1 = sum(weight(t)*min(c,cr[t]) for t,c in cc.items()) / sum(weight(t)*c for t,c in cc.items())
    bp = min(1.0, math.exp(1-len(ref)/len(cand)))
    return bp*p1


def independent_four_orders(ref, cand):
    """For these same-token, equal-length tests, unweighted higher-order clipped counts."""
    ratios = []
    for n in range(2,5):
        nr = Counter(tuple(ref[i:i+n]) for i in range(len(ref)-n+1))
        nc = Counter(tuple(cand[i:i+n]) for i in range(len(cand)-n+1))
        ratios.append((sum((nr & nc).values()), sum(nr.values())))
    return ratios, math.prod([a/b for a,b in ratios])**0.25


def main():
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group()
    g.add_argument('--source-dir', type=Path)
    g.add_argument('--reviewed-extract-dir', type=Path)
    args = p.parse_args()
    print('CodeBLEU weighted n-gram audit | 2026-12-30')
    print('Python', platform.python_version(), '| source commit', COMMIT)
    print('Mode:', 'reviewed API-extracted fragments' if args.reviewed_extract_dir else 'full Git blob verification + reviewed slices')
    env = {'Counter': Counter, 'chain': chain, 'math': math}
    for name in RANGES:
        # Only the already-reviewed functions/lines, never execute CLI or whole external modules.
        exec(compile(read_file(name,args), name, 'exec'), env)
    keywords = read_file('keywords/python.txt',args).splitlines()
    ref = 'return a + b + c + d'.split()
    for label,cand in [('control',ref.copy()),('reorder','return a + b + d + c'.split())]:
        refs = [[ [ref, env['make_weights'](ref,keywords)] ]]
        print('\n' + label + ':')
        print('  reference:', ' '.join(ref))
        print('  candidate:', ' '.join(cand))
        assert Counter(ref)==Counter(cand) and len(ref)==len(cand)==8
        print('  keyword weights:', refs[0][0][1])
        print('  BP:', env['brevity_penalty'](env['closest_ref_length'](refs[0],len(cand)),len(cand)))
        counts = [env['modified_recall'](refs[0],cand,n) for n in range(1,5)]
        print('  upstream raw n=1,2,3,4 (match, denominator):', counts)
        assert all(a>0 for a,b in counts), 'smoothing must not affect this example'
        declared = paper_unigram(ref,cand,keywords)
        default = env['corpus_bleu'](refs,[cand])
        unigram = env['corpus_bleu'](refs,[cand],weights=(1.0,))
        ratios,ind_four = independent_four_orders(ref,cand)
        print('  independent n=2,3,4 counts:', ratios)
        print(f'  paper Eq.(3) N=1 = {declared:.12f}')
        print(f'  upstream default = {default:.12f}')
        print(f'  upstream weights=(1.0,) = {unigram:.12f}')
        print(f'  independent four-order value = {ind_four:.12f}')
        print(f'  isolated composite change at beta=0.25 (other components fixed) = {0.25*(default-declared):+.12f}')
        assert math.isclose(unigram,declared,abs_tol=1e-12)
        assert math.isclose(default,ind_four,abs_tol=1e-12)
        assert (math.isclose(default,declared,abs_tol=1e-12) if label=='control' else default<declared)
    print('\nALL ASSERTIONS PASSED. No full CodeBLEU, paper dataset, model or historical run executed.')

if __name__=='__main__':
    main()
