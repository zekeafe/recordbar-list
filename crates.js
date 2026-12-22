(function(){
var root=document.getElementById('crates');if(!root)return;
var R=[],ART=null,genres=[],picks=[],cur=0,cpos=0,cTarget=0,side=320,step=20,head=156,pulled=false;
var stage=root.querySelector('.cstage'),info=root.querySelector('.cinfo'),sh=root.querySelector('.cshelf');
var reduce=window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches;
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function seedOf(str){var h=2166136261;for(var i=0;i<str.length;i++){h^=str.charCodeAt(i);h=Math.imul(h,16777619)}return h>>>0}
function rng(seed){var a=seed;return function(){a|=0;a=a+0x6D2B79F5|0;var t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
function shuffle(arr,seed){var r=rng(seed),a=arr.slice();for(var i=a.length-1;i>0;i--){var j=Math.floor(r()*(i+1)),t=a[i];a[i]=a[j];a[j]=t}return a}
function dayKey(){var d=new Date();return d.getFullYear()+'-'+(d.getMonth()+1)+'-'+d.getDate()}
function cover(i,px){if(window.LTRB_PREVIEW)return window.LTRB_COVER?window.LTRB_COVER(i,px):'';return ART&&ART[i]?'https://is1-ssl.mzstatic.com/image/thumb/'+ART[i]+'/'+px+'x'+px+'bb.jpg':''}
function clamp(x,a,b){return Math.max(a,Math.min(b,x))}
function build(){
 var day=dayKey(),by={};
 R.forEach(function(p,i){if(p[6]&&ART&&ART[i]){(by[p[3]]=by[p[3]]||[]).push(i)}});
 var gs=Object.keys(by).filter(function(g){return by[g].length>=40}).sort();
 var order=shuffle(gs,seedOf('genres'+day)).slice(0,3);
 picks=order.map(function(g){var seen={},out=[];shuffle(by[g],seedOf(day+g)).forEach(function(i){var a=R[i][1];if(!seen[a]&&out.length<12){seen[a]=1;out.push(i)}});return{name:genres[g],ids:out,at:0,pos:0}});
 stage.innerHTML=picks.map(function(c,k){return '<div class="crate" data-k="'+k+'" role="group" aria-label="'+esc(c.name)+' crate">'+c.ids.map(function(i,j){var p=R[i];return '<div class="cs" data-j="'+j+'" role="button" tabindex="-1" aria-label="'+esc(p[2]+' by '+p[1])+'"><span class="vin"><span></span></span><span class="cov"><img alt="" decoding="async" src="'+cover(i,700)+'"></span>'+(j%3===1&&j>0?'<span class="ctab">'+esc(c.name)+'</span>':'')+'</div>'}).join('')+'</div>'}).join('');
 Array.prototype.forEach.call(stage.querySelectorAll('.cs'),function(el){el.onclick=function(){if(moved)return;var k=+el.parentNode.dataset.k,j=+el.dataset.j;if(k!==cur){goCrate(k);return}var c=picks[cur];if(j===c.at){pulled=!pulled;paint()}else{pulled=false;goRecord(j)}}});
 var used={};picks.forEach(function(c){c.ids.forEach(function(i){used[i]=1})});shelf(used);size();
}
function shelf(used){var by={},day=dayKey(),all=[];R.forEach(function(p,i){if(p[6]&&ART&&ART[i]&&!used[i])all.push(i)});var seen={},out=[];shuffle(all,seedOf('shelf'+day)).forEach(function(i){var a=R[i][1];if(!seen[a]&&out.length<6){seen[a]=1;out.push(i)}});
 sh.innerHTML=out.map(function(i){return '<a href="/r/'+R[i][0]+'/" aria-label="'+esc(R[i][2]+' by '+R[i][1])+'"><img alt="" src="'+cover(i,300)+'"></a>'}).join('');sh.dataset.ids=out.join(',')}
function size(){var w=stage.clientWidth;side=Math.max(220,Math.min(440,w-70));step=Math.round(side*.065);head=step*7+16;stage.style.setProperty('--side',side+'px');stage.style.setProperty('--head',head+'px');stage.style.height=(side+head+24)+'px';info.style.maxWidth=Math.max(side,320)+'px';paint()}
// --- drawing: everything is a function of the (fractional) position of each crate and record
var lastInfo='';
function paint(){
 var sp=side+Math.min(170,Math.max(40,(stage.clientWidth-side)/2-30));
 picks.forEach(function(c,k){var el=stage.children[k],d=k-cpos,ad=Math.min(Math.abs(d),1.4),isCur=k===cur;
  el.style.transform='translate3d('+(d*sp).toFixed(1)+'px,0,0) scale('+(1-.18*Math.min(ad,1)).toFixed(3)+')';
  el.style.opacity=ad>=1.4?0:clamp(1-.5*ad,0,1).toFixed(3);el.style.pointerEvents=isCur?'auto':'none';el.style.zIndex=isCur?5:1;
  if(ad>=1.4)return;
  var kids=el.children;
  for(var j=0;j<kids.length;j++){var rel=j-c.pos,s=kids[j],t,o=1,f=1,z=100-Math.round(rel*10);
   if(rel<=-1){if(s._h)continue;s._h=1;s.style.opacity=0;s.style.visibility='hidden';continue}
   s._h=0;s.style.visibility='';
   if(rel<0){var a=-rel;t='rotateX('+(-86*a).toFixed(1)+'deg) translate3d(0,'+(14*a).toFixed(1)+'px,0)';o=1-Math.max(0,a-.6)*2.5;z=101}
   else{var q=rel;t='translate3d(0,'+(-q*step).toFixed(1)+'px,0) scale('+(1-q*.03).toFixed(4)+')';o=q>7?clamp(8-q,0,1):1;f=1-Math.min(q,6)*.045}
   if(pulled&&isCur&&rel>=.5)o=0;
   s.style.transform=t;s.style.opacity=o.toFixed(3);s.style.filter=f<.999?'brightness('+f.toFixed(3)+')':'';s.style.zIndex=z;
   var front=Math.abs(rel)<.5;if(front!==!!s._f){s._f=front;s.classList.toggle('front',front);s.tabIndex=front&&isCur?0:-1}
   var out=pulled&&isCur&&front;if(out!==!!s._o){s._o=out;s.classList.toggle('out',out)}}});
 var c=picks[cur];if(!c)return;var at=clamp(Math.round(c.pos),0,c.ids.length-1);c.at=at;
 var key=cur+':'+at;
 if(key!==lastInfo){lastInfo=key;header()}}
function header(){var c=picks[cur],i=c.ids[c.at],p=R[i];
 root.querySelector('.cname').textContent=c.name;
 root.querySelector('.cdots').innerHTML=picks.map(function(q,k){return '<button type="button" class="'+(k===cur?'on':'')+'" data-k="'+k+'" aria-label="Crate '+(k+1)+', '+esc(q.name)+'"></button>'}).join('');
 Array.prototype.forEach.call(root.querySelectorAll('.cdots button'),function(b){b.onclick=function(){goCrate(+b.dataset.k)}});
 info.innerHTML='<b>'+esc(p[2])+'</b><span>'+esc(p[1])+' \u00b7 '+(p[8]?p[8]+' \u00b7 ':'')+esc(genres[p[3]])+'</span><em>'+(c.at+1)+' of '+c.ids.length+'</em><div class="cseg">'+c.ids.map(function(_,j){return '<i class="'+(j===c.at?'on':'')+'"></i>'}).join('')+'</div><a class="cbtn" href="/r/'+p[0]+'/">Listen to a preview</a>'}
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
function goCrate(k){k=clamp(k,0,picks.length-1);cur=k;cTarget=k;pulled=false;lastInfo='';start()}
function nudge(d){var c=picks[cur];goRecord(Math.round(c.tgt==null?c.at:c.tgt)+d)}
// --- wheel / trackpad: scrolling moves the records under your fingers 1:1 and they settle on release; a wheel notch flips one
var W={t:0,timer:0,ax:'y'};
function settle(){W.timer=0;held.r=held.c=false;var c=picks[cur];
 if(W.ax==='y'){c.tgt=clamp(Math.round(c.pos),0,c.ids.length-1)}else{cTarget=clamp(Math.round(cpos),0,picks.length-1);cur=cTarget;lastInfo=''}
 start()}
stage.addEventListener('wheel',function(e){
 var now=performance.now(),m=e.deltaMode?32:1,dx=e.deltaX*m,dy=e.deltaY*m,ax=Math.abs(dx),ay=Math.abs(dy),horiz=ax>ay*1.2&&ax>1,gap=now-W.t,c=picks[cur];
 if(Math.max(ax,ay)<.5)return;
 if(!horiz){var atEnd=(dy>0&&c.pos>=c.ids.length-1-.001)||(dy<0&&c.pos<=.001);if(atEnd&&!held.r&&!W.timer)return}
 e.preventDefault();
 var notch=gap>70&&(e.deltaMode||Math.max(ax,ay)>=50)&&!W.timer;
 W.t=now;
 if(notch){if(horiz)goCrate(cur+(dx>0?1:-1));else nudge(dy>0?1:-1);return}
 if(horiz){W.ax='x';held.c=true;held.r=false;cpos=clamp(cpos+dx/(side*.55),0,picks.length-1);cTarget=cpos;cur=clamp(Math.round(cpos),0,picks.length-1)}
 else{W.ax='y';held.r=true;held.c=false;c.pos=clamp(c.pos+dy/(side*.42),-.15,c.ids.length-1+.15);c.tgt=null}
 start();clearTimeout(W.timer);W.timer=setTimeout(settle,90)
},{passive:false});
// --- touch / mouse drag
var D=null;
stage.addEventListener('pointerdown',function(e){if(e.target.closest('a,button'))return;moved=false;var c=picks[cur];D={x:e.clientX,y:e.clientY,id:e.pointerId,ax:null,p0:c.pos,c0:cpos,t:performance.now(),lx:e.clientX,ly:e.clientY,lt:performance.now(),vx:0,vy:0}});
stage.addEventListener('pointermove',function(e){if(!D||e.pointerId!==D.id)return;var dx=e.clientX-D.x,dy=e.clientY-D.y,c=picks[cur],now=performance.now();
 if(!D.ax&&Math.abs(dx)+Math.abs(dy)>8){D.ax=Math.abs(dx)>Math.abs(dy)?'x':'y';stage.setPointerCapture(e.pointerId);stage.classList.add('drag');moved=true;if(D.ax==='y')held.r=true;else held.c=true}
 var dt=Math.max(1,now-D.lt);D.vx=.8*D.vx+.2*(e.clientX-D.lx)/dt;D.vy=.8*D.vy+.2*(e.clientY-D.ly)/dt;D.lx=e.clientX;D.ly=e.clientY;D.lt=now;
 if(D.ax==='y'){c.tgt=null;c.pos=clamp(D.p0+dy/(side*.45),-.2,c.ids.length-1+.2);start()}
 else if(D.ax==='x'){cpos=clamp(D.c0-dx/(side*.8),-.2,picks.length-1+.2);cTarget=cpos;cur=clamp(Math.round(cpos),0,picks.length-1);start()}});
function up(e){if(!D||e.pointerId!==D.id)return;var d=D;D=null;stage.classList.remove('drag');held.r=held.c=false;var c=picks[cur];
 if(d.ax==='y'){c.tgt=clamp(Math.round(c.pos+clamp(d.vy*160/(side*.45),-1.2,1.2)),0,c.ids.length-1)}
 else if(d.ax==='x'){cTarget=clamp(Math.round(cpos-clamp(d.vx*200/(side*.8),-1,1)),0,picks.length-1);cur=cTarget;lastInfo=''}
 start();setTimeout(function(){moved=false},0)}
stage.addEventListener('pointerup',up);stage.addEventListener('pointercancel',up);
root.addEventListener('keydown',function(e){if(e.key==='ArrowDown'){e.preventDefault();nudge(1)}else if(e.key==='ArrowUp'){e.preventDefault();nudge(-1)}else if(e.key==='ArrowRight'){e.preventDefault();goCrate(cur+1)}else if(e.key==='ArrowLeft'){e.preventDefault();goCrate(cur-1)}});
addEventListener('resize',size);
function tick(){var n=new Date(),m=new Date(n.getFullYear(),n.getMonth(),n.getDate()+1),ms=m-n,h=Math.floor(ms/36e5),mi=Math.floor(ms%36e5/6e4);root.querySelector('.cfresh').textContent='12 records \u00b7 fresh crates in '+h+'h '+mi+'m'}
tick();setInterval(tick,60000);
function refreshCovers(){Array.prototype.forEach.call(stage.querySelectorAll('.cs'),function(el){var k=+el.parentNode.dataset.k,j=+el.dataset.j;el.querySelector('img').src=cover(picks[k].ids[j],700)});(sh.dataset.ids||'').split(',').forEach(function(id,n){var im=sh.querySelectorAll('img')[n];if(im&&id)im.src=cover(+id,300)})}
Promise.all([fetch('/map.json').then(function(r){return r.json()}),fetch('/art.json').then(function(r){return r.json()})]).then(function(a){R=a[0].r;genres=a[0].genres;ART=a[1];build();window.addEventListener('ltrbpack',refreshCovers)}).catch(function(){root.style.display='none'});
})();
