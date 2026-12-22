(function(){
var root=document.getElementById('crates');if(!root)return;
var step=20,head=156,R=[],ART=null,genres=[],picks=[],cur=0,side=320,drag=null,busy=0,wheelAcc=0,wheelAt=0,pulled=false;
var stage=root.querySelector('.cstage'),info=root.querySelector('.cinfo');
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function seedOf(str){var h=2166136261;for(var i=0;i<str.length;i++){h^=str.charCodeAt(i);h=Math.imul(h,16777619)}return h>>>0}
function rng(seed){var a=seed;return function(){a|=0;a=a+0x6D2B79F5|0;var t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
function shuffle(arr,seed){var r=rng(seed),a=arr.slice();for(var i=a.length-1;i>0;i--){var j=Math.floor(r()*(i+1)),t=a[i];a[i]=a[j];a[j]=t}return a}
function dayKey(){var d=new Date();return d.getFullYear()+'-'+(d.getMonth()+1)+'-'+d.getDate()}
function cover(i){if(window.LTRB_PREVIEW)return window.LTRB_COVER?window.LTRB_COVER(i):'';return ART&&ART[i]?'https://is1-ssl.mzstatic.com/image/thumb/'+ART[i]+'/400x400bb.jpg':''}
function build(){
 var day=dayKey(),by={};
 R.forEach(function(p,i){if(p[6]&&ART&&ART[i]){(by[p[3]]=by[p[3]]||[]).push(i)}});
 var gs=Object.keys(by).filter(function(g){return by[g].length>=40}).sort();
 var order=shuffle(gs,seedOf('genres'+day)).slice(0,3);
 picks=order.map(function(g){var seen={},out=[];shuffle(by[g],seedOf(day+g)).forEach(function(i){var a=R[i][1];if(!seen[a]&&out.length<12){seen[a]=1;out.push(i)}});return{name:genres[g],ids:out,at:0}});
 stage.innerHTML=picks.map(function(c,k){return '<div class="crate" data-k="'+k+'" role="group" aria-label="'+esc(c.name)+' crate">'+c.ids.map(function(i,j){var p=R[i];return '<div class="cs" data-j="'+j+'" role="button" tabindex="-1" aria-label="'+esc(p[2]+' by '+p[1])+'"><span class="vin"><span></span></span><span class="cov"><img alt="" src="'+cover(i)+'"></span>'+(j%3===1&&j>0?'<span class="ctab">'+esc(c.name)+'</span>':'')+'</div>'}).join('')+'</div>'}).join('');
 Array.prototype.forEach.call(stage.querySelectorAll('.cs'),function(el){el.onclick=function(){var k=+el.parentNode.dataset.k,j=+el.dataset.j;if(k!==cur){go(k);return}if(j===picks[cur].at){pulled=!pulled;layout()}else{picks[cur].at=j;pulled=false;layout()}}});
 var used={};picks.forEach(function(c){c.ids.forEach(function(i){used[i]=1})});shelf(used);size();
}
function shelf(used){var by={},day=dayKey();R.forEach(function(p,i){if(p[6]&&ART&&ART[i]&&!used[i])(by[p[3]]=by[p[3]]||[]).push(i)});var all=[];Object.keys(by).forEach(function(g){all=all.concat(by[g])});var seen={},out=[];shuffle(all,seedOf('shelf'+day)).forEach(function(i){var a=R[i][1];if(!seen[a]&&out.length<6){seen[a]=1;out.push(i)}});
 root.querySelector('.cshelf').innerHTML=out.map(function(i){return '<a href="/r/'+R[i][0]+'/" aria-label="'+esc(R[i][2]+' by '+R[i][1])+'"><img alt="" src="'+cover(i)+'"></a>'}).join('');root.querySelector('.cshelf').dataset.ids=out.join(',')}
function size(){var w=stage.clientWidth;side=Math.max(220,Math.min(440,w-70));step=Math.round(side*.065);head=step*7+16;stage.style.setProperty('--side',side+'px');stage.style.setProperty('--head',head+'px');stage.style.height=(side+head+24)+'px';info.style.maxWidth=Math.max(side,320)+'px';layout()}
function layout(){
 var sp=side+Math.min(170,Math.max(40,(stage.clientWidth-side)/2-30)),dx=drag&&drag.axis==='x'?drag.dx:0,dy=drag&&drag.axis==='y'?drag.dy:0;
 picks.forEach(function(c,k){var el=stage.children[k],off=(k-cur)*sp+dx,isCur=k===cur;
  el.style.transform='translateX('+off+'px) scale('+(isCur?1:.82)+')';el.style.opacity=isCur?1:(Math.abs(k-cur)===1?.5:0);el.style.pointerEvents=isCur?'auto':'none';el.style.zIndex=isCur?5:1;
  var kids=el.children,prog=isCur?Math.max(-1,Math.min(1,dy/(side*.45))):0;
  for(var j=0;j<kids.length;j++){var rel=j-c.at,s=kids[j],t,o=1,f=1,z=100-rel,pos=rel-prog;
   if(rel<0){
    if(rel===-1&&prog<0){var a=86*(-1-prog);t='rotateX('+(-a)+'deg) translateY('+(14*(-prog))+'px)';z=101;o=Math.min(1,-prog*2)}
    else{t='rotateX(-86deg) translateY(14px)';o=0;z=0}}
   else if(rel===0&&prog>0){t='rotateX('+(-86*prog)+'deg) translateY('+(14*prog)+'px)';o=1-Math.max(0,prog-.6)*2.5;z=101}
   else{var q=Math.max(0,pos);t='translateY('+(-q*step)+'px) scale('+(1-q*.03)+')';o=q>7?0:1;f=1-Math.min(q,6)*.045}
   if(pulled&&isCur&&rel>0)o=0;
   s.style.transform=t;s.style.opacity=o;s.style.filter='brightness('+f+')';s.style.zIndex=z;
   s.classList.toggle('front',rel===0);s.classList.toggle('out',pulled&&isCur&&rel===0);s.tabIndex=rel===0&&isCur?0:-1}});
 draw()}
function draw(){var c=picks[cur];if(!c)return;var i=c.ids[c.at],p=R[i];
 root.querySelector('.cname').textContent=c.name;
 root.querySelector('.cdots').innerHTML=picks.map(function(q,k){return '<button type="button" class="'+(k===cur?'on':'')+'" data-k="'+k+'" aria-label="Crate '+(k+1)+', '+esc(q.name)+'"></button>'}).join('');
 Array.prototype.forEach.call(root.querySelectorAll('.cdots button'),function(b){b.onclick=function(){go(+b.dataset.k)}});
 info.innerHTML='<b>'+esc(p[2])+'</b><span>'+esc(p[1])+' \u00b7 '+(p[8]?p[8]+' \u00b7 ':'')+esc(genres[p[3]])+'</span><em>'+(c.at+1)+' of '+c.ids.length+'</em><div class="cseg">'+c.ids.map(function(_,j){return '<i class="'+(j===c.at?'on':'')+'"></i>'}).join('')+'</div><a class="cbtn" href="/r/'+p[0]+'/">Listen to a preview</a>'}
function go(k){if(k<0||k>=picks.length||k===cur)return;cur=k;pulled=false;layout()}
function flip(d){var c=picks[cur],n=c.at+d;if(n<0||n>=c.ids.length)return false;c.at=n;pulled=false;layout();return true}
// wheel / trackpad: a swipe follows your fingers and settles on one record (one swipe, one record);
// a mouse wheel notch flips one. Up and down flip, left and right change crate; at the ends the page scrolls on.
var W={t:0,ax:null,acc:0,locked:false,timer:0,notch:0};
function wheelSettle(){W.timer=0;if(drag&&drag.wheel){var d=drag;drag=null;stage.classList.remove('drag');
  if(d.axis==='y'){if(Math.abs(d.dy)>side*.14)flip(d.dy>0?1:-1);else layout()}else{if(Math.abs(d.dx)>side*.2)go(cur+(d.dx<0?1:-1));else layout()}}}
stage.addEventListener('wheel',function(e){
 var now=Date.now(),mode=e.deltaMode?30:1,dx=e.deltaX*mode,dy=e.deltaY*mode,ax=Math.abs(dx),ay=Math.abs(dy),horiz=ax>ay;
 if(Math.max(ax,ay)<1)return;
 var c=picks[cur];
 if(!horiz){var d0=dy>0?1:-1;if((d0>0&&c.at>=c.ids.length-1)||(d0<0&&c.at<=0)){if(!(drag&&drag.wheel))return}}
 e.preventDefault();
 if(now-W.t>110){W.acc=0;W.locked=false;W.ax=horiz?'x':'y'}
 W.t=now;
 if(W.locked)return;
 if((horiz?'x':'y')!==W.ax)return;
 if(!horiz&&(ay>=60&&!e.deltaMode||e.deltaMode)){      // a wheel notch
  if(now-W.notch<140)return;W.notch=now;W.locked=true;flip(dy>0?1:-1);return}
 if(horiz&&ax>=60&&!e.deltaMode){if(now-W.notch<140)return;W.notch=now;W.locked=true;go(cur+(dx>0?1:-1));return}
 W.acc+=horiz?dx:dy;
 var lim=horiz?side*.4:side*.38,prog=Math.max(-1,Math.min(1,W.acc/lim));
 if(!horiz&&((prog>0&&c.at>=c.ids.length-1)||(prog<0&&c.at<=0)))prog*=.2;
 drag={wheel:true,axis:horiz?'x':'y',dx:horiz?-prog*side*.5:0,dy:horiz?0:prog*side*.45,t:now};
 stage.classList.add('drag');layout();
 if(Math.abs(W.acc)>lim*.75){W.locked=true;clearTimeout(W.timer);W.timer=0;var d=drag;drag=null;stage.classList.remove('drag');
  if(d.axis==='y')flip(d.dy>0?1:-1);else go(cur+(d.dx<0?1:-1))}
 else{clearTimeout(W.timer);W.timer=setTimeout(wheelSettle,120)}
},{passive:false});
// touch / mouse drag
stage.addEventListener('pointerdown',function(e){if(e.target.closest('a,button'))return;if(drag&&drag.wheel)return;drag={x:e.clientX,y:e.clientY,dx:0,dy:0,axis:null,id:e.pointerId,t:Date.now()}});
stage.addEventListener('pointermove',function(e){if(!drag||e.pointerId!==drag.id)return;var dx=e.clientX-drag.x,dy=e.clientY-drag.y;
 if(!drag.axis&&Math.abs(dx)+Math.abs(dy)>8){drag.axis=Math.abs(dx)>Math.abs(dy)?'x':'y';stage.setPointerCapture(e.pointerId);stage.classList.add('drag')}
 if(drag.axis){drag.dx=dx;drag.dy=dy;layout()}});
function end(e){if(!drag||e.pointerId!==drag.id)return;var d=drag;drag=null;stage.classList.remove('drag');
 if(d.axis==='y'){var c=picks[cur],v=d.dy/Math.max(1,Date.now()-d.t);if(d.dy>side*.14||v>.5)flip(1);else if(d.dy<-side*.14||v<-.5)flip(-1);else layout()}
 else if(d.axis==='x'){var v2=d.dx/Math.max(1,Date.now()-d.t);if(d.dx<-side*.2||v2<-.5)go(cur+1);else if(d.dx>side*.2||v2>.5)go(cur-1);layout()}
 if(d.axis)stage.addEventListener('click',function(ev){ev.stopPropagation()},{capture:true,once:true})}
stage.addEventListener('pointerup',end);stage.addEventListener('pointercancel',end);
root.addEventListener('keydown',function(e){if(e.key==='ArrowDown'){e.preventDefault();flip(1)}else if(e.key==='ArrowUp'){e.preventDefault();flip(-1)}else if(e.key==='ArrowRight'){e.preventDefault();go(cur+1)}else if(e.key==='ArrowLeft'){e.preventDefault();go(cur-1)}});
addEventListener('resize',size);
function tick(){var n=new Date(),m=new Date(n.getFullYear(),n.getMonth(),n.getDate()+1),ms=m-n,h=Math.floor(ms/36e5),mi=Math.floor(ms%36e5/6e4);root.querySelector('.cfresh').textContent='12 records \u00b7 fresh crates in '+h+'h '+mi+'m'}
tick();setInterval(tick,60000);
Promise.all([fetch('/map.json').then(function(r){return r.json()}),fetch('/art.json').then(function(r){return r.json()})]).then(function(a){R=a[0].r;genres=a[0].genres;ART=a[1];build();window.addEventListener('ltrbpack',function(){Array.prototype.forEach.call(stage.querySelectorAll('.cs'),function(el){var k=+el.parentNode.dataset.k,j=+el.dataset.j;el.querySelector('img').src=cover(picks[k].ids[j])});var sh=root.querySelector('.cshelf');(sh.dataset.ids||'').split(',').forEach(function(id,n){var im=sh.querySelectorAll('img')[n];if(im&&id)im.src=cover(+id)})})}).catch(function(){root.style.display='none'});
})();
