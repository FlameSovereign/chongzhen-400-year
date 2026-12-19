# -*- coding: utf-8 -*-
"""
崇祯四百年谱 · 站点构建脚本

用法：
    pip install markdown        （只需装一次）
    python build.py

读  src/ 里的读者版 md 和 ../06_图 里的交互图，
写  site/ ——整个 site 文件夹里的东西，就是要传上 GitHub 的全部。

改笔名：改 site/assets/config.js 里那一行（本脚本不会覆盖它）。
加新篇：在下面 BOOK 里照样子添一行，再跑一次。
"""
import html, json, pathlib, re, shutil
from urllib.parse import urlsplit
import xml.etree.ElementTree as etree
import markdown
from markdown.treeprocessors import Treeprocessor
from markdown.extensions import Extension

ROOT = pathlib.Path(__file__).resolve().parent
SRC, OUT = ROOT / 'src', ROOT / 'site'
# 交互图直接读设定集的 06_图（改了那边，重跑一次这边就跟上）；找不到再读本文件夹的 tu/
TU = ROOT.parent / '06_图' if (ROOT.parent / '06_图').is_dir() else ROOT / 'tu'

SITE_TITLE = '崇祯四百年谱'
NOINDEX = False          # True：各页加 noindex，搜索引擎不收录（只靠链接传）
SITE_URL = 'https://flamesovereign.github.io/chongzhen-400-year/'   # 上线后填网址，如 'https://用户名.github.io/仓库名/'：各页加 canonical，并生成 sitemap.xml
LICENSE_URL = 'https://creativecommons.org/licenses/by-nc-nd/4.0/deed.zh-hans'
LICENSE_HTML = (f'<span class="lic">文字采用 <a rel="license" href="{LICENSE_URL}">CC BY-NC-ND 4.0</a> 许可：'
                '转载请署名，不得商用，不得改编。</span>')

# (分组, 网址, 源文件, 小标题, 标题, 侧栏名)
BOOK = [
    ('卷首', 'xu', '卷首_序.md', '海国春秋', '序', '序'),
    ('卷首', 'juan1', '卷一_世界大势.md', '海国春秋 · 卷一', '世界大势', '卷一 · 世界大势'),
    ('卷二 · 大楚本纪', 'benji/fanli', '卷二_大楚本纪/00_凡例.md', '海国春秋 · 卷二 · 大楚本纪', '凡例', '凡例'),
    ('卷二 · 大楚本纪', 'benji/taizu', '卷二_大楚本纪/01_太祖武皇帝.md', '海国春秋 · 卷二 · 大楚本纪 · 第一', '太祖武皇帝', '第一 · 太祖武皇帝'),
    ('卷二 · 大楚本纪', 'benji/xiaozong', '卷二_大楚本纪/02_孝宗毅皇帝.md', '海国春秋 · 卷二 · 大楚本纪 · 第二', '孝宗毅皇帝', '第二 · 孝宗毅皇帝'),
    ('卷二 · 大楚本纪', 'benji/taizong', '卷二_大楚本纪/03_太宗文皇帝.md', '海国春秋 · 卷二 · 大楚本纪 · 第三', '太宗文皇帝', '第三 · 太宗文皇帝'),
    ('卷二 · 大楚本纪', 'benji/xianzong', '卷二_大楚本纪/04_宪宗肃皇帝.md', '海国春秋 · 卷二 · 大楚本纪 · 第四', '宪宗肃皇帝', '第四 · 宪宗肃皇帝'),
    ('卷二 · 大楚本纪', 'benji/renzong', '卷二_大楚本纪/05_仁宗和皇帝.md', '海国春秋 · 卷二 · 大楚本纪 · 第五', '仁宗和皇帝', '第五 · 仁宗和皇帝'),
    ('卷二 · 大楚本纪', 'benji/shizu', '卷二_大楚本纪/06_世祖成皇帝.md', '海国春秋 · 卷二 · 大楚本纪 · 第六', '世祖成皇帝', '第六 · 世祖成皇帝'),
    ('卷二 · 大楚本纪', 'benji/zhongzong', '卷二_大楚本纪/07_中宗明皇帝.md', '海国春秋 · 卷二 · 大楚本纪 · 第七', '中宗明皇帝', '第七 · 中宗明皇帝'),
    ('卷二 · 大楚本纪', 'benji/lizong', '卷二_大楚本纪/08_厉宗炀皇帝.md', '海国春秋 · 卷二 · 大楚本纪 · 第八', '厉宗炀皇帝', '第八 · 厉宗炀皇帝'),
    ('卷三 · 列国志', 'lieguo/siyuan', '卷三_列国志/01_四元帝国志.md', '海国春秋 · 卷三 · 列国志 · 第一', '四元帝国志', '第一 · 四元帝国志'),
    ('卷三 · 列国志', 'lieguo/qingzhou', '卷三_列国志/02_清州志.md', '海国春秋 · 卷三 · 列国志 · 第二', '清州志', '第二 · 清州志'),
    ('卷三 · 列国志', 'lieguo/shaeguo', '卷三_列国志/03_沙皇俄国志.md', '海国春秋 · 卷三 · 列国志 · 第三', '沙皇俄国志', '第三 · 沙皇俄国志'),
    ('卷三 · 列国志', 'lieguo/falanxi', '卷三_列国志/04_法兰西共和帝国志.md', '海国春秋 · 卷三 · 列国志 · 第四', '法兰西共和帝国志', '第四 · 法兰西共和帝国志'),
    ('卷三 · 列国志', 'lieguo/daying', '卷三_列国志/05_大英国志.md', '海国春秋 · 卷三 · 列国志 · 第五', '大英国志', '第五 · 大英国志'),
    ('卷三 · 列国志', 'lieguo/lading', '卷三_列国志/06_拉丁双帝国志.md', '海国春秋 · 卷三 · 列国志 · 第六', '拉丁双帝国志', '第六 · 拉丁双帝国志'),
    ('卷三 · 列国志', 'lieguo/aosiman', '卷三_列国志/07_奥斯曼帝国志.md', '海国春秋 · 卷三 · 列国志 · 第七', '奥斯曼帝国志', '第七 · 奥斯曼帝国志'),
    ('卷三 · 列国志', 'lieguo/dechuan', '卷三_列国志/08_德川幕府志.md', '海国春秋 · 卷三 · 列国志 · 第八', '德川幕府志', '第八 · 德川幕府志'),
    ('宗室勋贵志', 'zongshi/taizu', '诸志_宗室勋贵志/01_太祖二十一系.md', '大楚宗室勋贵志 · 卷上 · 宗室勋贵之变', '太祖：封建而削兵，不削仕途', '太祖 · 二十一系'),
    ('宗室勋贵志', 'zongshi/juexun', '诸志_宗室勋贵志/02_爵勋之制.md', '大楚宗室勋贵志 · 卷上 · 【一】之附', '爵勋之制：一个有底的滑梯', '爵勋之制'),
    ('宗室勋贵志', 'zongshi/quanxian', '诸志_宗室勋贵志/03_全衔之式.md', '大楚宗室勋贵志 · 卷上 · 【一】之附', '爵勋之制（续）：功臣号与全衔之式', '全衔之式'),
    ('宗室勋贵志', 'zongshi/sichao', '诸志_宗室勋贵志/04_太宗至厉宗.md', '大楚宗室勋贵志 · 卷上 · 宗室勋贵之变', '太宗 · 世祖 · 中宗 · 厉宗', '太宗至厉宗'),
    ('宗室勋贵志', 'zongshi/guobian', '诸志_宗室勋贵志/05_天平国变五幕.md', '大楚宗室勋贵志 · 附国变论', '天平国变五幕', '天平国变五幕'),
    ('宗室勋贵志', 'zongshi/fulun', '诸志_宗室勋贵志/06_附论二篇.md', '大楚宗室勋贵志 · 卷上 · 附论二篇', '外因与「小宗入大宗」', '附论二篇'),
    ('宗室勋贵志', 'zongshi/liangjing', '诸志_宗室勋贵志/07_两京与吴王.md', '大楚宗室勋贵志 · 卷中', '何以不成藩镇：两京与吴王', '卷中 · 两京与吴王'),
    ('宗室勋贵志', 'zongshi/xunnan', '诸志_宗室勋贵志/08_殉难勋.md', '大楚宗室勋贵志 · 附一之二', '殉难勋：忠武勋与宗室之骨', '殉难勋'),
    ('宗室勋贵志', 'zongshi/nvzhen', '诸志_宗室勋贵志/09_女真分治.md', '大楚宗室勋贵志 · 附一之三 · 附二', '女真三部之分治，与建州之裂', '女真分治 · 建州之结'),
    ('宗室勋贵志', 'zongshi/fulu', '诸志_宗室勋贵志/10_附录.md', '大楚宗室勋贵志 · 附录', '附录：演变诸表与大追赠', '附录 · 大追赠'),
    ('大楚逆臣传', 'nichen', '诸志_逆臣传.md', '大楚逆臣传', '逆臣传：降而又害人者', '逆臣传'),
]

# 侧栏大类：分组 → 大类（未列者归「海国春秋」）
PARTS = {'宗室勋贵志': '诸志', '大楚逆臣传': '诸志'}

# 交互图：(网址, 源文件, 名, 一句话)
TU_PAGES = [
    ('tu/zhiguan', '三兴大明_大楚职官志_修订版.html', '大楚职官志', '三公・三省・八部・十二寺・御史台・枢密院・五军・四海，可逐级展开'),
    ('tu/yutu', '大楚舆图_修订版_最新.html', '大楚舆图', '十七州、一百八十四郡、九边、节度使、四海舰队、都护府，图层可开可关'),
]

# 列国志一句（首页目录用）
LIEGUO_BLURB = {
    'lieguo/siyuan': '宗室共政，考绩汰庸',
    'lieguo/qingzhou': '海权三阶；三重封锁——不杀一人而困一国',
    'lieguo/shaeguo': '君权从未被制衡，故一切改革只活一代',
    'lieguo/falanxi': '以一人合三派；合之者人，非制',
    'lieguo/daying': '诸国之衰皆有其罪，独大英之衰无罪可指',
    'lieguo/lading': '同源异术，变量只有一个：谁把朝廷搬了过去',
    'lieguo/aosiman': '知弱而不弃；合法性不是改革的枷锁，是本钱',
    'lieguo/dechuan': '半开半封，学而不透——无人能决国是',
}

# 宗室勋贵志一句（首页目录用）
ZONGSHI_BLURB = {
    'zongshi/taizu': '亲王十四皆宗室，郡王八家皆勋贵，同书一卷',
    'zongshi/juexun': '代各一考；其下有底，其上无封',
    'zongshi/quanxian': '功臣号 · 散阶 · 勋 · 职事 · 爵，五梯并书',
    'zongshi/sichao': '利之门开；宗室自裂；制衡之极；买武勋之从',
    'zongshi/guobian': '自监国令至楚庙之火',
    'zongshi/fulun': '陆权联盟之将成；器可东渡，统不可东渡',
    'zongshi/liangjing': '一地二朝；北京陷而南京八部犹在',
    'zongshi/xunnan': '不问功，只问那一天',
    'zongshi/nvzhen': '不一体待之，乃分而治之；横竖回不去了',
    'zongshi/fulu': '演变、六案、向背、两京诸表；十六家全衔',
}

DEFAULT_AUTHOR = '风雷道人'
FAVICON = '<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=\'http://www.w3.org/2000/svg\' viewBox=\'0 0 64 64\'%3E%3Crect x=\'4\' y=\'4\' width=\'56\' height=\'56\' rx=\'6\' fill=\'%23a63a2b\'/%3E%3Ctext x=\'32\' y=\'44\' font-size=\'34\' text-anchor=\'middle\' fill=\'%23f5efe3\' font-family=\'serif\'%3E%E6%98%8E%3C/text%3E%3C/svg%3E">'


# ───────────────────────── markdown ─────────────────────────
class BookTree(Treeprocessor):
    """给标题编号、收集本篇目录、表格外套横滑框、标出按语段。"""
    def run(self, root):
        self.md.toc_items = []
        n, depth, out = 0, 0, []
        for el in list(root):
            text = ''.join(el.itertext())
            if el.tag in ('h2', 'h3', 'h4'):
                depth = 0
                n += 1
                el.set('id', f's{n}')
                if el.tag == 'h2':
                    self.md.toc_items.append((f's{n}', text.strip()))
                out.append(el)
                continue
            if el.tag == 'p' and re.fullmatch(r'\S{1,12}谨(?:序|识|跋)。?', text.strip()):
                el.set('class', 'sign')
                out.append(el)
                continue
            starts_an = text.lstrip().startswith('〔') or text.lstrip().startswith('**〔')
            if depth > 0 or starts_an:
                cls = el.get('class')
                el.set('class', (cls + ' an') if cls else 'an')
            depth = max(0, depth + text.count('〔') - text.count('〕'))
            if el.tag == 'table':
                ncol = len(el.find('thead').find('tr')) if el.find('thead') is not None else 0
                for td in el.iter('td'):          # 短格不折行（免得「蜀王」被挤成竖排两行）
                    if 0 < len(''.join(td.itertext()).strip()) <= 5:
                        td.set('class', 'nw')
                wrap = etree.Element('div', {'class': 'table-wrap' + (' wide' if ncol >= 5 else '')})
                wrap.append(el)
                out.append(wrap)
            else:
                out.append(el)
        for el in list(root):
            root.remove(el)
        for el in out:
            root.append(el)


class BookExt(Extension):
    def extendMarkdown(self, md):
        md.treeprocessors.register(BookTree(md), 'booktree', 5)


def md_to_html(text):
    md = markdown.Markdown(extensions=['tables', 'nl2br', 'sane_lists', BookExt()])
    body = md.convert(text)
    return body, md.toc_items


def strip_titles(text):
    lines = text.split('\n')
    while lines and (lines[0].startswith('# ') or not lines[0].strip()):
        lines.pop(0)
    return '\n'.join(lines)


def plain(text, n=110):
    t = re.sub(r'[#>*|〔〕\-]', '', text)
    t = re.sub(r'\s+', '', t)
    return t[:n]


# ───────────────────────── 模板 ─────────────────────────
def rel(from_slug, to_path):
    depth = from_slug.count('/')
    return '../' * depth + to_path


def esc(s):
    return html.escape(s, quote=True)


HEAD_SCRIPT = """<script>(function(){try{var d=document.documentElement,s=localStorage;var t=s.getItem('sx-theme');if(t)d.setAttribute('data-theme',t);var m=s.getItem('sx-mode');if(m)d.setAttribute('data-mode',m);var f=s.getItem('sx-fs');if(f)d.style.setProperty('--fs',f+'px');}catch(e){}})();</script>"""


def sidebar(cur_slug, toc):
    parts = [f'<a class="nav-home{" on" if cur_slug == "index" else ""}" href="{rel(cur_slug, "index.html")}">{SITE_TITLE}</a>']
    group = part = None
    for g, slug, _, _, _, label in BOOK:
        if g != group:
            if group is not None:
                parts.append('</ul>')
            if PARTS.get(g, '海国春秋') != part:
                part = PARTS.get(g, '海国春秋')
                parts.append(f'<div class="nav-group">{esc(part)}</div>')
            group = g
            if g == '卷首':
                parts.append('<ul class="nav-list">')
            else:
                parts.append(f'<div class="nav-sub">{esc(g)}</div><ul class="nav-list">')
        on = slug == cur_slug
        parts.append(f'<li><a class="{"on" if on else ""}" href="{rel(cur_slug, slug + ".html")}"{" aria-current=page" if on else ""}>{esc(label)}</a>')
        if on and toc:
            parts.append('<ul class="toc">' + ''.join(
                f'<li><a href="#{i}">{esc(t)}</a></li>' for i, t in toc) + '</ul>')
        parts.append('</li>')
    parts.append('</ul>')
    parts.append('<div class="nav-group">图志</div><ul class="nav-list">')
    for slug, _, name, _ in TU_PAGES:
        parts.append(f'<li><a href="{rel(cur_slug, slug + ".html")}">{esc(name)}<span class="ext">图</span></a></li>')
    parts.append('</ul>')
    parts.append('<div class="nav-group">正文</div><ul class="nav-list"><li><span class="nav-wait">待续</span></li></ul>')
    return '\n'.join(parts)


def page(cur_slug, title, description, main_html, toc=None, extra_class='', head_extra='', canonical=True):
    css = rel(cur_slug, 'assets/style.css')
    js = rel(cur_slug, 'assets/site.js')
    cfg = rel(cur_slug, 'assets/config.js')
    robots = '<meta name="robots" content="noindex">' if NOINDEX else ''
    full_title = SITE_TITLE if cur_slug == 'index' else f'{title} · {SITE_TITLE}'
    canon = ''
    if SITE_URL and canonical:
        url = SITE_URL.rstrip('/') + '/' + ('' if cur_slug == 'index' else cur_slug + '.html')
        canon = f'<link rel="canonical" href="{esc(url)}">\n<meta property="og:url" content="{esc(url)}">\n'
    return f"""<!doctype html>
<html lang="zh-Hans">
<head>
<meta charset="utf-8">
{head_extra}<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(description)}">
<meta property="og:title" content="{esc(full_title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:site_name" content="{SITE_TITLE}">
<meta property="og:type" content="book">
{canon}{robots}
{FAVICON}
<link rel="stylesheet" href="{css}">
{HEAD_SCRIPT}
</head>
<body class="{extra_class}">
<a class="skip" href="#main">跳到正文</a>
<header class="bar">
  <button class="tool menu" id="menuBtn" aria-label="目录" aria-controls="side" aria-expanded="false">目</button>
  <a class="brand" href="{rel(cur_slug, 'index.html')}">{SITE_TITLE}</a>
  <div class="tools">
    <button class="tool" id="modeBtn" aria-label="竖排／横排" title="竖排／横排">竖</button>
    <button class="tool" id="themeBtn" aria-label="日间／夜间" title="日间／夜间">夜</button>
    <button class="tool" id="fsDown" aria-label="字小一号" title="字小一号">小</button>
    <button class="tool" id="fsUp" aria-label="字大一号" title="字大一号">大</button>
  </div>
</header>
<nav class="side" id="side" aria-label="全书目录">
{sidebar(cur_slug, toc)}
</nav>
<div class="scrim" id="scrim" hidden></div>
<main id="main" class="main">
{main_html}
</main>
<script src="{cfg}"></script>
<script src="{js}"></script>
</body>
</html>
"""


def article_page(i, author):
    g, slug, src, kicker, title, label = BOOK[i]
    raw = (SRC / src).read_text(encoding='utf-8')
    body_md = strip_titles(raw)
    body, toc = md_to_html(body_md)
    prev_ = BOOK[i - 1] if i > 0 else None
    next_ = BOOK[i + 1] if i + 1 < len(BOOK) else None
    pn = '<nav class="pn" aria-label="上下篇">'
    pn += (f'<a class="prev" href="{rel(slug, prev_[1] + ".html")}"><small>上一篇</small>{esc(prev_[5])}</a>'
           if prev_ else f'<a class="prev" href="{rel(slug, "index.html")}"><small>返回</small>首页</a>')
    pn += (f'<a class="next" href="{rel(slug, next_[1] + ".html")}"><small>下一篇</small>{esc(next_[5])}</a>'
           if next_ else f'<a class="next" href="{rel(slug, "index.html")}"><small>卷终</small>返回首页</a>')
    pn += '</nav>'
    main_html = f"""<article class="reader" id="reader">
<header class="art-head">
<p class="kicker">{esc(kicker)}</p>
<h1 class="title">{esc(title)}</h1>
</header>
<div class="art-body">
{body}
</div>
</article>
{pn}
<footer class="foot"><span data-author>{esc(author)}</span> · {SITE_TITLE}{LICENSE_HTML}</footer>"""
    desc = f'{kicker} · {title}。' + plain(body_md)
    return slug, page(slug, f'{title}（{kicker}）', desc, main_html, toc)


def index_page(author):
    def link(slug, label):
        return f'<a href="{slug}.html">{esc(label)}</a>'
    benji = [b for b in BOOK if b[0].startswith('卷二')]
    lieguo = [b for b in BOOK if b[0].startswith('卷三')]
    benji_html = ''.join(f'<li>{link(b[1], b[5])}</li>' for b in benji)
    lieguo_html = ''.join(
        f'<li>{link(b[1], b[5])}<span class="blurb">{esc(LIEGUO_BLURB.get(b[1], ""))}</span></li>' for b in lieguo)
    zongshi_html = ''.join(
        f'<li>{link(b[1], b[5])}<span class="blurb">{esc(ZONGSHI_BLURB.get(b[1], ""))}</span></li>'
        for b in BOOK if b[0] == '宗室勋贵志')
    tu_html = ''.join(f'<li><a href="{s}.html">{esc(n)}</a><span class="blurb">{esc(d)}</span></li>'
                      for s, _, n, d in TU_PAGES)
    main_html = f"""<div class="home">
<header class="hero">
  <div class="seal" aria-hidden="true"><span>崇</span><span>祯</span></div>
  <h1 class="book">{SITE_TITLE}</h1>
  <p class="byline"><span data-author>{esc(author)}</span>　著</p>
  <p class="premise">海国。<b>大明爆炸</b>（一八二三）之后，辽王世子<b>徐元曜</b>复明号，是为<b>三兴大明</b>。</p>
  <p class="era">海国元年＝大楚立国＝西元一六八〇　·　大明爆炸＝海国一四四＝一八二三　·　三兴元年＝海国一四六＝一八二五</p>
  <p class="start"><a class="btn" href="xu.html">从序读起</a></p>
</header>

<section class="shelf">
  <h2>卷首　海国春秋</h2>
  <div class="vol">
    <h3>{link('xu', '序')}</h3>
    <p class="vol-note">野史不系于朝，不仰天子之色，故可书其不忍言者，述其不敢言者。——野史氏</p>
  </div>
  <div class="vol">
    <h3>{link('juan1', '卷一 · 世界大势')}</h3>
    <p class="vol-note">一城不下，两教不绝；海陆初分；两次王冠战争；四世八帝，百四十四年；天平七年，一人夺国；火中之种。</p>
  </div>
  <div class="vol">
    <h3>卷二 · 大楚本纪</h3>
    <p class="vol-note">四世八帝，自广元至天平。</p>
    <ul class="toc-list cols">{benji_html}</ul>
  </div>
  <div class="vol">
    <h3>卷三 · 列国志</h3>
    <p class="vol-note">诸篇各据其国之史；同一事而两说者，一仍其旧，不强合之。纪事皆止于大明爆炸之岁（一八二三）。</p>
    <ul class="toc-list">{lieguo_html}</ul>
  </div>
</section>

<section class="shelf">
  <h2>诸志</h2>
  <div class="vol">
    <h3>{link('zongshi/taizu', '大楚宗室勋贵志 · 附国变论')}</h3>
    <p class="vol-note">大楚何以坏；既坏，何以不成藩镇割据。</p>
    <ul class="toc-list">{zongshi_html}</ul>
  </div>
  <div class="vol">
    <h3>{link('nichen', '大楚逆臣传')}</h3>
    <p class="vol-note">降而又害人者，入此传。忠臣挂在殿上，逆臣挂在靶上。</p>
  </div>
</section>

<section class="shelf">
  <h2>图志</h2>
  <ul class="toc-list">{tu_html}</ul>
</section>

<section class="shelf">
  <h2>正文</h2>
  <p class="wait">《{SITE_TITLE}》正文，待续。</p>
</section>
</div>
<footer class="foot"><span data-author>{esc(author)}</span> · {SITE_TITLE}{LICENSE_HTML}</footer>"""
    desc = f'《{SITE_TITLE}》。海国。大明爆炸（一八二三）之后，辽王世子徐元曜复明号，是为三兴大明。卷首《海国春秋》：世界大势、大楚本纪、列国志；诸志：大楚宗室勋贵志、大楚逆臣传。'
    return page('index', SITE_TITLE, desc, main_html, None, 'is-home')


def notfound_page(author):
    main_html = f"""<div class="home"><header class="hero">
<h1 class="book">此页不存</h1>
<p class="premise">或已移去，或本无其篇。</p>
<p class="start"><a class="btn" href="./index.html">返回首页</a></p>
</header></div>"""
    # 404 可能出现在任何一层网址下（如 /仓库名/zongshi/不存在.html）：先定出站点根，再解析样式与链接
    skipfix = ('<script>document.addEventListener("DOMContentLoaded",function(){'
               'var a=document.querySelector("a.skip");if(a)a.setAttribute("href",location.pathname+"#main");});</script>\n')
    if SITE_URL:                                   # 网址已定：直接写死站点根
        root = urlsplit(SITE_URL.rstrip('/') + '/').path
        return page('index', '此页不存', '此页不存', main_html, None, 'is-home',
                    f'<base href="{esc(root)}">\n' + skipfix, canonical=False)
    tops = sorted({b[1].split('/')[0] for b in BOOK if '/' in b[1]} | {t[0].split('/')[0] for t in TU_PAGES} | {'assets'})
    base = ('<script>(function(){var s=location.pathname.split("/").filter(Boolean),k=' + json.dumps(tops) +
            ',r=(s.length>1&&k.indexOf(s[0])<0)?"/"+s[0]+"/":"/",b=document.createElement("base");'
            'b.href=r;document.head.appendChild(b);document.addEventListener("DOMContentLoaded",function(){'
            'var a=document.querySelector("a.skip");if(a)a.setAttribute("href",location.pathname+"#main");});})();</script>\n')
    return page('index', '此页不存', '此页不存', main_html, None, 'is-home', base, canonical=False)


# ───────────────────────── 交互图 ─────────────────────────
def clean_tu(s, slug):
    s = re.sub('〔\u5929\u91ce(?:裁定|指正)[^〕]*〕', '', s)   # 作者批注
    s = re.sub(r'〔\d\d-\d\d[^〕]*〕', '', s)          # 〔09-24 补〕之类的改稿日期戳
    s = s.replace('（修订版）', '').replace('修订版：', '')
    s = s.replace('<title>三兴大明 · ', f'<title>{SITE_TITLE} · ', 1)
    s = re.sub(r' · 建置稿 \d\d-\d\d \d\d:\d\d', '', s)
    back = (f'<a href="{rel(slug, "index.html")}" id="sx-back" '
            'style="position:fixed;left:12px;bottom:14px;z-index:2147483000;'
            'font:600 14px/1 \'Songti SC\',\'Noto Serif CJK SC\',\'SimSun\',serif;'
            'color:#f5efe3;background:#a63a2b;padding:9px 13px;border-radius:999px;'
            'text-decoration:none;box-shadow:0 2px 8px rgba(0,0,0,.25)">‹ ' + SITE_TITLE + '</a>')
    robots = '<meta name="robots" content="noindex">' if NOINDEX else ''
    if robots:
        s = s.replace('<head>', '<head>' + robots, 1)
    if 'rel="icon"' not in s:
        s = s.replace('</head>', FAVICON + '\n</head>', 1)
    assert s.count('</body>') == 1
    return s.replace('</body>', back + '\n</body>')


# ───────────────────────── main ─────────────────────────
def read_author():
    cfg = OUT / 'assets' / 'config.js'
    if cfg.exists():
        m = re.search(r'author\s*:\s*"([^"]*)"', cfg.read_text(encoding='utf-8'))
        if m and m.group(1).strip():
            return m.group(1).strip()
    return DEFAULT_AUTHOR


def main():
    (OUT / 'assets').mkdir(parents=True, exist_ok=True)
    cfg = OUT / 'assets' / 'config.js'
    if not cfg.exists():
        cfg.write_text('// 改笔名：只改引号里的字，保存即可。\n'
                       f'window.SITE = {{ author: "{DEFAULT_AUTHOR}" }};\n', encoding='utf-8')
    author = read_author()
    for name in ('style.css', 'site.js'):
        shutil.copyfile(ROOT / 'assets' / name, OUT / 'assets' / name)
    (OUT / '.nojekyll').write_text('', encoding='utf-8')

    written = []
    for i in range(len(BOOK)):
        slug, doc = article_page(i, author)
        p = OUT / (slug + '.html')
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(doc, encoding='utf-8')
        written.append(p)
    (OUT / 'index.html').write_text(index_page(author), encoding='utf-8')
    (OUT / '404.html').write_text(notfound_page(author), encoding='utf-8')
    for slug, src, _, _ in TU_PAGES:
        if not (TU / src).exists():
            print(f'〔略过〕找不到交互图：{TU / src}')
            continue
        p = OUT / (slug + '.html')
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(clean_tu((TU / src).read_text(encoding='utf-8'), slug), encoding='utf-8')
        written.append(p)
    if SITE_URL and not NOINDEX:                  # 供搜索引擎：站点地图（及站在域名根时的 robots.txt）
        home = SITE_URL.rstrip('/') + '/'
        urls = [home] + [home + b[1] + '.html' for b in BOOK] + [home + t[0] + '.html' for t in TU_PAGES]
        (OUT / 'sitemap.xml').write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + ''.join(f'  <url><loc>{esc(u)}</loc></url>\n' for u in urls) + '</urlset>\n', encoding='utf-8')
        if urlsplit(home).path in ('', '/'):
            (OUT / 'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {home}sitemap.xml\n', encoding='utf-8')
    print(f'已生成 {len(written) + 2} 页 → {OUT}')
    print(f'署名：{author}')


if __name__ == '__main__':
    main()
