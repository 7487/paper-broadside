"""Run with Python 3 and cl (Developer Prompt), cc or gcc. Local source only."""
import hashlib, pathlib, shutil, subprocess, sys, tempfile
src = pathlib.Path(sys.argv[1]).read_bytes().replace(b'\r\n', b'\n')
if hashlib.sha256(src).hexdigest() != 'df07a1d504c22aa747f9fc40ddc6cfed52e12c3a402861398426829b83d96ef4':
    raise ValueError("Use raw word2vec.c at 20c129af10659f7c50e86e3be406df663beff438")
block = '\n'.join(src.decode().splitlines()[407:412])
code = r"""
#include <math.h>
#include <stdio.h>
typedef float real;
struct Entry {long long cn;} vocab[2];
int main(void) {
    long long train_words=1000000, word=1;
    real sample=1e-5f;
    for(int r=1;r<=16;r*=2) {
        vocab[word].cn=10*r;
        int kept=0;
        for(unsigned long long seed=0;seed<65536;seed++) {
            unsigned long long next_random=seed;
            BLOCK
            kept++;
        }
        double x=1.0/sqrt(r), y=x+1.0/r;
        int expected=y>=1?65536:1+(int)(65536*y);
        printf("r=%d paper=%.9f raw=%.9f kept=%d/65536\n",r,x,y,kept);
        if(kept!=expected) return 1;
    }
    return 0;
}
""".replace('BLOCK',block)
with tempfile.TemporaryDirectory() as folder:
    p=pathlib.Path(folder)
    (p/'probe.c').write_text(code,encoding='ascii')
    cmd=['cl','/nologo','/std:c11','probe.c'] if shutil.which('cl') else [shutil.which('cc') or 'gcc','probe.c','-lm','-o','probe.exe']
    subprocess.run(cmd,cwd=p,check=True,stdout=subprocess.DEVNULL)
    subprocess.run([str(p/'probe.exe')],check=True)
