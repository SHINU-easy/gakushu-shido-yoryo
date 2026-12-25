"""学習指導要領ノート集：公開前の点検（2026-12-25）

使い方：python3 .github/tenken.py <リポジトリ>          点検だけ（ファイルは変えない）
        python3 .github/tenken.py <リポジトリ> --fix    改行と数式を直してから点検する（何度動かしてもよい）
        --go <ファイル> を付けると、そのファイルに書いた語が載っていないかも調べる（1行に1つの正規表現。「?」で始まる行は「見る」に入る）
  - 「直す」が0件なら公開してよい。「見る」は人が見て決める。終わりの値は「直す」があれば1。
  - 調べること：①改行 ②数式 ③画面に残る記号・崩れた表 ④リンク ⑤前置き ⑥パソコンの中の保存場所・メールアドレス ⑦項目一覧のCSV ⑧READMEのファイル数 ⑨ファイルの大きさ・名前 ⑩AI用まとめ版が元のmdと合うか
  - 本文が原典と合っているか、図の説明が正しいかは、この点検では分からない。
  - GitHubに送るたびに .github/workflows/tenken.yml が自動で動かす。
必要：pip install markdown-it-py cmarkgfm pyyaml
"""
import sys,os,re,csv,html,json,subprocess,urllib.parse,collections
import cmarkgfm,yaml
from cmarkgfm.cmark import Options
from markdown_it import MarkdownIt
MD=MarkdownIt('commonmark').enable(['table','strikethrough'])
INL=re.compile(r'(?<![\\$`])\$(?!\$)([^$\n]+?)(?<!\\)\$(?!\$)'); ONE=re.compile(r'\$\$([^$\n]+)\$\$'); BLK=re.compile(r'(?ms)^([> ]*)\$\$ *$(.*?)^[> ]*\$\$ *$')
ESC={'\\{':'\\lbrace ','\\}':'\\rbrace ','\\,':'\\thinspace ','\\;':'\\thickspace ','\\!':'\\negthinspace ','\\|':'\\Vert ','\\\\':'\\cr '}
NG=[r'[A-Za-z]:\\\\?Users',r'/Users/\w',r'/home/\w+/',r'[\w.+-]+@(?!users\.noreply\.github\.com|noreply)[\w-]+(\.[\w-]+)+']; MIRU=[]
if '--go' in sys.argv:
    for w in open(sys.argv[sys.argv.index('--go')+1],encoding='utf-8').read().splitlines():
        if w.strip() and not w.startswith('#'): (MIRU if w.startswith('?') else NG).append(w.lstrip('?').strip())
CI=os.environ.get('GITHUB_ACTIONS')
def fm(t):
    if t.startswith('---\n'):
        e=t.find('\n---\n',3)
        if e>0: return t[:e+5],t[e+5:]
    return '',t
# ---- 数式を、GitHubで表示される書き方に直す
def esc(u): return re.sub(r'\\[{},;!|\\]',lambda k:ESC[k[0]],u)
def line_math(l):
    if '$' not in l: return l
    z=re.sub(r'\$\$.*?\$\$|\\\$','',l)
    if z.count('$')%2: return l
    l=re.sub(r'( ?)\$([\d.]*)(\\ )?\\%\$',lambda m:('' if m[1] and m.start() and ord(l[m.start()-1])>0x2000 else m[1])+m[2]+(' ' if m[3] else '')+'%',l)
    env=lambda u:re.sub(r'\\begin\{(pmatrix|cases|matrix)\}(.*?)\\end\{\1\}',lambda m:'\\'+m[1]+'{'+m[2].strip()+'}',u)
    f=lambda u:env(esc(u).rstrip() if esc(u)!=u else u)
    l=ONE.sub(lambda m:'$$'+f(m[1])+'$$',l); l=INL.sub(lambda m:'$'+f(m[1])+'$',l)
    r='';p=0
    for m in INL.finditer(l):
        a=m.start(); q=l[a-1] if a else ' '
        ins=not(q in ' \t>|') if q not in '*_' else (l[a-2:a]=='**' and l[:a].count('**')%2==0)
        r+=l[p:a]+(' ' if ins else ''); p=a
    l=r+l[p:]
    return INL.sub(lambda m:m[0]+(' ' if m.end()<len(l) and re.match('[A-Za-z0-9]',l[m.end()]) else ''),l)
def math(t):
    o=[];code=False
    for l in t.split('\n'):
        if l.lstrip('> ').startswith('```'): code=not code
        o.append(l if code else line_math(l))
    return BLK.sub(lambda m:m[1]+'$$'+esc(m[0][len(m[1])+2:]) if re.search(r'\\[{},;!|\\]',m[2]) else m[0],'\n'.join(o))
# ---- 段落の中の改行を、行末の半角空白2つで残す
def brk(t):
    h,b=fm(t); L=b.split('\n'); m=re.sub(r'\$\$.*?\$\$',lambda x:'\n'.join('M' if k==0 else '' for k in range(x.group().count('\n')+1)),b,flags=re.S); ml=set()
    for x in re.finditer(r'\$\$.*?\$\$',b,flags=re.S):
        s=b[:x.start()].count('\n'); e=b[:x.end()].count('\n')
        if e>s: ml|=set(range(s-1,e+1))
    n=0;T=MD.parse(m)
    for i,k in enumerate(T):
        if k.type!='inline' or T[i-1].type!='paragraph_open' or not k.map: continue
        for j in range(k.map[0],k.map[1]-1):
            l=L[j]
            if j in ml or not l.strip() or l.endswith('  ') or l.endswith('\\') or re.search(r'<br ?/?>\s*$',l) or re.match(r'^[> ]*\[!(important|note|tip|warning|caution)\]\s*$',l,re.I): continue
            L[j]=l.rstrip(' ')+'  '; n+=1
    return h+'\n'.join(L),n
def cells(l):
    l=re.sub(r'^[> ]*','',l.strip()); l=re.sub(r'\\\|','x',l); l=re.sub(r'`[^`]*`','x',l); return len(l.strip().strip('|').split('|')) if l.startswith('|') else 0
def main(repo,fix):
    os.chdir(repo); FIX=[];SEE=[]; add=lambda A,k,f,s='':A.append((k,f,str(s).strip()[:110]))
    files=[f for f in subprocess.run(['git','-c','core.quotepath=off','ls-files','-co','--exclude-standard'],capture_output=True,text=True).stdout.split('\n') if f and os.path.exists(f)]
    mds=[f for f in files if f.endswith('.md')]; TX={}; changed=0
    MT=[f for f in mds if f.startswith('98_')]; mds=[f for f in mds if not f.startswith('98_')]  # まとめ版は、元のmdと同じかだけを調べる
    for f in mds:
        b=open(f,'rb').read()
        if b'\r' in b: add(FIX,'改行コードがCRLF',f)
        t=b.decode('utf-8'); u=math(t) if f!='README.md' else t; nm=sum(x!=y for x,y in zip(t.split('\n'),u.split('\n'))); v,nb=brk(u)
        if nm and re.sub(r'[ ]','',u).__len__()!=0 and fix: changed+=1
        if fix and v!=t: open(f,'w',encoding='utf-8',newline='').write(v); t=v
        elif not fix:
            if nm: add(FIX,'数式がGitHubで表示されない（--fix で直る）',f,f'{nm}行')
            if nb: add(FIX,'改行がGitHubで消える（--fix で直る）',f,f'{nb}行')
        TX[f]=t
    if fix: print('直したファイル',len(subprocess.run(['git','diff','--name-only'],capture_output=True,text=True).stdout.split('\n'))-1,'（git diff で確かめること）')
    # リンクの行き先
    base=collections.defaultdict(list); [base[os.path.basename(f)[:-3] if f.endswith('.md') else os.path.basename(f)].append(f) for f in files]
    hn=lambda s:re.sub(r'\s+',' ',re.sub(r'[#^|\[\]]','',re.sub(r'\\(.)',r'\1',s))).strip(); HD={f:{hn(re.sub(r'\s*$','',m[1])) for m in re.finditer(r'(?m)^[> ]*#{1,6}\s+(.*)$',t)} for f,t in TX.items()}
    nl=0
    for f,t in TX.items():
        h,b=fm(t)
        # 前置き
        if f!='README.md' and f[:2].isdigit() and not h: add(SEE,'前置き（---）がない',f)
        if h:
            try:
                y=yaml.safe_load(h[4:-5]); assert y is None or isinstance(y,dict)
            except Exception as e: add(FIX,'前置きの書き方の誤り',f,str(e).replace('\n',' '))
            ks=re.findall(r'(?m)^([^\s:#-][^:\n]*):',h); d=[k for k,c in collections.Counter(ks).items() if c>1]
            if d: add(FIX,'前置きに同じ項目が2つ',f,d)
        if re.search(r'照合.{0,4}: ".*(未実施|未照合)',h): add(SEE,'原典と照合していない',f)
        for p in NG:
            for m in re.finditer(p,t): add(FIX,'公開してはいけない語',f,t[max(0,m.start()-20):m.end()+20].replace('\n',' '))
        for p in MIRU:
            for m in re.finditer(p,t if f!='README.md' else ''): add(SEE,'確かめる語',f,t[max(0,m.start()-20):m.end()+20].replace('\n',' '))
        # リンク
        nc=re.sub(r'```.*?```|`[^`\n]*`','',b,flags=re.S)
        for m in re.finditer(r'(!?)\[\[((?:(?!\]\]).)+)\]\](?!\])',nc):
            s=re.split(r'\\?\|',m[2])[0].strip(); p,_,a=s.partition('#'); nl+=1
            c=[f] if not p else [x for x in (p,p+'.md') if x in TX or x in files] or (base[os.path.basename(p)] if '/' not in p else [])
            if not c: add(FIX,'リンク先のファイルがない',f,m[2]); continue
            if a and c[0] in HD and hn(a.split('#')[-1]) not in HD[c[0]]: add(FIX,'リンク先の見出しがない',f,m[2])
        for m in re.finditer(r'\]\(([^)\s]+)\)',nc):
            u=m[1].strip('<>')
            if re.match(r'^(https?|mailto):|^#',u): continue
            nl+=1; q=urllib.parse.unquote(u.split('#')[0])
            if not os.path.exists(os.path.normpath(os.path.join(os.path.dirname(f),q))): add(FIX,'リンク先のファイルがない',f,q)
        # 画面に残る記号
        k=re.sub(r'\$\$.*?\$\$',lambda x:'M'+'\n'*x.group().count('\n'),b,flags=re.S); k=INL.sub('M',k)
        if '$$' in k: add(FIX,'$$ の数が合わない',f)
        H=cmarkgfm.github_flavored_markdown_to_html(k,options=Options.CMARK_OPT_UNSAFE)
        for c in re.findall(r'<pre><code>(.*?)</code></pre>',H,flags=re.S) if f!='README.md' else []: add(FIX,'字下げでコード枠になる',f,html.unescape(c).replace('\n',' / '))
        x=html.unescape(re.sub(r'<[^>]+>','',re.sub(r'<(pre|code)[^>]*>.*?</\1>','',H,flags=re.S)))
        x=re.sub(r'https?://\S+','',re.sub(r'\[\[(?:(?!\]\]).)+\]\](?!\])','',x))
        for l in x.split('\n'):
            for n,p in (('** が残る',r'\*\*'),('表が崩れて | が残る',r'^\s*\|.*\|\s*$|\|\s*:?-{3,}'),('見出しの # が残る',r'^\s*#{1,6} \S'),('``` が残る',r'```'),('[[ ]] が閉じていない',r'\[\[|\]\]'),('<br> などが文字で残る',r'</?(br|b|u|ruby|rt|sup|sub)\s*/?>'),('$ が残る',r'\$(?!\s?\d)')):
                if re.search(p,l) and f!='README.md': add(FIX,n,f,l)
        # 表の列の数（多い列は画面に出ない）
        L=k.split('\n')
        for i in range(1,len(L)):
            if re.match(r'^[> ]*\|?\s*:?-{3,}[\s|:-]*$',L[i]) and '|' in L[i] and cells(L[i-1]) and cells(L[i]):
                w=cells(L[i])
                for j in range(i+1,len(L)):
                    c=cells(L[j])
                    if not c: break
                    if c>w: add(FIX,'表の列が見出しより多い（画面に出ない）',f,L[j])
        if not b.strip(): add(FIX,'中身がない',f)
    # 項目一覧のCSV
    C='00_索引/告示本文_項目一覧.csv'
    if os.path.exists(C):
        R=list(csv.DictReader(open(C,encoding='utf-8-sig',newline=''))); old=collections.Counter(); LN={f:t.split('\n') for f,t in TX.items()}; z=lambda s:re.sub(r'[\s*]|^#+','',s)
        for r in R:
            q=LN.get(r['出典ファイル']); i=int(r['行'])
            if not q or i>len(q) or z(r['本文'])[-25:] not in z(q[i-1]): old[r['出典ファイル']]+=1
            elif not r.get('PDFのページ（この行の始まり）'): old['（行のページが空）'+r['出典ファイル']]+=1
        for g,n in old.items(): add(FIX,'項目一覧のCSVが古い（作り直す）',g,f'{n}行')
        print('項目一覧',len(R),'行')
    # AI用まとめ版
    if MT:
        sys.dont_write_bytecode=True; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import matome
        mt=matome.build('.')
        for x in matome.check('.',mt)[0]: add(FIX,'まとめ版の照合で違いが出た',*map(str,x))
        for f in MT:
            n=os.path.basename(f)
            if n not in mt: add(FIX,'まとめ版に余分なファイルがある',f)
            elif open(f,encoding='utf-8',newline='').read()!=mt[n]: add(FIX,'まとめ版が古い（.github/matome.py で作り直す）',f)
        for n in mt:
            if '98_AI用まとめ版/'+n not in MT: add(FIX,'まとめ版のファイルがない（.github/matome.py で作り直す）',n)
        print('まとめ版',len(MT),'ファイル')
    m=re.findall(r'計(\d+)ファイル',TX.get('README.md',''))
    if m and int(m[-1])!=len(files): add(FIX,'READMEの最後の「計○ファイル」が違う','README.md',f'{m[-1]} → {len(files)}')
    seen=collections.defaultdict(list)
    for f in files:
        n=os.path.getsize(f)
        if n>95e6: add(FIX,'ファイルが大きい（GitHubの上限は100MB）',f,f'{n/1e6:.0f}MB')
        if re.search(r'[<>:"\\|?*]|[ .]$',os.path.basename(f)): add(FIX,'Windowsで使えない名前',f)
        if len(f)>200: add(SEE,'パスが長い',f,len(f))
        seen[n].append(f)
    print('ファイル',len(files),'md',len(mds),'リンク',nl)
    for t,A in (('直す',FIX),('見る',SEE)):
        g=collections.defaultdict(list); [g[k].append((f,s)) for k,f,s in A]; print(f'■ {t}：{len(A)}件')
        for k,v in sorted(g.items(),key=lambda a:-len(a[1])):
            print(f'  ・{k}：{len(v)}件（{len({f for f,_ in v})}ファイル）')
            for f,s in v[:100 if CI else 6]: print('      ',f[-60:],'｜',s)
    print('→ 公開してよい' if not FIX else '→ まだ公開しない'); return 1 if FIX else 0
if __name__=='__main__': sys.exit(main(sys.argv[1],'--fix' in sys.argv))
