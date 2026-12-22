(function(){
var root=document.getElementById('crates');if(!root)return;
var R=[],ART=null,genres=[],picks=[],cur=0,side=320,drag=null,busy=0,wheelAcc=0,wheelAt=0,pulled=false;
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
 size();
}
function size(){var w=stage.clientWidth;side=Math.max(200,Math.min(340,w-110));stage.style.setProperty('--side',side+'px');stage.style.height=(side+170)+'px';layout()}
function layout(){
 var sp=side+Math.min(150,Math.max(40,(stage.clientWidth-side)/2-30)),dx=drag&&drag.axis==='x'?drag.dx:0,dy=drag&&drag.axis==='y'?drag.dy:0;
 picks.forEach(function(c,k){var el=stage.children[k],off=(k-cur)*sp+dx,isCur=k===cur;
  el.style.transform='translateX('+off+'px) scale('+(isCur?1:.82)+')';el.style.opacity=isCur?1:(Math.abs(k-cur)===1?.5:0);el.style.pointerEvents=isCur?'auto':'none';el.style.zIndex=isCur?5:1;
  var kids=el.children,prog=isCur?Math.max(-1,Math.min(1,dy/(side*.45))):0;
  for(var j=0;j<kids.length;j++){var rel=j-c.at,s=kids[j],t,o=1,f=1,z=100-rel,pos=rel-prog;
   if(rel<0){
    if(rel===-1&&prog<0){var a=86*(-1-prog);t='rotateX('+(-a)+'deg) translateY('+(14*(-prog))+'px)';z=101;o=Math.min(1,-prog*2)}
    else{t='rotateX(-86deg) translateY(14px)';o=0;z=0}}
   else if(rel===0&&prog>0){t='rotateX('+(-86*prog)+'deg) translateY('+(14*prog)+'px)';o=1-Math.max(0,prog-.6)*2.5;z=101}
   else{var q=Math.max(0,pos);t='translateY('+(-q*20)+'px) scale('+(1-q*.03)+')';o=q>7?0:1;f=1-Math.min(q,6)*.045}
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
// wheel / trackpad: up and down flip, left and right change crate; at the ends the page scrolls on
stage.addEventListener('wheel',function(e){
 var ax=Math.abs(e.deltaX),ay=Math.abs(e.deltaY),now=Date.now();
 if(ax>ay){if(ax<4)return;e.preventDefault();wheelAcc+=e.deltaX;if(Math.abs(wheelAcc)>60&&now-wheelAt>350){go(cur+(wheelAcc>0?1:-1));wheelAcc=0;wheelAt=now}return}
 var c=picks[cur],d=e.deltaY>0?1:-1;
 if((d>0&&c.at>=c.ids.length-1)||(d<0&&c.at<=0))return;
 e.preventDefault();wheelAcc+=e.deltaY;
 if(Math.abs(wheelAcc)>45&&now-wheelAt>160){flip(wheelAcc>0?1:-1);wheelAcc=0;wheelAt=now}
},{passive:false});
// touch / mouse drag
stage.addEventListener('pointerdown',function(e){if(e.target.closest('a,button'))return;drag={x:e.clientX,y:e.clientY,dx:0,dy:0,axis:null,id:e.pointerId,t:Date.now()}});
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
Promise.all([fetch('/map.json').then(function(r){return r.json()}),fetch('/art.json').then(function(r){return r.json()})]).then(function(a){R=a[0].r;genres=a[0].genres;ART=a[1];build();window.addEventListener('ltrbpack',function(){Array.prototype.forEach.call(stage.querySelectorAll('.cs'),function(el){var k=+el.parentNode.dataset.k,j=+el.dataset.j;el.querySelector('img').src=cover(picks[k].ids[j])})})}).catch(function(){root.style.display='none'});
})();
