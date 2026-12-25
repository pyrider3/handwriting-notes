"""预先算好常用字的笔画（GB2312 一级 3755 字 + 字母符号）"""
import sys,os,time;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import glyph
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
def common():
    o=''
    for a in range(0xB0,0xD8):
        for b in range(0xA1,0xFF):
            try:o+=bytes([a,b]).decode('gb2312')
            except Exception:pass
    return o
LAT='abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789';GRK='αβγδεζηθικλμνξπρστυφχψωΓΔΘΛΞΠΣΦΨΩ'
MISC='!?%&@#$*_^`\'"∞∂∪∩∀∃∅√×÷∴∵∝∠⊥∥△○□★☆※①②③④⑤⑥⑦⑧⑨⑩《》〈〉「」『』【】〔〕…—～·℃°′″↑↓ⅠⅡⅢⅣⅤ∇∮⊕⊗⊆⊂⊃¬∧∨'
if __name__=='__main__':
    t=time.time();C=common();L=[(k,c) for k in('kai','fs','dl','xl') for c in C]+[(k,c) for k in('sp','ink','ss','mv','cm') for c in LAT+'!?%&@#'+GRK]+[('xl',c) for c in LAT+GRK+MISC]
    with ProcessPoolExecutor(int(sys.argv[1]) if len(sys.argv)>1 else 12,mp_context=get_context('forkserver')) as p:n=glyph.ensure(L,p)
    print('算了',n,'个字形',round(time.time()-t),'秒')
