const {chromium}=require('playwright');const fs=require('fs');const path=require('path');
(async()=>{const dir=process.argv[2],out=process.argv[3],fps=+(process.argv[4]||30),only=process.argv[5];
const dur=JSON.parse(fs.readFileSync(path.join(dir,'durations.json')));
const b=await chromium.launch();const p=await b.newPage({viewport:{width:1920,height:1080}});
fs.mkdirSync(out,{recursive:true});let f=0;
for(let i=0;i<dur.length;i++){await p.goto('file://'+path.resolve(dir,`s${String(i+1).padStart(2,'0')}.html`));await p.waitForTimeout(300);
 const n=dur[i]*fps;for(let k=0;k<n;k++){const t=k/fps; if(only){ if(!only.split(',').map(Number).some(x=>Math.abs(x-(f/fps))<0.5/fps)){f++;continue;} }
 await p.evaluate(t=>render(t),t);await p.screenshot({path:path.join(out,`f${String(f).padStart(5,'0')}.png`)});f++;}}
await b.close();console.log('frames',f);})();
