(function(){
var root=document.getElementById('crates');if(!root)return;
var R=[],ART=null,DAYS={},genres=[],picks=[],cur=0,cpos=0,cTarget=0,side=320,step=20,head=156,pulled=false;
var stage=root.querySelector('.cstage'),info=root.querySelector('.cinfo');
var reduce=window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches;
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function seedOf(str){var h=2166136261;for(var i=0;i<str.length;i++){h^=str.charCodeAt(i);h=Math.imul(h,16777619)}return h>>>0}
function rng(seed){var a=seed;return function(){a|=0;a=a+0x6D2B79F5|0;var t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
function shuffle(arr,seed){var r=rng(seed),a=arr.slice();for(var i=a.length-1;i>0;i--){var j=Math.floor(r()*(i+1)),t=a[i];a[i]=a[j];a[j]=t}return a}
function dayKey(){var d=new Date();return d.getFullYear()+'-'+(d.getMonth()+1)+'-'+d.getDate()}
function cover(i,px){if(window.LTRB_PREVIEW)return window.LTRB_COVER?window.LTRB_COVER(i,px):'';return ART&&ART[i]?'https://is1-ssl.mzstatic.com/image/thumb/'+ART[i]+'/'+px+'x'+px+'bb.jpg':''}
function clamp(x,a,b){return Math.max(a,Math.min(b,x))}
function dayStamp(){var d=new Date(),z=function(n){return n<10?'0'+n:''+n};return d.getFullYear()+'-'+z(d.getMonth()+1)+'-'+z(d.getDate())}
// the crates are the app's own for that day (docs/crates.json, from match.py); the visitor's clock picks the day
function build(){
 var idx={};R.forEach(function(p,i){idx[p[0]]=i});
 var keys=Object.keys(DAYS).sort(),day=dayStamp(),k=keys.filter(function(x){return x<=day}).pop()||keys[0];
 picks=(DAYS[k]||[]).map(function(c){return{end:c.end,name:c.name,ids:c.ids.map(function(id){return idx[id]}).filter(function(i){return i!=null}),at:0,pos:0}}).filter(function(c){return c.ids.length});
 if(!picks.length){root.style.display='none';return}
 stage.innerHTML=picks.map(function(c,k){return '<div class="crate" data-k="'+k+'" role="group" aria-label="'+esc(c.name)+' crate">'+c.ids.map(function(i,j){var p=R[i];return '<div class="cs" data-j="'+j+'" role="button" tabindex="-1" aria-label="'+esc(p[2]+' by '+p[1])+'"><span class="vin"><span></span></span><span class="cov"><img alt="" decoding="async" src="'+cover(i,700)+'"></span><span class="dim"></span></div>'}).join('')+'</div>'}).join('');
 Array.prototype.forEach.call(stage.querySelectorAll('.cs'),function(el){el.onclick=function(){if(moved)return;var k=+el.parentNode.dataset.k,j=+el.dataset.j;if(k!==cur){goCrate(k);return}var c=picks[cur];if(j===c.at){togglePull()}else{pulled=false;goRecord(j)}}});
 size();
 // decode the first few covers of every crate up front so the first flip into a crate doesn't stall on image decoding
 var warm=Array.prototype.slice.call(stage.querySelectorAll('.cs:nth-child(-n+4) img'));(function next(){var im=warm.shift();if(!im)return;var go=function(){(im.decode?im.decode():Promise.resolve()).catch(function(){}).then(function(){setTimeout(next,30)})};if(im.complete)go();else{im.onload=go;im.onerror=function(){setTimeout(next,30)}}})();
}
function size(){var w=stage.clientWidth;root.style.setProperty('--side',Math.max(220,Math.min(440,w-70))+'px');side=Math.max(220,Math.min(440,w-70));step=Math.round(side*.065);head=step*7+16;stage.style.setProperty('--side',side+'px');stage.style.setProperty('--head',head+'px');stage.style.marginTop=(-Math.round(step*3))+'px';stage.style.height=(side+head+24)+'px';info.style.maxWidth=Math.max(side,320)+'px';paint()}
// --- drawing: everything is a function of the (fractional) position of each crate and record
var lastInfo='';
function paint(){
 var sp=side+Math.max(14,Math.min(28,(stage.clientWidth-side)/2-26));
 picks.forEach(function(c,k){var el=stage.children[k],d=k-cpos,ad=Math.abs(d),isCur=k===cur;
  el.style.transform='translate3d('+(d*sp).toFixed(1)+'px,0,0) scale(1)';
  el.style.opacity=ad>=1.7?0:1;el.style.pointerEvents='auto';el.style.zIndex=isCur?5:1;
  if(ad>=1.7)return;
  var kids=el.children;
  for(var j=0;j<kids.length;j++){var rel=j-c.pos,s=kids[j],t,o=1,f=1,z=100-Math.round(rel*10);
   if(rel<=-1){if(s._h)continue;s._h=1;s.style.opacity=0;s.style.visibility='hidden';continue}
   s._h=0;s.style.visibility='';
   if(rel<0){var a=-rel;t='rotateX('+(-86*a).toFixed(1)+'deg) translate3d(0,'+(14*a).toFixed(1)+'px,0)';o=1-Math.max(0,a-.6)*2.5;z=101}
   else{var q=rel;t='translate3d(0,'+(-q*step).toFixed(1)+'px,0) scale('+(1-q*.03).toFixed(4)+')';o=q>7?clamp(8-q,0,1):1;f=1-Math.min(q,6)*.045}
   if(pulled&&isCur&&rel>=.5)o=0;
   s.style.transform=t;s.style.opacity=o.toFixed(3);var dv=(1-f).toFixed(3);if(s._dv!==dv){s._dv=dv;(s._dm||(s._dm=s.querySelector('.dim'))).style.opacity=dv}s.style.zIndex=z;
   var front=Math.abs(rel)<.5;if(front!==!!s._f){s._f=front;s.classList.toggle('front',front);s.tabIndex=front&&isCur?0:-1}
   var out=pulled&&isCur&&front;if(out!==!!s._o){s._o=out;s.classList.toggle('out',out)}}});
 var c=picks[cur];if(!c)return;var at=clamp(Math.round(c.pos),0,c.ids.length-1);c.at=at;
 var key=cur+':'+at;
 if(key!==lastInfo){lastInfo=key;header();tick()}}
function header(){var c=picks[cur],i=c.ids[c.at],p=R[i];
 var nm=root.querySelector('.cname');nm.textContent=c.name;root.querySelector('.ceye').textContent=c.end?'In the app':'Today\u2019s crate';nm.style.fontSize='';var fs=28;while(nm.scrollWidth>nm.clientWidth&&fs>15){fs--;nm.style.fontSize=fs+'px'}
 stopAudio();pulled=false;
 if(c.end){info.classList.add('open');info.innerHTML='<div class="ccta"><b>Keep digging</b><p>Download Little Tokyo Record Bar and connect your Apple Music account to open all the crates, play full albums and keep them spinning with your phone locked.</p>'+(STORE?'<a class="cstore" href="'+esc(STORE)+'">Download on the App Store</a>':'<span class="csoon">Coming soon to the App Store</span>')+'</div>';return}
 info.classList.remove('open');
 info.innerHTML='<b>'+esc(p[2])+'</b><span>'+esc(p[1])+' \u00b7 '+(p[8]?p[8]+' \u00b7 ':'')+esc(genres[p[3]])+'</span><div class="crow"><button type="button" class="cbtn cplay">Play a preview</button><a class="clink" href="/r/'+p[0]+'/">Open record page</a></div><small class="cnow"></small>'
  +'<div class="ccta"><b>Hear the whole album</b><p>Download Little Tokyo Record Bar and connect your Apple Music account to play full albums, flip to side B, and keep them spinning with your phone locked.</p>'+(STORE?'<a class="cstore" href="'+esc(STORE)+'">Download on the App Store</a>':'<span class="csoon">Coming soon to the App Store</span>')+'</div>';
 info.querySelector('.cplay').onclick=function(){if(audio.paused){pulled=true;playPreview(i);paint()}else{audio.pause()}renderPlay()};
 prefetch(i);renderPlay()}
// --- the 30-second preview: tapping the front record pulls it out and plays it, with a way to hear the rest in the app
var STORE=root.dataset.store||'',audio=new Audio(),pv={},playing=-1;audio.preload='none';
['play','pause','ended'].forEach(function(e){audio.addEventListener(e,renderPlay)});
function prefetch(i){var p=R[i];if(pv[i]||!p[7])return;pv[i]={};fetch('https://itunes.apple.com/lookup?entity=song&limit=3&id='+p[7]).then(function(r){return r.json()}).then(function(d){var s=(d.results||[]).filter(function(x){return x.wrapperType==='track'&&x.previewUrl})[0];if(s)pv[i]={url:s.previewUrl,name:s.trackName};renderPlay()}).catch(function(){})}
function playPreview(i){playing=i;var v=pv[i];
 if(v&&v.url){audio.src=v.url;var pr=audio.play();if(pr&&pr.catch)pr.catch(function(){})}
 else if(!v){prefetch(i);var t=setInterval(function(){var w=pv[i];if(w&&w.url||playing!==i){clearInterval(t);if(playing===i&&w&&w.url){audio.src=w.url;var q=audio.play();if(q&&q.catch)q.catch(function(){})}}},120);setTimeout(function(){clearInterval(t)},4000)}}
function stopAudio(){playing=-1;try{audio.pause()}catch(e){}}
function togglePull(){var c=picks[cur],i=c.ids[c.at];if(c.end)return;pulled=!pulled;if(pulled)playPreview(i);else stopAudio();paint();renderPlay()}
function renderPlay(){var c=picks[cur];if(!c||c.end)return;var i=c.ids[c.at],v=pv[i]||{},on=!audio.paused&&!audio.ended&&playing===i;
 var btn=info.querySelector('.cplay');if(btn){btn.textContent=on?'Pause':'Play a preview'}
 var n=info.querySelector('.cnow');if(n)n.textContent=on&&v.name?'Now playing \u201c'+v.name+'\u201d \u00b7 30-second preview':'';
 info.classList.toggle('open',pulled)}
// --- animation: one loop eases crate and record positions toward their targets
var raf=0,tLast=0,rt={};
function loop(now){raf=0;var dt=Math.min(48,now-tLast||16);tLast=now;var busy=false,k=1-Math.exp(-dt/(reduce?1:85));
 var c=picks[cur];
 if(!held.c&&Math.abs(cTarget-cpos)>.0005){cpos+=(cTarget-cpos)*k;if(Math.abs(cTarget-cpos)<.0015)cpos=cTarget;busy=true}
 picks.forEach(function(q,i){if(held.r&&i===cur)return;var tg=q.tgt==null?q.at:q.tgt;if(Math.abs(tg-q.pos)>.0005){q.pos+=(tg-q.pos)*k;if(Math.abs(tg-q.pos)<.0015)q.pos=tg;busy=true}});
 paint();if(busy||held.c||held.r)start()}
function start(){if(!raf){tLast=performance.now();raf=requestAnimationFrame(loop)}}
var held={c:false,r:false},moved=false;
function goRecord(j){var c=picks[cur];j=clamp(j,0,c.ids.length-1);c.tgt=j;pulled=false;start()}
function centre(){var b=stage.getBoundingClientRect(),m=(b.top+b.bottom)/2-innerHeight/2;if((b.top<0||b.bottom>innerHeight)&&b.height<innerHeight)scrollBy({top:m,behavior:reduce?'auto':'smooth'})}
function goCrate(k){var ch=k!==cur;k=clamp(k,0,picks.length-1);cur=k;if(ch)centre();cTarget=k;pulled=false;lastInfo='';start()}
function nudge(d){var c=picks[cur];goRecord(Math.round(c.tgt==null?c.at:c.tgt)+d)}
// --- wheel / trackpad: scrolling moves the records under your fingers 1:1 and they settle on release; a wheel notch flips one
var W={t:0,timer:0,ax:'y',cs:0,lock:null};
function settle(){W.timer=0;W.done=true;W.lock=null;held.r=held.c=false;var c=picks[cur];
 if(W.ax==='y'){var dd=c.pos-W.rs;c.tgt=clamp(Math.round(W.rs)+(Math.abs(dd)>.07?(dd>0?1:-1):0),0,c.ids.length-1)}else{var dc=cpos-W.cs;cTarget=clamp(Math.round(W.cs)+(Math.abs(dc)>.07?(dc>0?1:-1):0),0,picks.length-1);cur=cTarget;lastInfo='';centre()}
 start()}
stage.addEventListener('wheel',function(e){
 var now=performance.now(),m=e.deltaMode?32:1,dx=e.deltaX*m,dy=e.deltaY*m,gap=now-W.t,c=picks[cur];
 if(Math.max(Math.abs(dx),Math.abs(dy))<.5)return;
 // momentum after a swipe has ended must not start another one: until the wheel has been quiet for 400 ms, only a clearly stronger push counts as new
 var mag=Math.max(Math.abs(dx),Math.abs(dy));
 if(!W.timer&&gap<160&&W.done&&!e.deltaMode&&mag<(W.mag||0)*1.5+6){e.preventDefault();W.t=now;W.mag=mag;return}
 W.mag=mag;if(gap>=160)W.done=false;
 // one axis per gesture: wait for the first few events to say which way it goes, then stick with it
 if(!W.timer&&gap>220||!W.lock){W.lock=null;W.sx=0;W.sy=0}
 if(!W.lock){W.sx+=dx;W.sy+=dy;if(Math.abs(W.sx)+Math.abs(W.sy)<12&&!e.deltaMode&&Math.max(Math.abs(dx),Math.abs(dy))<50){e.preventDefault();W.t=now;return}
  W.lock=Math.abs(W.sx)>Math.abs(W.sy)*1.2?'x':'y';dx=W.lock==='x'?W.sx:0;dy=W.lock==='y'?W.sy:0}
 else if(W.lock==='x'){dy=0}else{dx=0}
 var ax=Math.abs(dx),ay=Math.abs(dy),horiz=W.lock==='x';
 if(Math.max(ax,ay)<.5)return;
 if(!horiz){var atEnd=(dy>0&&c.pos>=c.ids.length-1-.001)||(dy<0&&c.pos<=.001);if(atEnd){e.preventDefault();if(held.r){clearTimeout(W.timer);settle()}return}}
 e.preventDefault();
 var notch=gap>70&&(e.deltaMode||Math.max(ax,ay)>=50)&&!W.timer&&!(horiz&&now-(W.ht||0)<500);
 W.t=now;if(horiz){if(notch||!W.ht||now-W.ht>500||W.timer)W.ht=now}
 if(notch){if(horiz)goCrate(cur+(dx>0?-1:1));else nudge(dy>0?1:-1);return}
 if(horiz){if(!W.timer||W.ax!=='x'){W.cs=Math.round(cTarget)}W.ax='x';held.c=true;held.r=false;cpos=clamp(cpos-dx/(side*.6),Math.max(0,W.cs-1),Math.min(picks.length-1,W.cs+1));cTarget=cpos;cur=clamp(Math.round(cpos),0,picks.length-1)}
 else{if(!W.timer||W.ax!=='y'){W.rs=c.pos}W.ax='y';held.r=true;held.c=false;c.pos=clamp(c.pos+dy/(side*.8),Math.max(0,W.rs-1),Math.min(c.ids.length-1,W.rs+1));c.tgt=null}
 start();clearTimeout(W.timer);
 // flip as soon as the swipe has clearly gone one way, without waiting for the fingers to lift
 if(horiz?Math.abs(cpos-W.cs)>.1:Math.abs(c.pos-W.rs)>.14){settle();return}
 W.timer=setTimeout(settle,90)
},{passive:false});
// --- touch / mouse drag
var D=null;
stage.addEventListener('pointerdown',function(e){if(e.target.closest('a,button'))return;moved=false;var c=picks[cur];D={x:e.clientX,y:e.clientY,id:e.pointerId,ax:null,p0:c.pos,c0:cpos,t:performance.now(),lx:e.clientX,ly:e.clientY,lt:performance.now(),vx:0,vy:0}});
stage.addEventListener('pointermove',function(e){if(!D||e.pointerId!==D.id)return;var dx=e.clientX-D.x,dy=e.clientY-D.y,c=picks[cur],now=performance.now();
 if(!D.ax&&Math.abs(dx)+Math.abs(dy)>8){D.ax=Math.abs(dx)>Math.abs(dy)?'x':'y';stage.setPointerCapture(e.pointerId);stage.classList.add('drag');moved=true;if(D.ax==='y')held.r=true;else held.c=true}
 var dt=Math.max(1,now-D.lt);D.vx=.8*D.vx+.2*(e.clientX-D.lx)/dt;D.vy=.8*D.vy+.2*(e.clientY-D.ly)/dt;D.lx=e.clientX;D.ly=e.clientY;D.lt=now;
 if(D.ax==='y'){c.tgt=null;c.pos=clamp(D.p0+dy/(side*.45),-.2,c.ids.length-1+.2);start()}
 else if(D.ax==='x'){var cs=Math.round(D.c0);cpos=clamp(D.c0-dx/(side*.8),Math.max(0,cs-1),Math.min(picks.length-1,cs+1));cTarget=cpos;cur=clamp(Math.round(cpos),0,picks.length-1);start()}});
function up(e){if(!D||e.pointerId!==D.id)return;var d=D;D=null;stage.classList.remove('drag');held.r=held.c=false;var c=picks[cur];
 if(d.ax==='y'){c.tgt=clamp(Math.round(c.pos+clamp(d.vy*160/(side*.45),-1.2,1.2)),0,c.ids.length-1)}
 else if(d.ax==='x'){var cs2=Math.round(d.c0);cTarget=clamp(Math.round(cpos-clamp(d.vx*200/(side*.8),-1,1)),Math.max(0,cs2-1),Math.min(picks.length-1,cs2+1));cur=cTarget;lastInfo='';centre()}
 start();setTimeout(function(){moved=false},0)}
stage.addEventListener('pointerup',up);stage.addEventListener('pointercancel',up);
root.addEventListener('keydown',function(e){if(e.key==='ArrowDown'){e.preventDefault();nudge(1)}else if(e.key==='ArrowUp'){e.preventDefault();nudge(-1)}else if(e.key==='ArrowRight'){e.preventDefault();goCrate(cur+1)}else if(e.key==='ArrowLeft'){e.preventDefault();goCrate(cur-1)}});
addEventListener('resize',size);
function tick(){var n=new Date(),m=new Date(n.getFullYear(),n.getMonth(),n.getDate()+1),ms=m-n,h=Math.floor(ms/36e5),mi=Math.floor(ms%36e5/6e4);root.querySelector('.cfresh').textContent=(picks[cur]&&picks[cur].end?'Fresh crates every day':'12 records \u00b7 fresh crates in '+h+'h '+mi+'m')}
tick();setInterval(tick,60000);
function refreshCovers(){Array.prototype.forEach.call(stage.querySelectorAll('.cs'),function(el){var k=+el.parentNode.dataset.k,j=+el.dataset.j;el.querySelector('img').src=cover(picks[k].ids[j],700)})}
Promise.all([fetch('/map.json').then(function(r){return r.json()}),fetch('/art.json').then(function(r){return r.json()}),fetch('/crates.json').then(function(r){return r.json()})]).then(function(a){R=a[0].r;genres=a[0].genres;ART=a[1];DAYS=a[2];build();window.addEventListener('ltrbpack',refreshCovers)}).catch(function(){root.style.display='none'});
})();
