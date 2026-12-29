const el=id=>document.getElementById(id),chart=el('chart'),time=t=>String(Math.floor(t/60)).padStart(2,'0')+':'+String(t%60).padStart(2,'0')
let t=98,timer,mode=1
// Event times are elapsed seconds. Each entry has a matching label at the same index.
const points=[0,45,98,112,120],labels=['Recording started','Reference window','GPU rise','Last valid sample','Recording interrupted']
el('events').innerHTML=points.map((s,i)=>'<button class="event" data-second="'+s+'"><time>'+time(s)+'</time>'+labels[i]+'</button>').join('')
// Match the Python demo curves. The replay and CSV paths handle the final eight missing seconds.
const val=(s,k)=>k?65+2*Math.sin((s-98)*.23):58+Math.min(14,Math.max(0,(s-70)*.54))+Math.sin((s-98)*.31)
// Synchronize the slider, sensor cards and chart each time the cursor moves.
function draw(n){
t=Math.max(0,Math.min(120,n));el('seek').value=t;el('clock').textContent=time(t)
for(let k=0;k<2;k++)el(k?'cpu':'gpu').textContent=t>112?'N/A':+val(t,k).toFixed(1)+'°C'
el('power').textContent=t>112?'N/A':'350 W'
el('msg').textContent=t>112?'No sample available at '+time(t)+'.':time(t)+'  ·  '+(t===112?'Last valid sample':t>=98?'GPU elevated relative to reference':t>70?'GPU warming':'Reference window')
document.querySelectorAll('.event').forEach((b,i)=>b.classList.toggle('active',points[i]===t))
// Map seconds to horizontal pixels and temperatures to an inverted vertical axis.
let W=Math.max(300,chart.clientWidth),H=W<500?188:220,x=s=>28+(W-49)*s/120,y=v=>12+(80-v)*H/30
chart.setAttribute('viewBox','0 0 '+W+' '+(H+43))
// Shade the interval after the last valid sample to make the missing data visible.
let html='<rect x="'+x(112)+'" y="12" width="'+(x(120)-x(112))+'" height="'+H+'" fill="#f5bd7722"/>'
for(let v=50;v<=80;v+=5)html+='<path stroke="#363a40" d="M28 '+y(v)+'H'+x(120)+'"/><text x="0" y="'+(y(v)+4)+'" fill="#adbaca" font-size="12">'+v+'</text>'
for(let s=0;s<=120;s+=30)html+='<text text-anchor="middle" x="'+x(s)+'" y="'+(H+34)+'" fill="#adbaca" font-size="12">'+time(s)+'</text>'
// Draw only seconds 0 through 112. Extending either trace to 120 would invent readings.
for(let k of [1,0]){let color=k?'#98c5ff':'#f5bd77';html+='<polyline fill="none" stroke="'+color+'" stroke-width="2.5" points="'+Array.from({length:113},(_,s)=>x(s)+','+y(val(s,k))).join(' ')+'"/>';if(t<=112)html+='<circle cx="'+x(t)+'" cy="'+y(val(t,k))+'" r="5" fill="'+color+'"/>'}
chart.innerHTML=html+'<path stroke="white" stroke-dasharray="4 4" d="M'+x(t)+' 12v'+H+'"/>'
if(t===120)pause()
}
function pause(){clearInterval(timer);timer=null;el('play').textContent='Play'}
// Restart at zero only at the end. Otherwise resume from the selected second.
function play(){if(t===120)draw(0);timer=setInterval(()=>draw(t+1),1000/+el('rate').value);el('play').textContent='Pause'}
el('rate').onchange=()=>{if(timer){pause();play()}}
el('play').onclick=()=>timer?pause():play()
el('seek').oninput=e=>draw(+e.target.value)
el('next').onclick=()=>draw(t+1);el('back').onclick=()=>draw(t-1)
// Translate the click from screen pixels to a second on the timeline, accounting for chart margins.
chart.onclick=e=>draw(Math.round(120*((e.clientX-chart.getBoundingClientRect().left)*Math.max(300,chart.clientWidth)/chart.clientWidth-28)/(Math.max(300,chart.clientWidth)-49)))
const tabs=[...document.querySelectorAll('.tabs button')]
// Switching tabs pauses replay but leaves a manual demo recording running.
function page(name){
 pause()
 tabs.forEach(b=>{let active=b.textContent===name;el(b.textContent).hidden=!active;b.setAttribute('aria-pressed',active)})
 if(name==='Replay')draw(t)
}
tabs.forEach(b=>b.onclick=()=>page(b.textContent))
// Open Replay before drawing so the chart can measure its visible width.
function jump(n){page('Replay');draw(n)}
window.onresize=()=>{if(!el('Replay').hidden)draw(t)}
function profile(k){
 // Filter only the inventory rows inside Profiles. The Monitor list stays complete.
 document.querySelectorAll('#Profiles [data-hardware]').forEach(row => {
   row.hidden = k !== 2 && row.dataset.hardware !== (k === 0 ? 'gpu' : 'cpu')
 })
 const sensors=['GPU core','CPU package']
 // Filter 2 shows both sensors. Filters 0 and 1 isolate the GPU and CPU respectively.
 const selected=k===2?[0,1]:[k]
 for(let i=0;i<3;i++)el('choose'+i).setAttribute('aria-pressed',i===k)
 el('distribution').textContent=selected.map(i=>sensors[i]).join(' & ')+' temperature distribution'
 const bins={}
 el('readings').innerHTML=selected.map(i=>{
   // Sort the first 60 readings before taking the two middle values for the median.
   const xs=Array.from({length:60},(_,s)=>val(s,i)).sort((a,b)=>a-b)
   // Round only for the histogram. Use the original values for the median.
   for(const x of xs)(bins[Math.round(x)]??=[0,0])[i]++
   return '<div class="reading"><b class="'+(i?'blue':'gold')+'">'+sensors[i]+'</b><p>Simulated temperature</p><strong>'+((xs[29]+xs[30])/2).toFixed(1)+'°C</strong>At 01:38 · '+val(98,i)+'°C</div>'
 }).join('')
 // Scale both sets of bars against the same maximum so their lengths can be compared.
 const peak=Math.max(...Object.values(bins).flat())
 el('hist').innerHTML=Object.entries(bins).map(([degree,counts])=>'<div class="bucket">'+degree+'°C<div>'+selected.map(i=>'<div class="sample '+(i?'blue':'gold')+'">'+(i?'CPU':'GPU')+'<div class="track"><i style="width:'+100*counts[i]/peak+'%"></i></div>'+counts[i]+'</div>').join('')+'</div></div>').join('')
}
// Keep manual recordings in browser memory. Reloading the page clears these sessions.
let capture=null,runs=[],rows=[],step,maxTime
// Use the active timer as the recording state so a second click stops the same run.
function recordDemo(){
 if(capture!==null){
 clearInterval(capture);capture=null;runs.push(rows);let i=runs.length
 el('history').insertAdjacentHTML('afterbegin','<article class="line"><div><small>DEMO '+i+' · COMPLETE</small><h2>'+time(rows.at(-1)[0])+' · '+rows.length+' samples</h2></div><button data-export="'+i+'">↓ CSV</button></article>')
 el('record').textContent='● Start demo recording';el('status').textContent='Saved to Sessions';el('indicator').textContent='DEMO • STANDBY';return}
 rows=[];step=+el('interval').value;maxTime=+el('limit').value
 el('record').textContent='■ Stop recording';el('status').textContent='Recording simulated sensors'
 // Take the first sample immediately at time zero, then wait for each interval.
 capture=setInterval(tick,step*1000);tick()
}
// Derive demo time from the row count to keep the exported sample spacing uniform.
function tick(){
 let s=rows.length*step,r=[s,...[0,1].map(k=>+val(s,k).toFixed(1)),350];rows.push(r)
 el('indicator').textContent='● RECORDING DEMO  '+time(s);el('elapsed').textContent=time(s)+' ELAPSED'
 el('lg').textContent='GPU '+r[1]+'°C';el('lc').textContent='CPU '+r[2]+'°C';el('lp').textContent='350 W'
 el('live').innerHTML=[1,2].map(k=>'<polyline fill="none" stroke="'+(k===1?'#f5bd77':'#98c5ff')+'" stroke-width="3" points="'+rows.slice(-61).map((x,i)=>i*10+','+(78-x[k])*5).join(' ')+'"/>').join('')
 if(s>=maxTime)recordDemo()
}
// Build the download in the browser so demo exports work offline.
function download(name,body,type){let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([body],{type}));a.download='ThermalWatch-'+name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)}
function saveCSV(i){
 // Index zero selects the fixed example. Manual sessions start at one. Empty cells preserve gaps.
 let data=i?runs[i-1]:Array.from({length:121},(_,s)=>s>112?[s,'','','']:[s,val(s,0).toFixed(1),val(s,1).toFixed(1),350])
 download((i?'demo-'+i:'024')+'.csv',['seconds,gpu_c,cpu_c,gpu_w',...data.map(r=>r.join(','))].join('\n'),'text/csv')
}
// The report describes the fixed demonstration session only.
function report(){download('024.txt','ThermalWatch • Synthetic session 024\n\nThermal cause inconclusive.\n01:38 GPU 72 °C, CPU 65 °C, GPU power 350 W.\nFirst-minute GPU median ~58 °C. No thermal slowdown recorded.\n01:52 Last valid sample. Final 8 seconds missing.\n','text/plain')}
// Listen on the page so buttons added after a recording also work.
// A click on the nested time label should behave like a click on its button.
document.addEventListener('click', event => {
    const button = event.target.closest('button')
    if (!button) return

    const data = button.dataset
    if (data.jump !== undefined) jump(Number(data.jump))
    if (data.profile !== undefined) profile(Number(data.profile))
    if (data.export !== undefined) saveCSV(Number(data.export))
    if (data.second !== undefined) {
        pause()
        draw(Number(data.second))
    }
})

el('record').onclick = recordDemo
el('saveReport').onclick = report

// Apply a settings change to the speed control even during active playback.
el('defaultRate').onchange = event => {
    el('rate').value = event.target.value
    el('rate').onchange()
}

// Open the combined profiles view and position replay at the GPU rise.
profile(2)
jump(98)
