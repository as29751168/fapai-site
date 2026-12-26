"""/list 新篩選（2026-12-05 Anna：「瀏覽性很差、根本沒有邏輯」「要像透明房訊一樣有進階勾選，可以選一樓也可以選大樓」）
- 所有篩選寫進網址參數（逗號存多選）：c 縣市、a 地區、y 類型、r 拍次、j 點交、p 價格（萬，lo-hi）、z 坪數（lo-hi）、d 開標天數（lo-hi 或 hi）、q 關鍵字、s 排序、ph=1 只看有實拍照
  舊參數相容：cs→c、t→y
- 手機頂部只留一列：縣市＋搜尋＋「篩選(n)」；其他條件在抽屜裡用勾選框，「套用（顯示 N 件）」即時算件數
- 套用後上方顯示摘要膠囊（點 × 移除），畫面上的控制項永遠等於實際套用的條件（12/05「一樓只顯示 3 筆」就是舊版藏著看不到的條件）
- 每次顯示 30 件＋「再看 30 件」；返回時恢復已載入數量（sessionStorage）與捲動位置（UX_JS）
"""
import html
import json

e = lambda s: html.escape(str(s), quote=True)
TYPES_HIDE = {"其它"}   # 12/05 Anna：類型不給選「其它」
ROUNDS = [("1", "第1拍"), ("2", "第2拍"), ("3", "第3拍"), ("4", "最後一拍"), ("9", "公告應買")]
DELIV = ["點交", "不點交"]
PRICE = [("0-500", "500萬以下"), ("500-1000", "500～1000萬"), ("1000-2000", "1000～2000萬"), ("2000-3000", "2000～3000萬"), ("3000-99999", "3000萬以上")]
PING = [("0-20", "20坪以下"), ("20-35", "20～35坪"), ("35-50", "35～50坪"), ("50-99999", "50坪以上")]
AGE = [("0-5", "5年內"), ("0-10", "10年內"), ("0-20", "20年內"), ("20-30", "20～30年"), ("30-999", "30年以上")]   # 2026-12-25 Anna「多加屋齡篩選」
DAYS = [("0-7", "7天內"), ("3-14", "3～14天"), ("0-30", "30天內")]

CSS = """<style>
.l2top{display:flex;gap:6px;align-items:center;margin:8px 0}.l2top select,.l2top input{height:44px;border:1px solid #c9c2b2;border-radius:8px;padding:0 8px;font-size:15px;background:#fff;min-width:0}
.l2top select{flex:0 0 96px}.l2top input{flex:1 1 auto}.l2top button{flex:0 0 auto;height:44px;padding:0 12px;border-radius:8px;border:0;background:#ffd84d;color:#12324f;font-size:15px;font-weight:700}
.l2pills{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:4px 0 10px}.l2pills button{border:1px solid #1d3b53;background:#eef3f7;color:#1d3b53;border-radius:999px;padding:6px 10px;font-size:14px;min-height:36px}
.l2pills .n{font-weight:700;color:inherit;margin-right:4px}.lv-hero .goback,.lv-hero .ls{display:none!important}.l2pills .clr{background:#fff;border-color:#c9c2b2;color:#666}
#l2more[hidden]{display:none!important}#l2more{display:block;width:100%;max-width:420px;margin:16px auto;height:48px;border-radius:8px;border:1.5px solid #1d3b53;background:#fff;color:#1d3b53;font-size:16px;font-weight:700}
#l2dr{position:fixed;inset:0;z-index:60;background:rgba(0,0,0,.4);display:flex;justify-content:flex-end}#l2dr[hidden]{display:none}
#l2dr .pn{background:#fff;width:min(420px,100%);height:100%;display:flex;flex-direction:column}#l2dr .hd2{display:flex;justify-content:space-between;align-items:center;padding:12px 16px;border-bottom:1px solid #eee;font-weight:700;font-size:17px}
#l2dr .hd2 button{min-width:44px;min-height:44px;border:0;background:none;font-size:24px}#l2dr .bd{overflow:auto;padding:8px 16px 16px;flex:1}
#l2dr fieldset{border:0;margin:0 0 14px;padding:0}#l2dr legend{font-weight:700;margin:6px 0;font-size:15px}#l2dr .ops{display:flex;flex-wrap:wrap;gap:8px}
#l2dr label{display:inline-flex;align-items:center;gap:6px;border:1px solid #c9c2b2;border-radius:8px;padding:8px 10px;min-height:40px;font-size:15px;cursor:pointer}#l2dr label:has(input:checked){border-color:#1d3b53;background:#eef3f7;font-weight:700}
#l2dr input[type=checkbox],#l2dr input[type=radio]{width:18px;height:18px}#l2dr select{height:44px;border:1px solid #c9c2b2;border-radius:8px;padding:0 8px;font-size:15px;width:100%}
#l2dr .ft{display:flex;gap:8px;padding:12px 16px;border-top:1px solid #eee}#l2dr .ft button{flex:1;height:48px;border-radius:8px;font-size:16px;font-weight:700}#l2dr .rs{background:#fff;border:1px solid #c9c2b2;color:#333}#l2dr .ap{background:#05a14b;border:0;color:#fff;flex:2!important}
.l2pills .shl{background:#ffd84d;border-color:#ffd84d;color:#12324f;font-weight:700;min-height:44px;padding:6px 14px}
#l2bar{position:fixed;left:0;right:0;top:0;z-index:19;display:flex;align-items:center;gap:8px;background:#12324f;color:#fff;padding:6px 12px;transition:top .25s}#l2bar[hidden]{display:none}#l2bar b{flex:1;font-size:15px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}#l2bar button{min-height:44px;padding:0 16px;border:0;border-radius:999px;background:#ffd84d;color:#12324f;font-size:15px;font-weight:700}
#l2sh{position:fixed;inset:0;z-index:70;background:rgba(0,0,0,.4);display:flex;align-items:flex-end;justify-content:center}#l2sh[hidden]{display:none}#l2sh>div{background:#fff;color:#12324f;width:100%;max-width:420px;border-radius:14px 14px 0 0;padding:16px;display:flex;flex-direction:column;gap:8px}#l2sh a,#l2sh button{min-height:48px;border:1px solid #c9c2b2;border-radius:8px;background:#fff;color:#12324f;font-size:16px;display:flex;align-items:center;justify-content:center;text-decoration:none}
</style>"""


def html_block(items, area_of, round_of):
    cities = sorted({area_of(x)[:2] for x in items}, key=lambda c: ({"台北": 0, "新北": 1, "桃園": 2}.get(c, 3), c))
    areas = {}
    for x in items: areas.setdefault(area_of(x)[:2], set()).add(area_of(x))
    types = [t for t in ["一樓", "公寓", "大樓", "透天"] if any(x["類型"] == t for x in items)] + sorted({x["類型"] for x in items} - {"一樓", "公寓", "大樓", "透天"} - TYPES_HIDE)
    cb = lambda name, v, lab: f'<label><input type="checkbox" name="{name}" value="{e(v)}">{e(lab)}</label>'
    rb = lambda name, v, lab: f'<label><input type="radio" name="{name}" value="{e(v)}">{e(lab)}</label>'
    fs = lambda leg, inner: f'<fieldset><legend>{leg}</legend><div class="ops">{inner}</div></fieldset>'
    top = ('<div class="l2top"><select id="l2c" aria-label="縣市"><option value="">全台</option>' + "".join(f"<option>{e(c)}</option>" for c in cities)
           + '<option value="*" hidden>多個縣市</option></select><input id="l2q" type="search" enterkeyhint="search" placeholder="地址、社區、路名" aria-label="搜尋">'
           + '<button id="l2fb" type="button" aria-haspopup="dialog">篩選<span id="l2fn"></span></button></div><div class="l2pills" id="l2pl" aria-live="polite"></div>')
    dr = ('<div id="l2bar" hidden><b id="l2bt"></b><button type="button" id="l2bb">分享清單</button></div><div id="l2sh" hidden role="dialog" aria-label="分享這份清單"><div><b>分享這份清單</b><a id="l2sl" target="_blank" rel="noopener">LINE 分享</a><button type="button" id="l2sc">複製連結</button><button type="button" id="l2sx">取消</button></div></div>'
          '<div id="l2dr" hidden role="dialog" aria-modal="true" aria-label="篩選條件"><div class="pn"><div class="hd2">篩選條件<button type="button" id="l2x" aria-label="關閉">×</button></div><div class="bd">'
          + fs("縣市（可複選）", "".join(cb("c", c, c) for c in cities))
          + '<fieldset id="l2af"><legend>地區（可複選，先選縣市）</legend><div class="ops" id="l2ao"></div></fieldset>'
          + fs("類型（可複選）", "".join(cb("y", t, t) for t in types))
          + fs("拍次（可複選）", "".join(cb("r", v, l) for v, l in ROUNDS))
          + fs("點交（可複選）", "".join(cb("j", v, v) for v in DELIV))
          + fs("價格", rb("p", "", "不拘") + "".join(rb("p", v, l) for v, l in PRICE))
          + fs("坪數（權狀總坪數）", rb("z", "", "不拘") + "".join(rb("z", v, l) for v, l in PING))
          + fs("屋齡", rb("g", "", "不拘") + "".join(rb("g", v, l) for v, l in AGE))
          + fs("開標日期", rb("d", "", "不拘") + "".join(rb("d", v, l) for v, l in DAYS))
          + fs("照片", cb("ph", "1", "只看有實拍照"))
          + '<fieldset><legend>排序</legend><select id="l2s"><option value="">預設</option><option value="da">開標日期近→遠</option><option value="pa">價格低→高</option><option value="pd">價格高→低</option><option value="dd">開標日期遠→近</option></select></fieldset>'
          + '</div><div class="ft"><button type="button" class="rs" id="l2rs">全部清除</button><button type="button" class="ap" id="l2ap">套用</button></div></div></div>')
    data = json.dumps({c: sorted(v) for c, v in areas.items()}, ensure_ascii=False)
    return CSS + top, dr, f'<button type="button" id="l2more" hidden>再看 30 件</button><script type="application/json" id="l2areas">{data}</script>' + JS


JS = r"""<script>(function(){var d=document,$=function(i){return d.getElementById(i)},g=$('g');if(!g)return;
var cards=[].slice.call(g.children),orig=cards.slice(),PER=30,K=['c','a','y','r','j','p','z','g','d','q','s','ph','k'],MULTI={c:1,a:1,y:1,r:1,j:1};
var AREAS=JSON.parse($('l2areas').textContent),LAB={p:{},z:{},g:{},d:{}};
[].forEach.call(d.querySelectorAll('#l2dr input[type=radio]'),function(i){LAB[i.name][i.value]=i.parentNode.textContent});
function today(n){var t=new Date(Date.now()+8*3600e3+n*864e5);return (t.getUTCFullYear()-1911)*10000+(t.getUTCMonth()+1)*100+t.getUTCDate()}
function parse(){var Q=new URLSearchParams(location.search),S={};K.forEach(function(k){var v=Q.get(k)||'';S[k]=MULTI[k]?(v?v.split(','):[]):v});
 if(Q.get('cs')&&!S.c.length)S.c=Q.get('cs').split(',');if(Q.get('t')&&!S.y.length)S.y=Q.get('t').split(',');
 if(S.d&&S.d.indexOf('-')<0)S.d='0-'+S.d;return S}
function rng(v){var a=(v||'').split('-');return [+a[0]||0,a[1]?+a[1]:1e12]}
function ok(c,S,skip){var D=c.dataset;
 if(skip!=='c'&&S.c.length&&S.c.indexOf(D.c)<0)return false;if(skip!=='a'&&S.a.length&&S.a.indexOf(D.a)<0)return false;
 if(S.y.length&&S.y.indexOf(D.y)<0)return false;if(S.r.length&&!S.r.some(function(r){return r==='4'?+D.r>=4&&+D.r<9:+D.r===+r}))return false;
 if(S.j.length&&S.j.indexOf(D.j)<0)return false;
 if(S.p){var p=rng(S.p),v=+D.p/10000;if(!(v>=p[0]&&v<p[1]))return false}
 if(S.z){var z=rng(S.z),w=+D.z;if(!D.z||!(w>=z[0]&&w<z[1]))return false}
 if(S.g){var ga=rng(S.g),ag=D.g;if(ag===undefined||ag===''||!(+ag>=ga[0]&&+ag<=ga[1]))return false}
 if(S.d){var dd=rng(S.d),k=+D.d;if(!(k>=today(dd[0])&&k<=today(dd[1])))return false}
 if(S.q){var q=S.q.trim().split(/\s+/);if(!q.every(function(w){return D.t.indexOf(w)>-1}))return false}
 if(S.ph&&c.hasAttribute('data-n'))return false;if(S.k&&!(+D.k>0))return false;return true}
function count(S){var n=0;cards.forEach(function(c){if(ok(c,S))n++});return n}
function qs(S){var o=[];K.forEach(function(k){var v=MULTI[k]?S[k].join(','):S[k];if(v)o.push(k+'='+encodeURIComponent(v).replace(/%2C/g,','))});return o.length?'?'+o.join('&'):''}
var S=parse(),nk='ln:'+location.pathname+qs(S),shown=PER;try{shown=Math.max(PER,+sessionStorage.getItem(nk)||PER)}catch(e){}
function render(keep){var arr=S.s?cards.slice().sort(function(x,y){var X=x.dataset,Y=y.dataset;return S.s==='pa'?X.p-Y.p:S.s==='pd'?Y.p-X.p:S.s==='da'?X.d-Y.d:Y.d-X.d}):orig;
 arr.forEach(function(c){g.appendChild(c)});var n=0,m=0;arr.forEach(function(c){var y=ok(c,S);if(y){n++;c.style.display=n<=shown?'':'none';if(n<=shown)m++}else c.style.display='none'});
 var lm=$('l2more');lm.hidden=n<=shown;lm.style.display=n<=shown?'none':'';if(n>shown)lm.textContent='再看 '+Math.min(PER,n-shown)+' 件（還有 '+(n-shown)+' 件）';
 var u=location.pathname+qs(S);try{history.replaceState(history.state,'',u)}catch(e){}nk='ln:'+u;try{sessionStorage.setItem(nk,shown)}catch(e){}
 // 畫面上的控制項＝實際條件
 $('l2c').value=S.c.length===1?S.c[0]:S.c.length>1?'*':'';$('l2q').value=S.q;
 var nf=S.a.length+S.y.length+S.r.length+S.j.length+(S.p?1:0)+(S.z?1:0)+(S.g?1:0)+(S.d?1:0)+(S.ph?1:0)+(S.k?1:0)+(S.s?1:0)+(S.c.length>1?1:0);$('l2fn').textContent=nf?'('+nf+')':'';
 var pl=$('l2pl');pl.innerHTML='';var sp=d.createElement('span');sp.className='n';sp.textContent='共 '+n+' 件';pl.appendChild(sp);
 function pill(t,f){var b=d.createElement('button');b.type='button';b.textContent=t+' ×';b.setAttribute('aria-label','移除 '+t);b.onclick=function(){f();shown=PER;render()};pl.appendChild(b)}
 var sb=d.createElement('button');sb.type='button';sb.className='shl';sb.textContent='分享這份清單';sb.onclick=share;pl.appendChild(sb);N=n;$('l2bt').textContent=name()+' '+n+' 件';
 S.c.forEach(function(v){pill(v,function(){S.c=S.c.filter(function(x){return x!==v});S.a=S.a.filter(function(a){return S.c.indexOf(a.slice(0,2))>-1})})});
 S.a.forEach(function(v){pill(v,function(){S.a=S.a.filter(function(x){return x!==v})})});
 S.y.forEach(function(v){pill(v,function(){S.y=S.y.filter(function(x){return x!==v})})});
 S.r.forEach(function(v){pill(v==='9'?'公告應買':v==='4'?'最後一拍':'第'+v+'拍',function(){S.r=S.r.filter(function(x){return x!==v})})});
 S.j.forEach(function(v){pill(v,function(){S.j=S.j.filter(function(x){return x!==v})})});
 ['p','z','g','d'].forEach(function(k){if(S[k])pill((LAB[k][S[k]]||S[k]).trim(),function(){S[k]=''})});
 if(S.q)pill('「'+S.q+'」',function(){S.q=''});if(S.ph)pill('有實拍照',function(){S.ph=''});if(S.k)pill('比實登便宜',function(){S.k=''});
 if(nf||S.c.length||S.q){var cl=d.createElement('button');cl.type='button';cl.className='clr';cl.textContent='全部清除';cl.onclick=function(){K.forEach(function(k){S[k]=MULTI[k]?[]:''});shown=PER;render()};pl.appendChild(cl)}
 var h=$('l2h');if(h){var dl=S.d?(LAB.d[S.d]||'').trim():'';h.innerHTML=(S.c.length?S.c.join('、')+' ':'全部')+(dl?dl+'開標 ':'')+'<mark>法拍屋</mark>'+(S.y.length?' '+S.y.join('、'):'')+'（'+n+' 件）'}
 if(!keep&&window.L2SCROLL)$('l2pl').scrollIntoView({block:'start'});window.L2SCROLL=1}
// 12/07 Anna「要把這個搜尋頁發給客戶，沒有分享鍵」：網址帶完整條件＋utm；n、f 給 LINE 預覽用（functions/_middleware.js）
var N=0;function name(){var a=S.a.length?S.a.slice(0,3).join('、'):S.c.length?S.c.slice(0,3).join('、')+(S.c.length>3?'等':''):'全台';
 var t=S.y.join('、');if(S.q&&t.indexOf(S.q)<0&&a.indexOf(S.q)<0)t+=S.q;return a+(S.d&&LAB.d[S.d]?' '+LAB.d[S.d].trim().replace(/內?$/,'')+'內開標':'')+t+'法拍'}
function shUrl(m){var f=[].filter.call(g.children,function(c){return c.style.display!=='none'})[0],q=qs(S);return location.origin+'/list'+(q?q+'&':'?')+'n='+N+(f?'&f='+f.getAttribute('href').split('/').pop():'')+'&utm_source=share&utm_medium='+m}
function share(){var T=name()+' '+N+' 件｜Tomin104 法拍網 Pitt&Anna';
 if(navigator.share){navigator.share({title:T,text:T,url:shUrl('native')}).catch(function(){});return}
 var w=$('l2sh');w.hidden=false;$('l2sl').href='https://social-plugins.line.me/lineit/share?url='+encodeURIComponent(shUrl('line'))+'&text='+encodeURIComponent(T);
 $('l2sc').textContent='複製連結';$('l2sc').onclick=function(){var u=T+'\n'+shUrl('copy'),b=this;try{navigator.clipboard.writeText(u).then(function(){b.textContent='已複製，貼給客人就好'},function(){prompt('複製這段文字',u)})}catch(e){prompt('複製這段文字',u)}};
 w.onclick=function(ev){if(ev.target===w||ev.target.id==='l2sx')w.hidden=true}}
$('l2bb').onclick=share;
function bar(){var r=$('l2pl').getBoundingClientRect(),h=d.querySelector('header.top'),hh=h&&!h.classList.contains('hd-hide')?Math.max(0,h.getBoundingClientRect().bottom):0;$('l2bar').hidden=r.bottom>hh;$('l2bar').style.top=hh+'px'}
addEventListener('scroll',function(){bar();clearTimeout(bar.t);bar.t=setTimeout(bar,320)},{passive:true});
// 頂部縣市、搜尋
$('l2c').onchange=function(){var v=this.value;if(v==='*')return;S.c=v?[v]:[];S.a=S.a.filter(function(a){return S.c.indexOf(a.slice(0,2))>-1});shown=PER;render()};
var qt;$('l2q').addEventListener('input',function(){clearTimeout(qt);var v=this.value;qt=setTimeout(function(){S.q=v.trim();shown=PER;render(1)},350)});
$('l2q').addEventListener('keydown',function(ev){if(ev.key==='Enter'){ev.preventDefault();this.blur()}});
$('l2more').onclick=function(){shown+=PER;render(1)};
// 抽屜
var dr=$('l2dr'),T;function fill(){[].forEach.call(dr.querySelectorAll('input'),function(i){var v=T[i.name];i.checked=MULTI[i.name]?v.indexOf(i.value)>-1:(v||'')===i.value});$('l2s').value=T.s;areasUI()}
function areasUI(){var box=$('l2ao');box.innerHTML='';var cs=T.c.length?T.c:[];$('l2af').hidden=!cs.length;cs.forEach(function(c){(AREAS[c]||[]).forEach(function(a){var l=d.createElement('label'),i=d.createElement('input');i.type='checkbox';i.name='a';i.value=a;i.checked=T.a.indexOf(a)>-1;l.appendChild(i);l.appendChild(d.createTextNode(a.slice(2)||a));box.appendChild(l)})})}
function readT(){var t={};K.forEach(function(k){t[k]=MULTI[k]?[]:''});[].forEach.call(dr.querySelectorAll('input:checked'),function(i){if(MULTI[i.name])t[i.name].push(i.value);else t[i.name]=i.value});t.s=$('l2s').value;t.q=S.q;t.k=S.k;t.a=t.a.filter(function(a){return t.c.indexOf(a.slice(0,2))>-1});return t}
function upd(){T=readT();$('l2ap').textContent='套用（顯示 '+count(T)+' 件）'}
dr.addEventListener('change',function(ev){if(ev.target.name==='c'){T=readT();areasUI()}upd()});
$('l2fb').onclick=function(){T=JSON.parse(JSON.stringify(S));dr.hidden=false;fill();upd();d.body.style.overflow='hidden'};
function close(){dr.hidden=true;d.body.style.overflow=''}$('l2x').onclick=close;dr.addEventListener('click',function(ev){if(ev.target===dr)close()});
d.addEventListener('keydown',function(ev){if(ev.key==='Escape'&&!dr.hidden)close()});
$('l2rs').onclick=function(){[].forEach.call(dr.querySelectorAll('input'),function(i){i.checked=i.type==='radio'&&i.value===''});$('l2s').value='';T=readT();areasUI();upd()};
$('l2ap').onclick=function(){S=readT();shown=PER;close();render()};
render(1);
// 12/22 Anna「記憶功能仍然停在第一頁」：返回時列表畫好當下就捲回點過的那一件（原本等頁尾程式約 5 秒才捲）
try{var nt0=(performance.getEntriesByType('navigation')[0]||{}).type,ac0=JSON.parse(sessionStorage.getItem('ac:'+location.pathname+location.search)||'null');if((nt0==='back_forward'||nt0==='reload')&&ac0){var el0=g.querySelector('a[href="'+ac0.p+'"],a[href="'+ac0.p+'.html"]');if(el0&&el0.style.display!=='none'){[].forEach.call(g.children,function(c){c.classList.add('in')});scrollTo(0,el0.getBoundingClientRect().top+scrollY-ac0.t)}}}catch(e){}
})();</script>"""
