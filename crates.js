(function(){
var root=document.getElementById('crates');if(!root)return;
var R=[],ART=null,genres=[],picks=[],cur=0,sel=-1;
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function seedOf(str){var h=2166136261;for(var i=0;i<str.length;i++){h^=str.charCodeAt(i);h=Math.imul(h,16777619)}return h>>>0}
function rng(seed){var a=seed;return function(){a|=0;a=a+0x6D2B79F5|0;var t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
function shuffle(arr,seed){var r=rng(seed),a=arr.slice();for(var i=a.length-1;i>0;i--){var j=Math.floor(r()*(i+1)),t=a[i];a[i]=a[j];a[j]=t}return a}
function dayKey(){var d=new Date();return d.getFullYear()+'-'+(d.getMonth()+1)+'-'+d.getDate()}
function cover(i){return ART&&ART[i]?'https://is1-ssl.mzstatic.com/image/thumb/'+ART[i]+'/300x300bb.jpg':''}
function build(){
 var day=dayKey(),by={};
 R.forEach(function(p,i){if(p[6]&&ART&&ART[i]){(by[p[3]]=by[p[3]]||[]).push(i)}});
 var gs=Object.keys(by).filter(function(g){return by[g].length>=40}).sort();
 var order=shuffle(gs,seedOf('genres'+day)).slice(0,3);
 picks=order.map(function(g){var seen={},out=[];shuffle(by[g],seedOf(day+g)).forEach(function(i){var a=R[i][1];if(!seen[a]&&out.length<12){seen[a]=1;out.push(i)}});return{name:genres[g],ids:out}});
 render()}
function render(){
 var c=picks[cur];if(!c)return;
 root.querySelector('.ctabs').innerHTML=picks.map(function(p,k){return '<button type="button" class="'+(k===cur?'on':'')+'" data-k="'+k+'">'+esc(p.name)+'</button>'}).join('');
 root.querySelector('.crow').innerHTML=c.ids.map(function(i){var p=R[i];return '<button type="button" class="sl'+(i===sel?' pick':'')+'" data-i="'+i+'" aria-label="'+esc(p[1]+', '+p[2])+'"><span class="cv"><img alt="" loading="lazy" src="'+cover(i)+'"></span><b>'+esc(p[1])+'</b><small>'+esc(p[2])+'</small></button>'}).join('');
 Array.prototype.forEach.call(root.querySelectorAll('.ctabs button'),function(b){b.onclick=function(){cur=+b.dataset.k;sel=-1;detail();render()}});
 Array.prototype.forEach.call(root.querySelectorAll('.sl'),function(b){b.onclick=function(){sel=sel===+b.dataset.i?-1:+b.dataset.i;detail();render()}});
}
function detail(){var el=root.querySelector('.cdetail');
 if(sel<0){el.innerHTML='<p class="chint">Tap a record to pull it from the crate.</p>';return}
 var p=R[sel];
 el.innerHTML='<div class="cd"><div class="cdart"><span class="cdisc"></span><img alt="" src="'+cover(sel)+'"></div><div><b>'+esc(p[2])+'</b><span>'+esc(p[1])+'</span><small>'+esc(genres[p[3]])+(p[8]?' \u00b7 '+p[8]:'')+'</small><a class="cbtn" href="/r/'+p[0]+'/">Listen to a preview</a></div></div>'}
function tick(){var n=new Date(),m=new Date(n.getFullYear(),n.getMonth(),n.getDate()+1),ms=m-n,h=Math.floor(ms/36e5),mi=Math.floor(ms%36e5/6e4);root.querySelector('.cfresh').textContent='Fresh crates in '+h+'h '+mi+'m'}
tick();setInterval(tick,60000);detail();
Promise.all([fetch('/map.json').then(function(r){return r.json()}),fetch('/art.json').then(function(r){return r.json()})]).then(function(a){R=a[0].r;genres=a[0].genres;ART=a[1];build()}).catch(function(){root.style.display='none'});
})();
