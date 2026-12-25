"""学習指導要領ノート集：AIに渡すための「まとめ版」を作る（2026-12-25）

使い方：python3 .github/matome.py . 98_AI用まとめ版          作って、照合する
  - 校種・教科ごとに「1 告示とQA」「2 解説」「3 学習評価」の1ファイルずつにまとめる。
  - 本文は変えない。取るのは、先頭の前置き（---）と、整理用のナビゲーション（本文外）だけ。前置きのうち資料名・ページ・URL・照合状況は、各部分の先頭に書き出す。
  - 索引、目次・リンク集、00_索引、05_次期改訂の整理は入れない。
  - 高等学校の冊子の巻末にある中学校の告示（付録_中学校学習指導要領）は、中学校のまとめ版と同じ告示なので入れない。
  - 小・中学校のQ＆A（元は中学校のフォルダーにある）は、小学校のまとめ版にも入れる。
  - 元のmdを直したら作り直す。まとめ版のほうを直さないこと。古いままだと .github/tenken.py が知らせる。
"""
import os,re,sys,collections
SHO2CHU={'00_告示・総則':'00_告示・総則','01_国語':'01_国語','02_社会':'02_社会','03_算数':'03_数学','04_理科':'04_理科','06_音楽':'05_音楽','07_図画工作':'06_美術','08_家庭':'08_技術・家庭','09_体育':'07_保健体育','10_外国語活動・外国語':'09_外国語','11_特別の教科道徳':'10_特別の教科道徳','12_総合的な学習の時間':'11_総合的な学習の時間','13_特別活動':'12_特別活動'}
NAV=re.compile(r'(?s)\n*<!-- BEGIN (?:整理用ナビゲーション|CODEX ORGANIZATION|CODEX CURRICULUM NAV)[^>]*-->.*?<!-- END (?:整理用ナビゲーション|CODEX ORGANIZATION|CODEX CURRICULUM NAV)[^>]*-->[ \t]*')
SHU={'1':'告示とQA','2':'解説','3':'学習評価'}; HEAD='# 《まとめ版 {}/{}》{}'
def body(t):
    m=re.match(r'(?s)---\n(.*?)\n---\n',t); return (m[1] if m else ''),NAV.sub('',t[m.end():] if m else t).strip('\n')
def kind(b):
    if b.startswith(('学習評価に関する参考資料','学習評価の在り方')) or re.match(r'特別支援学校[^/]*学習評価参考資料',b): return '3'
    if 'Q＆A' in b: return '1'
    if re.match(r'[^_]*解説_',b): return '2'
    return '1'
def plan(repo):
    G=collections.OrderedDict()
    for r,ds,fs in os.walk(repo):
        ds.sort(); rel=os.path.relpath(r,repo).replace(os.sep,'/')
        if rel=='.': ds[:]=[d for d in ds if re.match(r'0\d_',d) and d not in('00_索引','05_次期改訂の整理')]; continue
        if '付録_中学校学習指導要領' in rel: continue
        for f in sorted(fs):
            if not f.endswith('.md') or '索引' in f or '目次・リンク集' in f: continue
            p=rel.split('/'); u=p[1] if len(p)>1 else ''
            if rel=='06_特別支援学校/00_告示・総則': u+='_高等部' if f.startswith('特別支援学校高等部') else '_幼稚部・小学部・中学部'  # 冊子が別なので分ける
            G.setdefault((p[0],u,kind(f)),[]).append(rel+'/'+f)
    for s,c in SHO2CHU.items():
        q=[x for x in G.get(('02_中学校',c,'1'),[])+G.get(('02_中学校',c,'3'),[]) if os.path.basename(x).startswith(('小学校・中学校学習指導要領Q＆A_','学習評価の在り方ハンドブック_小・中学校編'))]
        for x in q: G.setdefault(('01_小学校',s,kind(os.path.basename(x))),[]).append(x)
    order=lambda x:(0 if re.match(r'[^/_]*学習指導要領_|[^/_]*教育要領_',x.split('/')[-1]) else 2 if 'Q＆A' in x else 1, 0 if '_共通_' in x else 1)
    return {k:sorted(v,key=order) for k,v in sorted(G.items())}
def name(k): return re.sub(r'^\d+_','',k[0])+('_'+k[1] if k[1] else '')+f'_{k[2]}_'+SHU[k[2]]+'.md'
def val(h,k):
    m=re.search(rf'(?m)^{k}: *(.+)$',h); return m[1].strip().strip('"\'') if m else ''
def build(repo):
    out={}; rows=[]
    for k,fs in plan(repo).items():
        n=len(fs); T=[];P=[]
        for i,f in enumerate(fs,1):
            h,b=body(open(f'{repo}/{f}',encoding='utf-8',newline='').read()); stem=f.split('/')[-1][:-3]; pg=val(h,'pages')
            u=val(h,'source_url') or val(h,'source_url_候補'); s=val(h,'source')
            L=[HEAD.format(i,n,stem),'',f'> 元のファイル：{f}  ']
            for a,x in (('資料',s),('原典のページ',pg),('原典のURL',u),('照合状況',val(h,'照合状況'))):
                if x: L.append(f'> {a}：{x}  ')
            P.append('\n'.join(L)+'\n\n'+b+'\n'); T.append(f'| {i} | {stem} | {pg} |')
        ti=f'{re.sub(chr(94)+"[0-9]+_","",k[0])} {re.sub(chr(94)+"[0-9]+_","",k[1])}'.strip()+' '+{'1':'告示とQ＆A','2':'解説','3':'学習評価'}[k[2]]
        top=f'''# AI用まとめ版：{ti}

> 文部科学省・国立教育政策研究所の資料をmdにしたノート集（https://github.com/SHINU-easy/gakushu-shido-yoryo ）の{n}ファイルを、本文を変えずに1つにまとめたものです。文部科学省などが作成したものではありません。  
> 「《まとめ版 ○/{n}》」の見出しから、次の同じ形の見出しの前までが、元の1ファイルです。その先頭に、元のファイル名と原典のページがあります。  
> 答えるときは、使った部分の「元のファイル」と「原典のページ」を示してください。書かれていないことは「この資料にはない」と答えてください。

| 番号 | 元のファイル | 原典のページ |
|---|---|---|
'''+'\n'.join(T)+'\n\n'
        t=top+'\n'.join(P); out[name(k)]=t; rows.append((name(k),n,len(t)))
    s=sum(r[2] for r in rows)
    g=f'''# AI用まとめ版：一覧と使い方

学習指導要領ノート集のmdを、AIに手で渡しやすいよう、校種・教科ごとに「1 告示とQA」「2 解説」「3 学習評価」にまとめたものです（{len(rows)}ファイル、約{s/1e4:.0f}万字）。本文は元のmdと同じです。

作成：上野振宇（共同作成：Claude）

## 渡し方
- **まず、使うファイルをダウンロードする。** GitHubでは、ファイルを開き、右上の下向き矢印（Download raw file）を押す。大きいファイルは画面に中身が表示されないことがあるが、ダウンロードはできる。
- **必要なものだけを渡す。** 目標や内容を調べるなら「1」、意味や指導の仕方なら「2」、評価なら「3」。
- 小・中・高を比べるときは、同じ教科の同じ種類を3つ渡す。
- 本文の中のリンクは、まとめ版では開けないことがある。リンクをたどるときは、元のファイルを使う。
- 福祉系高等学校等の指針は、高等学校 福祉の「1」にある。
- **字数の多いもの（下の表で20万字を超えるもの）は、一度に多く渡さない。** AIが一部だけを拾い読みして、見落とすことがある。
- 引用するときは、答えに示された「原典のページ」を原典PDFで確かめる。ページは元のファイルごとの範囲なので、1ページまでは絞れない。告示は `告示本文_項目一覧` のCSVで行ごとのページが分かる。

## 指示の例
> 添付した資料だけを使って答えてください。使った部分の「元のファイル」と「原典のページ」を示し、書かれていないことは「この資料にはない」と答えてください。

## 注意
- 実際に各AIに渡して正しく読めるかは、まだ試していない（2026-12-25）。答えは原典で確かめる。

## 入れていないもの
- 索引、目次・リンク集、`05_次期改訂の整理`、ファイルの終わりにあった整理用のリンク（本文ではないもの）。
- 高等学校の冊子の巻末にある中学校の告示。中学校の「1 告示とQA」を使う。

## 一覧
| ファイル | まとめた数 | 字数 |
|---|---:|---:|
'''+'\n'.join(f'| {a} | {b} | 約{c/1e4:.1f}万 |' for a,b,c in rows)+'\n'
    out['00_一覧と使い方.md']=g; return out
def check(repo,out):
    """作ったものを区切りで分け直し、元の本文と1字ずつ同じか、抜け・重なりがないかを調べる"""
    ng=[];seen=collections.Counter(); tot=0
    for n,t in out.items():
        if n.startswith('00_'): continue
        q=list(re.finditer(r'(?m)^# 《まとめ版 (\d+)/(\d+)》(.*)$',t))
        if not q or [int(x[1]) for x in q]!=list(range(1,int(q[0][2])+1)): ng.append((n,'番号'))
        for a,b in zip(q,q[1:]+[None]):
            c=t[a.end():b.start() if b else len(t)]; m=re.match(r'\n\n> 元のファイル：(.*?)  \n(?:> (?:資料|原典のページ|原典のURL|照合状況)：.*\n)*\n',c); f=m[1]; seen[f]+=1
            src=open(f'{repo}/{f}',encoding='utf-8',newline='').read(); src=re.sub(r'(?s)\A---\n.*?\n---\n','',src)
            for w in ('整理用ナビゲーション','CODEX ORGANIZATION','CODEX CURRICULUM NAV'):
                while (i:=src.find('<!-- BEGIN '+w))>=0: j=src.index('-->',src.index('<!-- END '+w,i))+3; src=src[:i].rstrip('\n')+src[j:].lstrip(' \t')
            x=c[m.end():].strip('\n'); tot+=len(x)
            if x!=src.strip('\n'): ng.append((n,f))
    al=[]
    for r,_,fs in os.walk(repo):
        rel=os.path.relpath(r,repo).replace(os.sep,'/')
        if re.match(r'0\d_',rel) and not rel.startswith(('00_索引','05_')) and '付録_中学校' not in rel: al+=[rel+'/'+f for f in fs if f.endswith('.md') and '索引' not in f and 'リンク集' not in f]
    ng+=[('入っていない',f) for f in al if f not in seen]+[('余分',f) for f in seen if f not in al]
    return ng,len(al),{f:c for f,c in seen.items() if c>1},tot
if __name__=='__main__':
    repo,o=sys.argv[1:3]; out=build(repo); ng,n,dup,tot=check(repo,out)
    print('まとめ版',len(out)-1,'ファイル／元のファイル',n,'／本文',tot,'字／小・中の両方に入れたもの',len(dup)); [print('  誤り：',*x) for x in ng[:20]]
    if ng: sys.exit(1)
    os.makedirs(o,exist_ok=True)
    for a,t in out.items(): open(f'{o}/{a}','w',encoding='utf-8',newline='').write(t)
