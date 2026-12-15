#!/usr/bin/env python3
"""Genera un carosello HTML leggibile anche senza JavaScript."""
from pathlib import Path
import json
from html import escape
from datetime import datetime

posts = json.loads(Path("news/news.json").read_text(encoding="utf-8"))["posts"]
def esc(v): return escape(str(v or ""), quote=True)
def day(v):
    try: return datetime.fromisoformat(v.replace("Z","+00:00")).strftime("%d/%m/%Y")
    except (ValueError, AttributeError): return ""
cards = []
for i, p in enumerate(posts[:5]):
    image = p.get("image", "")
    photo = f'<img src="{esc(image)}" alt="" loading="lazy">' if image.startswith("https://") else '<div class="placeholder" aria-hidden="true">IL PORTICO</div>'
    cards.append(f'''<article class="slide{" active" if i == 0 else ""}" data-index="{i}" aria-label="Notizia {i+1} di {min(len(posts),5)}">
    <div class="media">{photo}</div>
    <div class="panel"><div class="date">{esc(day(p.get("date","")))}</div>
      <h3>{esc(p.get("title",""))}</h3>
      <p class="excerpt">{esc(p.get("excerpt",""))}</p>
      <a class="read" href="{esc(p.get("link","#"))}" target="_blank" rel="noopener noreferrer">Leggi di più ↗</a>
    </div></article>''')

page = '''<!doctype html>
<html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Le nostre notizie | Il Portico</title>
<style>
*{box-sizing:border-box}
html,body{margin:0;padding:0;background:#fff;color:#1b3652;font:15px/1.35 Arial,"Segoe UI",sans-serif;overflow:hidden}
main{width:100%;margin:0;padding:3px 8px 3px}
h2{font-size:clamp(21px,2.4vw,27px);line-height:1.15;color:#145c9d;margin:0 0 7px}
.carousel{position:relative;height:278px;border-radius:9px;overflow:hidden;background:#dfeaf3}
.slide{display:none;position:relative;height:278px;isolation:isolate}
.slide.active,.slide:first-child:not(:has(~ .active)){display:block}
.media{position:absolute;inset:0}.media img{width:100%;height:100%;object-fit:cover}
.placeholder{height:100%;background:linear-gradient(115deg,#c9d8e6 0%,#dceaf5 60%,#eef4f9 100%);display:flex;align-items:center;justify-content:center;letter-spacing:.08em;font-weight:700;color:#9eb6ca;font-size:30px}
.panel{position:relative;z-index:1;margin:10px;height:258px;width:min(420px,calc(100% - 20px));padding:15px 18px;display:flex;flex-direction:column;background:rgba(255,255,255,.96);border-radius:7px;box-shadow:0 5px 15px #0001;overflow:hidden}
.date{font-size:11px;color:#145c9d;font-weight:bold}
h3{margin:8px 0;color:#145c9d;font-size:clamp(20px,2.2vw,27px);line-height:1.13;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.excerpt{border-top:1px solid #e0e8ee;margin-top:auto;padding-top:8px;color:#43566d;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;font-size:13px}
.read{align-self:start;padding:6px 12px;border-radius:5px;background:#145c9d;color:white;font-weight:bold;text-decoration:none;font-size:13px}
.controls{display:flex;align-items:center;justify-content:center;gap:12px;padding-top:5px;height:34px}
.controls button{border:1px solid #dce5ed;background:#fff;border-radius:6px;cursor:pointer;color:#145c9d;font-size:20px;width:34px;height:29px;line-height:1}
.count{font-size:12px;color:#53687d;min-width:50px;text-align:center}
.foot{font-size:10px;text-align:center;color:#687b8f;margin-top:1px;line-height:1.3}
.foot a{color:#145c9d}
@media(max-width:600px){.carousel,.slide{height:278px}.panel{margin:8px;height:262px;width:calc(100% - 16px);padding:11px 13px}h3{font-size:20px;-webkit-line-clamp:3}.placeholder{font-size:22px}}
</style></head>
<body><main><h2>Le nostre notizie</h2><section class="carousel" aria-label="Ultime notizie del Portico">__CARDS__</section>
<nav class="controls" aria-label="Navigazione notizie"><button type="button" id="prev" aria-label="Notizia precedente">‹</button><span class="count" id="counter">1 / __TOTAL__</span><button type="button" id="next" aria-label="Notizia successiva">›</button></nav>
<div class="foot">News aggiornate automaticamente da <a href="https://www.porticonlus.it/" target="_blank" rel="noopener noreferrer">porticonlus.it</a></div>
</main><script>
(function(){
  'use strict';
  var root=document.querySelector('.carousel');
  var slides=Array.prototype.slice.call(root.querySelectorAll('.slide'));
  var idx=0,timer,checking=false,lastCheck=0;
  var refreshMs=5*60*1000;

  function show(n){
    if(!slides.length)return;
    idx=(n+slides.length)%slides.length;
    slides.forEach(function(el,i){
      el.classList.toggle('active',i===idx);
      el.setAttribute('aria-hidden',i===idx?'false':'true');
    });
    document.getElementById('counter').textContent=(idx+1)+' / '+slides.length;
  }
  function autoplay(){
    clearInterval(timer);
    if(slides.length>1&&!document.hidden)timer=setInterval(function(){show(idx+1)},8000);
  }
  function safeUrl(value,editorial){
    try{
      var u=new URL(String(value||''));
      if(u.protocol!=='https:'||u.username||u.password)return '';
      if(editorial&&u.hostname!=='www.porticonlus.it'&&u.hostname!=='porticonlus.it')return '';
      return u.href;
    }catch(e){return '';}
  }
  function day(value){
    var m=String(value||'').match(/^([0-9]{4})-([0-9]{2})-([0-9]{2})/);
    return m?m[3]+'/'+m[2]+'/'+m[1]:'';
  }
  function element(tag,className,value){
    var e=document.createElement(tag);
    if(className)e.className=className;
    if(value!==undefined)e.textContent=String(value||'');
    return e;
  }
  function makeSlide(p,i,total){
    var article=element('article','slide');
    article.dataset.index=String(i);
    article.setAttribute('aria-label','Notizia '+(i+1)+' di '+total);
    var media=element('div','media');
    var image=safeUrl(p.image,false);
    if(image){
      var img=element('img');
      img.alt='';
      img.loading='lazy';
      img.src=image;
      media.appendChild(img);
    }else{
      var placeholder=element('div','placeholder','IL PORTICO');
      placeholder.setAttribute('aria-hidden','true');
      media.appendChild(placeholder);
    }
    var panel=element('div','panel');
    panel.appendChild(element('div','date',day(p.date)));
    panel.appendChild(element('h3','',p.title));
    panel.appendChild(element('p','excerpt',p.excerpt));
    var read=element('a','read','Leggi di più ↗');
    read.href=safeUrl(p.link,true);
    read.target='_blank';
    read.rel='noopener noreferrer';
    panel.appendChild(read);
    article.appendChild(media);
    article.appendChild(panel);
    return article;
  }
  function key(el){return el.querySelector('.read').href;}
  function signature(items){
    return JSON.stringify(items.map(function(el){
      var img=el.querySelector('.media img');
      return [key(el),el.querySelector('h3').textContent,el.querySelector('.excerpt').textContent,el.querySelector('.date').textContent,img?img.src:''];
    }));
  }
  async function refresh(){
    if(checking)return;
    checking=true;
    lastCheck=Date.now();
    var controller=new AbortController();
    var timeout=setTimeout(function(){controller.abort();},20000);
    try{
      var response=await fetch('./news.json?v='+Date.now(),{
        cache:'no-store',credentials:'omit',signal:controller.signal
      });
      if(!response.ok)throw new Error('HTTP '+response.status);
      var data=await response.json();
      if(!Array.isArray(data.posts))throw new Error('Formato feed non valido');
      var posts=data.posts.filter(function(p){
        return p&&safeUrl(p.link,true)&&String(p.title||'').trim();
      }).slice(0,5);
      if(!posts.length)throw new Error('Feed vuoto');
      var next=posts.map(function(p,i){return makeSlide(p,i,posts.length);});
      if(signature(next)===signature(slides))return;
      var oldFirst=slides.length?key(slides[0]):'';
      var oldCurrent=slides[idx]?key(slides[idx]):'';
      var keep=next.findIndex(function(el){return key(el)===oldCurrent;});
      root.replaceChildren.apply(root,next);
      slides=next;
      show(key(next[0])!==oldFirst?0:Math.max(0,keep));
      autoplay();
    }catch(e){
      console.warn('Aggiornamento news non disponibile; mantengo le notizie visualizzate.',e);
    }finally{
      clearTimeout(timeout);
      checking=false;
    }
  }
  function refreshIfDue(){
    if(!document.hidden&&Date.now()-lastCheck>=30000)refresh();
  }
  document.getElementById('prev').addEventListener('click',function(){show(idx-1);autoplay();});
  document.getElementById('next').addEventListener('click',function(){show(idx+1);autoplay();});
  document.addEventListener('visibilitychange',function(){autoplay();refreshIfDue();});
  window.addEventListener('focus',refreshIfDue);
  show(0);
  autoplay();
  refresh();
  setInterval(function(){if(!document.hidden)refresh();},refreshMs);
})();
</script></body></html>'''
# Con JS assente, la prima scheda resta visibile.
page = page.replace("__CARDS__", "\n".join(cards)).replace("__TOTAL__", str(len(cards)))
Path("news/index.html").write_text(page, encoding="utf-8")
print("Generato carosello con", len(cards), "notizie")
