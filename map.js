(function(){
var cv=document.getElementById('mapc'),ctx=cv.getContext('2d'),tip=document.getElementById('maptip'),panel=document.getElementById('mapcard'),lvl=document.getElementById('maplevel');
var R=[],G=[],on=[],NB=null,view={s:1,x:0,y:0},fitS=1,sel=-1,hov=-1,dpr=Math.min(2,window.devicePixelRatio||1),W=0,H=0,near=[],ST={},gpos=[],trail=[],anim=0;
var imgs={},want={},ART=null,labelsA=[];
var LV={artists:2.6,records:7,art:14};
var pal=['#4e9be0','#e0763a','#59c06a','#e04f5f','#a07ad8','#c8a24a','#3cc5c5','#e07ab8','#9bd24a','#d8d84a','#7a8fe0','#d89a6a','#6ad8a8','#c06a6a','#8ab0c8','#b08ad8','#e8c85a','#5ab08a','#d86a9a','#88a0a0','#c88840','#6a9ad8','#a8c860','#d85a40','#8a70b0','#58b8d0','#d0a0c0','#a0b858','#e09050','#70c0a0','#c0c0c0'];
var B=window.LTRB_BASE==null?'/':window.LTRB_BASE;
var reduce=window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches;
var mc={};function mixc(h,t){var k=h+t.toFixed(2);if(mc[k])return mc[k];var v=parseInt(h.slice(1),16),r=v>>16,g=v>>8&255,b=v&255,br=40,bg=32,bb=28;return mc[k]='rgb('+Math.round(br+(r-br)*t)+','+Math.round(bg+(g-bg)*t)+','+Math.round(bb+(b-bb)*t)+')'}
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function sx(x){return view.x+x*view.s}function sy(y){return view.y+y*view.s}
function ramp(x,a,b){return Math.max(0,Math.min(1,(x-a)/(b-a)))}
function usable(){return W>700?W-330:W}
function fit(){var m=24,w=usable(),h=W>700?H:H*.55;fitS=Math.min(w,h)-m*2;view.s=fitS;view.x=(w-fitS)/2;view.y=(h-fitS)/2}
function size(){var b=cv.getBoundingClientRect();W=b.width;H=b.height;cv.width=W*dpr;cv.height=H*dpr;fit();draw()}
function lab(t,x,y,c,al){ctx.globalAlpha=al==null?1:al;ctx.lineWidth=4;ctx.strokeStyle='#120c09';ctx.strokeText(t,x,y);ctx.fillStyle=c;ctx.fillText(t,x,y);ctx.globalAlpha=1}
function inView(p,mx,my){var x=sx(p[4]),y=sy(p[5]);return x>mx&&y>my&&x<W-mx&&y<H-my}
function dcol(p){return mixc(pal[p[3]%pal.length],.3+.7*(p[9]==null?50:p[9])/100)}
function artUrl(i){if(window.LTRB_COVERS)return ART&&ART[i]?window.LTRB_COVERS+i+'.jpg':'';return ART&&ART[i]?'https://is1-ssl.mzstatic.com/image/thumb/'+ART[i]+'/200x200bb.jpg':''}
function wantArt(list){list.forEach(function(i){if(want[i])return;var u=artUrl(i);if(!u)return;want[i]=1;var im=new Image();im.onload=function(){imgs[i]=im;draw()};im.src=u})}
function draw(){ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,W,H);
 var k=view.s/fitS,r=Math.max(1.5,Math.min(6,view.s/330)),isn={};for(var q=0;q<near.length;q++)isn[near[q]]=1;
 var dim=sel>=0;
 lvl.textContent=k<LV.artists?'Genres':k<LV.records?'Artists':k<LV.art?'Records':'Album art';
 for(var g=0;g<G.length;g++){if(!on[g])continue;
  // third dimension: each dot has a depth (R[i][9], 0 = far, 100 = near). Far dots are dimmer and smaller, near ones solid and larger.
  for(var bn=0;bn<5;bn++){var dp=bn/4;ctx.fillStyle=dim?pal[g%pal.length]:mixc(pal[g%pal.length],.3+.7*dp);ctx.globalAlpha=dim?.22:.5+.5*dp;var rr=r*(.7+.5*dp);ctx.beginPath();
   for(var i=0;i<R.length;i++){var p=R[i];if(p[3]!==g||isn[i]||i===sel||Math.min(4,Math.floor((p[9]==null?50:p[9])/20))!==bn)continue;var x=sx(p[4]),y=sy(p[5]);if(x<-8||y<-8||x>W+8||y>H+8)continue;ctx.moveTo(x+rr,y);ctx.arc(x,y,rr,0,6.2832)}ctx.fill()}}
 ctx.globalAlpha=1;
 if(sel<0&&NB){
  var vis=[],inv={};for(var i=0;i<R.length;i++){var p=R[i];if(on[p[3]]&&inView(p,0,0)){vis.push(i);inv[i]=1}}
  if(vis.length<=900){ctx.strokeStyle='#E9B45C';ctx.lineCap='round';
   for(var v=0;v<vis.length;v++){var i=vis[v],l=NB[i];if(!l)continue;var p=R[i];
    for(var m=0;m<6&&m<l.length;m+=2){var jn=l[m];if(!inv[jn])continue;var st=l[m+1]/100,o=R[jn];ctx.globalAlpha=.03+.3*st*st*st;ctx.lineWidth=.4+1.6*st;ctx.beginPath();ctx.moveTo(sx(p[4]),sy(p[5]));ctx.lineTo(sx(o[4]),sy(o[5]));ctx.stroke()}}
   ctx.globalAlpha=1}
  if(hov>=0&&NB[hov]){var hl=NB[hov],hp=R[hov];ctx.strokeStyle='#E9B45C';
   for(var m=hl.length-2;m>=0;m-=2){var o=R[hl[m]],st=hl[m+1]/100;ctx.globalAlpha=.12+.7*st*st;ctx.lineWidth=.5+2.6*st;ctx.beginPath();ctx.moveTo(sx(hp[4]),sy(hp[5]));ctx.lineTo(sx(o[4]),sy(o[5]));ctx.stroke()}
   for(var m=hl.length-2;m>=0;m-=2){var o=R[hl[m]],st=hl[m+1]/100;ctx.globalAlpha=.5+.5*(o[9]==null?.5:o[9]/100);ctx.fillStyle=dcol(o);ctx.beginPath();ctx.arc(sx(o[4]),sy(o[5]),r+.5+2.5*st,0,6.2832);ctx.fill();if(st>.8){ctx.strokeStyle='#F3E6CF';ctx.lineWidth=1.5;ctx.stroke();ctx.strokeStyle='#E9B45C'}}
   ctx.globalAlpha=1}}
 if(sel>=0){var s=R[sel];ctx.strokeStyle='#E9B45C';
  for(var q=near.length-1;q>=0;q--){var o=R[near[q]],st=(ST[near[q]]||50)/100;ctx.globalAlpha=.1+.75*st*st;ctx.lineWidth=.5+3*st;ctx.beginPath();ctx.moveTo(sx(s[4]),sy(s[5]));ctx.lineTo(sx(o[4]),sy(o[5]));ctx.stroke()}
  for(var q=near.length-1;q>=0;q--){var o=R[near[q]],st=(ST[near[q]]||50)/100;ctx.globalAlpha=.5+.5*(o[9]==null?.5:o[9]/100);ctx.fillStyle=dcol(o);ctx.beginPath();ctx.arc(sx(o[4]),sy(o[5]),r+.5+2.5*st,0,6.2832);ctx.fill();if(st>.8){ctx.strokeStyle='#F3E6CF';ctx.lineWidth=1.5;ctx.stroke();ctx.strokeStyle='#E9B45C'}}
  ctx.globalAlpha=1
  ctx.strokeStyle='#E9B45C';ctx.lineWidth=2;ctx.beginPath();ctx.arc(sx(s[4]),sy(s[5]),r+5,0,6.2832);ctx.stroke()}
 if(hov>=0&&hov!==sel){ctx.strokeStyle='#fff';ctx.lineWidth=2;ctx.beginPath();ctx.arc(sx(R[hov][4]),sy(R[hov][5]),r+3,0,6.2832);ctx.stroke()}
 ctx.textAlign='center';
 var taken=[];function free(x,y,w,h){var b=[x-w/2,y-h,x+w/2,y];for(var t=0;t<taken.length;t++){var o=taken[t];if(b[0]<o[2]&&b[2]>o[0]&&b[1]<o[3]&&b[3]>o[1])return false}taken.push(b);return true}
 // covers (close in) and the picked record's neighbours
 var tiles=[];
 if(sel>=0){var all=[sel].concat(near);var showCov=k>=LV.records||true;
  all.slice().reverse().forEach(function(i){var p=R[i],x=sx(p[4]),y=sy(p[5]),st=i===sel?1:(ST[i]||50)/100;tiles.push([i,x,y,i===sel?54:28+18*st,0,i===sel?1:.4+.6*st])})}
 var artFade=ramp(k,LV.art-1,LV.art+1);
 if(artFade>0&&!dim){var vis=[];for(var i=0;i<R.length&&vis.length<400;i++){var p=R[i];if(on[p[3]]&&ART&&ART[i]&&inView(p,30,40))vis.push(i)}
  vis.forEach(function(i){if(tiles.length<60&&!tiles.some(function(t){return Math.abs(t[1]-sx(R[i][4]))<48&&Math.abs(t[2]-sy(R[i][5]))<56})){tiles.push([i,sx(R[i][4]),sy(R[i][5]),44,1])}})}
 var toLoad=[];
 tiles.forEach(function(t){taken.push([t[1]-t[3]/2-2,t[2]-t[3]-8,t[1]+t[3]/2+2,t[2]+14]);toLoad.push(t[0])});
 if(toLoad.length)wantArt(toLoad);
 // names by zoom
 ctx.font='700 12px Inter,system-ui,sans-serif';
 var gf=1-ramp(k,LV.artists-.4,LV.artists+1.6);
 if(gf>0)for(var g=0;g<G.length;g++){if(!on[g])continue;var gx=sx(gpos[g][0]),gy=sy(gpos[g][1]);if(gx<-20||gy<10||gx>W+20||gy>H-10)continue;var tw=ctx.measureText(G[g].toUpperCase()).width;if(free(gx,gy+6,tw+8,16))lab(G[g].toUpperCase(),gx,gy,pal[g%pal.length],gf)}
 var af=ramp(k,LV.artists-.6,LV.artists+1)*(1-ramp(k,LV.records,LV.records+2));
 if(af>0){ctx.font='600 10.5px Inter,system-ui,sans-serif';var c=0;for(var a=0;a<labelsA.length&&c<120;a++){var i=labelsA[a],p=R[i];if(!on[p[3]]||!inView(p,24,14))continue;var x=sx(p[4]),y=sy(p[5])-8;if(!free(x,y,110,14))continue;c++;lab(p[1],x,y,'#F3E6CF',.85*af)}}
 var rf=ramp(k,LV.records-.5,LV.records+1.5)*(1-ramp(k,LV.art,LV.art+2));
 if(rf>0){var c2=0;for(var i=0;i<R.length&&c2<90;i++){var p=R[i];if(!on[p[3]]||!inView(p,30,34))continue;var x=sx(p[4]),y=sy(p[5])-8;if(!free(x,y,124,28))continue;c2++;ctx.font='700 10px Inter,system-ui,sans-serif';lab(p[1],x,y-12,'#F3E6CF',.9*rf);ctx.font='400 9.5px Inter,system-ui,sans-serif';lab(p[2],x,y,'#cdbfae',rf)}}
 // draw covers on top
 tiles.forEach(function(t){var p=R[t[0]],im=imgs[t[0]],w=t[3],x=t[1]-w/2,y=t[2]-w-6;
  ctx.globalAlpha=t[4]?artFade:(t[5]||1);ctx.fillStyle='#2a1d16';ctx.fillRect(x,y,w,w);if(im)ctx.drawImage(im,x,y,w,w);
  ctx.strokeStyle=t[0]===sel?'#E9B45C':'rgba(243,230,207,.5)';ctx.lineWidth=t[0]===sel?2:1;ctx.strokeRect(x,y,w,w);
  ctx.font='600 9.5px Inter,system-ui,sans-serif';lab(p[1],t[1],t[2]+11,t[0]===sel?'#E9B45C':'#F3E6CF',t[4]?artFade:(t[5]||1))});
 ctx.globalAlpha=1;
}
function nearest(i){var s=R[i];
 if(NB&&NB[i]&&NB[i].length){var out=[],l=NB[i];for(var j=0;j<l.length;j+=2)out.push([l[j],l[j+1]]);return out}
 var ds=[];for(var j=0;j<R.length;j++){if(j===i||R[j][1]===s[1])continue;var dx=R[j][4]-s[4],dy=R[j][5]-s[5];ds.push([dx*dx+dy*dy,j])}
 ds.sort(function(a,b){return a[0]-b[0]});return ds.slice(0,20).map(function(a){return[a[1],null]})}
function tween(tx,ty,ts){if(reduce){view.s=ts;view.x=tx;view.y=ty;draw();return}
 var s0=view.s,x0=view.x,y0=view.y,t0=performance.now(),id=++anim;
 (function step(now){if(id!==anim)return;var t=Math.min(1,(now-t0)/450),e=1-Math.pow(1-t,3);view.s=s0+(ts-s0)*e;view.x=x0+(tx-x0)*e;view.y=y0+(ty-y0)*e;draw();if(t<1)requestAnimationFrame(step)})(t0)}
function frame(ids,keepZoom){var x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;ids.forEach(function(i){var p=R[i];x0=Math.min(x0,p[4]);x1=Math.max(x1,p[4]);y0=Math.min(y0,p[5]);y1=Math.max(y1,p[5])});
 var w=usable(),h=W>700?H:H*.55,m=70,bw=Math.max(.02,x1-x0),bh=Math.max(.02,y1-y0),s=Math.min((w-2*m)/bw,(h-2*m)/bh,fitS*30);
 if(keepZoom)s=Math.max(s,Math.min(view.s,fitS*30));
 tween(w/2-(x0+x1)/2*s,h/2-(y0+y1)/2*s,Math.max(fitS,s))}
function select(i,from){
 if(i<0){sel=-1;near=[];trail=[];panel.style.display='none';draw();return}
 if(from!=null&&from!==sel&&sel>=0)trail.push(sel);
 sel=i;var nn=nearest(i);ST={};nn.forEach(function(a,k){ST[a[0]]=a[1]!=null&&a[1]>=0?a[1]:Math.round(100-85*k/Math.max(1,nn.length-1))});near=nn.map(function(a){return a[0]}).filter(function(j){return on[R[j][3]]});
 var s=R[i],link=s[6]?'/r/'+s[0]+'/':(s[7]?'https://music.apple.com/album/'+s[7]:'');
 panel.style.display='block';
 panel.innerHTML='<div class="mp-h"><img alt="" id="mapart" '+(artUrl(i)?'src="'+artUrl(i)+'"':'')+'><div class="mp-t"><b>'+esc(s[2])+'</b><small>'+esc(s[1])+'<br>'+esc(G[s[3]])+'</small>'+(link?'<a href="'+link+'">'+(s[6]?'Open this record':'Open in Apple Music')+'</a>':'')+'</div><button class="x" aria-label="Close">\u00d7</button></div>'
  +(trail.length?'<button class="mp-back" type="button">\u2190 Back</button>':'')
  +'<div class="mp-l">Closest to this record</div>'
  +nn.map(function(a){var q=R[a[0]];return '<button class="mp-r" data-j="'+a[0]+'" type="button"><span class="mp-d" style="background:'+dcol(q)+'"></span><b>'+esc(q[2])+'</b><small>'+esc(q[1])+' \u00b7 '+esc(G[q[3]])+'</small><span class="mp-bar" title="Closeness"><i style="width:'+ST[a[0]]+'%"></i></span></button>'}).join('');
 panel.scrollTop=0;
 panel.querySelector('.x').onclick=function(){select(-1)};
 var bk=panel.querySelector('.mp-back');if(bk)bk.onclick=function(){var p=trail.pop();select(p)};
 Array.prototype.forEach.call(panel.querySelectorAll('.mp-r'),function(b){b.onclick=function(){select(+b.dataset.j,sel)}});
 frame([i].concat(near));
}
function pick(mx,my){var b=-1,bd=1e9,lim=Math.max(8,Math.min(6,view.s/330)+6);lim*=lim;for(var i=0;i<R.length;i++){var p=R[i];if(!on[p[3]])continue;var dx=sx(p[4])-mx,dy=sy(p[5])-my,d=dx*dx+dy*dy;if(d<lim&&d<bd){bd=d;b=i}}return b}
var ptr={},drag=null,pinch=null;
cv.addEventListener('pointerdown',function(e){anim++;cv.setPointerCapture(e.pointerId);ptr[e.pointerId]=[e.clientX,e.clientY];var n=Object.keys(ptr).length;
 if(n===1)drag={x:e.clientX,y:e.clientY,vx:view.x,vy:view.y,m:false};else if(n===2){var k=Object.keys(ptr),a=ptr[k[0]],b=ptr[k[1]];pinch={d:Math.hypot(a[0]-b[0],a[1]-b[1]),s:view.s,x:view.x,y:view.y};drag=null}});
cv.addEventListener('pointermove',function(e){var b=cv.getBoundingClientRect(),mx=e.clientX-b.left,my=e.clientY-b.top;
 if(ptr[e.pointerId])ptr[e.pointerId]=[e.clientX,e.clientY];
 if(pinch){var k=Object.keys(ptr);if(k.length<2)return;var a=ptr[k[0]],c=ptr[k[1]],d=Math.hypot(a[0]-c[0],a[1]-c[1]),cx=(a[0]+c[0])/2-b.left,cy=(a[1]+c[1])/2-b.top,ns=Math.min(fitS*60,Math.max(fitS*.8,pinch.s*d/pinch.d)),f=ns/pinch.s;view.x=cx-(cx-pinch.x)*f;view.y=cy-(cy-pinch.y)*f;view.s=ns;draw();return}
 if(drag){var dx=e.clientX-drag.x,dy=e.clientY-drag.y;if(Math.abs(dx)+Math.abs(dy)>4)drag.m=true;if(drag.m){view.x=drag.vx+dx;view.y=drag.vy+dy;cv.style.cursor='grabbing';draw()}return}
 if(e.pointerType==='mouse'){var h=pick(mx,my);if(h!==hov){hov=h;draw()}
  if(h>=0){var p=R[h];tip.style.display='block';tip.innerHTML='<b>'+esc(p[1])+'</b><br>'+esc(p[2])+'<br><small>'+esc(G[p[3]])+'</small>';tip.style.left=Math.min(mx+14,W-270)+'px';tip.style.top=(my+14)+'px'}else tip.style.display='none'}});
function up(e){var b=cv.getBoundingClientRect();cv.style.cursor='grab';
 if(drag&&!drag.m&&ptr[e.pointerId]){var h=pick(e.clientX-b.left,e.clientY-b.top);select(h,sel)}
 delete ptr[e.pointerId];if(Object.keys(ptr).length<2)pinch=null;if(!Object.keys(ptr).length)drag=null}
cv.addEventListener('pointerup',up);cv.addEventListener('pointercancel',up);
cv.addEventListener('wheel',function(e){e.preventDefault();anim++;var b=cv.getBoundingClientRect(),mx=e.clientX-b.left,my=e.clientY-b.top,s=Math.min(fitS*60,Math.max(fitS*.8,view.s*Math.exp(-e.deltaY*.0015))),k=s/view.s;view.x=mx-(mx-view.x)*k;view.y=my-(my-view.y)*k;view.s=s;draw()},{passive:false});
document.getElementById('mapreset').onclick=function(){select(-1);var s=view.s,x=view.x,y=view.y;fit();var s1=view.s,x1=view.x,y1=view.y;view.s=s;view.x=x;view.y=y;tween(x1,y1,s1)};
var qi=document.getElementById('mapq'),res=document.getElementById('mapres');
qi.oninput=function(){var q=qi.value.toLowerCase().trim();if(q.length<2){res.style.display='none';return}
 var m=[];for(var i=0;i<R.length&&m.length<8;i++)if((R[i][1]+' '+R[i][2]).toLowerCase().indexOf(q)>-1)m.push(i);
 res.innerHTML=m.map(function(i){return '<button data-i="'+i+'">'+esc(R[i][1])+' \u2014 '+esc(R[i][2])+'</button>'}).join('');res.style.display=m.length?'block':'none';
 Array.prototype.forEach.call(res.children,function(b){b.onclick=function(){select(+b.dataset.i);res.style.display='none'}})};
addEventListener('resize',size);
fetch(B+'map.json').then(function(r){return r.json()}).then(function(d){G=d.genres;R=d.r;
 var by={},seen={};R.forEach(function(p,i){(by[p[3]]=by[p[3]]||[]).push(p);if(!seen[p[1]]){seen[p[1]]=1;labelsA.push(i)}});
 G.forEach(function(n,g){on[g]=true;var a=(by[g]||[]).map(function(p){return p[4]}).sort(function(a,b){return a-b}),b=(by[g]||[]).map(function(p){return p[5]}).sort(function(a,b){return a-b}),h=a.length>>1;gpos[g]=[a[h]||0,b[h]||0]});
 var ch=document.getElementById('mapchips');G.forEach(function(n,g){var c=document.createElement('span');c.textContent=n;c.style.color=pal[g%pal.length];c.style.borderColor=pal[g%pal.length];
  c.onclick=function(e){if(e.shiftKey){G.forEach(function(_,k){on[k]=k===g});Array.prototype.forEach.call(ch.children,function(x){x.classList.toggle('off',x!==c)})}else{on[g]=!on[g];c.classList.toggle('off',!on[g])}select(-1);draw()};ch.appendChild(c)});
 document.getElementById('mapcount').textContent=R.length.toLocaleString('en-US')+' records';size();
 fetch(B+'art.json').then(function(r){return r.json()}).then(function(a){ART=a;draw()}).catch(function(){});
 fetch(B+'neighbours.json').then(function(r){return r.json()}).then(function(n){NB=n}).catch(function(){})});
})();
