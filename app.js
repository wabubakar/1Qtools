"use strict";
/* 1QUANT licence guard: this copy only runs behind the licence-protected
   server.py with a valid 1QTools licence. Served statically, copied without
   the licence system, or with the licence removed, the app crashes to the
   licence screen instead of running. The owner's licensed domain
   (1qtools.com) is exempt because that deployment is licence-bound. */
(function(){
  if(/^(www\.)?1qtools\.com$/i.test(location.hostname))return;
  document.documentElement.style.visibility="hidden";
  function crash(){
    document.documentElement.style.visibility="visible";
    document.documentElement.innerHTML='<head><title>1QTools — Licence Required</title></head>'+
    '<body style="margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;'+
    'background:#050b1d;color:#eef2ff;font-family:system-ui,sans-serif;padding:20px;text-align:center">'+
    '<main><div style="font-size:34px;font-weight:800">1QTools</div>'+
    '<p style="color:#aeb9dd;line-height:1.6;max-width:420px">This copy of 1QTools is licence-protected by 1QUANT '+
    'and cannot run without a valid licence. Run it through the official licence-protected server '+
    'and activate your licence key.</p>'+
    '<p><a href="https://1quant.dev" style="color:#7dd3fc">1QUANT — Beyond The Next Dimension</a></p></main></body>';
    throw new Error("1QTools licence required");
  }
  fetch("/health",{cache:"no-store"}).then(function(r){return r.json();})
    .then(function(d){
      if(d&&d.licence_valid===true){document.documentElement.style.visibility="visible";}
      else crash();
    }).catch(crash);
})();
/* 1QTools by 1QUANT — all tools run locally in the browser. */
/* Error log: real visitor browser errors go to the Admin Bug Log
   (message + page path only, max 5 per session, third-party filtered). */
(function(){let sent=0;const seen=new Set();
function report(msg){try{if(sent>=5||!msg)return;msg=String(msg).slice(0,300);
const low=msg.toLowerCase();
if(/googlesyndication|adsbygoogle|doubleclick|resizeobserver|script error/.test(low))return;
if(seen.has(msg))return;seen.add(msg);sent++;
const tool=(location.pathname.match(/^\/tools\/([a-z0-9-]+)/)||[])[1]||"home";
const data=JSON.stringify({message:msg,url:location.pathname,tool});
if(navigator.sendBeacon)navigator.sendBeacon("/tools/error-log",new Blob([data],{type:"application/json"}));
else fetch("/tools/error-log",{method:"POST",headers:{"Content-Type":"application/json"},body:data,keepalive:true}).catch(()=>{});
}catch(e){}}
window.addEventListener("error",e=>report(e.message||"Unknown error"));
window.addEventListener("unhandledrejection",e=>report((e.reason&&e.reason.message)||e.reason||"Unhandled rejection"));
})();
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const CATS={image:"Image Tools",pdf:"PDF Tools",video:"Video Tools",audio:"Audio Tools",ai:"AI Tools",text:"Text Tools",business:"Business Tools",dev:"Developer Tools",calc:"Calculators"};
const TOOLS=[
 {id:"aichat",cat:"ai",icon:"🤖",name:"AI Chat",desc:"Chat with an on-device AI assistant — ask questions, write emails, calculate, summarize and get ideas. Private, no sign-up.",kw:"ai chat chatbot assistant ask question gpt write email ideas help"},
 {id:"compress",cat:"image",icon:"🗜️",name:"Image Compressor",desc:"Reduce JPG, PNG and WebP file size with a quality slider.",kw:"compress shrink reduce size jpg png webp optimize"},
 {id:"resize",cat:"image",icon:"📐",name:"Image Resizer",desc:"Resize an image to exact width and height in pixels or percent.",kw:"resize dimensions width height scale"},
 {id:"convert",cat:"image",icon:"🔄",name:"Image Converter",desc:"Convert between JPG, PNG and WebP formats instantly.",kw:"convert jpg to png png to jpg webp format"},
 {id:"crop",cat:"image",icon:"✂️",name:"Image Cropper",desc:"Crop an image with free or preset aspect ratios like 1:1 and 16:9.",kw:"crop cut trim aspect ratio square"},
 {id:"rotate",cat:"image",icon:"🔃",name:"Rotate & Flip Image",desc:"Rotate by 90° steps or flip horizontally and vertically.",kw:"rotate flip mirror turn"},
 {id:"effects",cat:"image",icon:"🎨",name:"Photo Effects",desc:"Brightness, contrast, saturation, blur, grayscale, sepia and more.",kw:"filter effect brightness contrast blur grayscale sepia edit"},
 {id:"img2pdf",cat:"image",icon:"📄",name:"Image to PDF",desc:"Combine one or many images into a single PDF file.",kw:"image to pdf jpg to pdf merge photos pdf"},
 {id:"favicon",cat:"image",icon:"⭐",name:"Favicon Generator",desc:"Create 16, 32, 48, 180 and 512 px icons from any image.",kw:"favicon icon ico website logo"},
 {id:"palette",cat:"image",icon:"🌈",name:"Color Palette Extractor",desc:"Pull the dominant colors out of any image as HEX codes.",kw:"color palette extract dominant hex"},
 {id:"imginfo",cat:"image",icon:"ℹ️",name:"Image Info & Metadata Remover",desc:"See image details and download a clean copy without metadata.",kw:"exif metadata remove info details privacy"},
 {id:"wordcount",cat:"text",icon:"🔢",name:"Word Counter",desc:"Count words, characters, sentences, paragraphs and reading time.",kw:"word count characters letters sentences"},
 {id:"case",cat:"text",icon:"🔤",name:"Case Converter",desc:"UPPERCASE, lowercase, Title Case, camelCase, snake_case and more.",kw:"case uppercase lowercase title camel snake"},
 {id:"slug",cat:"text",icon:"🔗",name:"Slug Generator",desc:"Turn any title into a clean URL-friendly slug.",kw:"slug url permalink seo"},
 {id:"lines",cat:"text",icon:"🧹",name:"Remove Duplicate Lines",desc:"Remove duplicates, sort lines A–Z and trim empty lines.",kw:"duplicate lines sort remove unique"},
 {id:"findreplace",cat:"text",icon:"🔍",name:"Find & Replace",desc:"Find and replace text with case-sensitive option.",kw:"find replace substitute"},
 {id:"lorem",cat:"text",icon:"📝",name:"Lorem Ipsum Generator",desc:"Generate placeholder paragraphs, sentences or words.",kw:"lorem ipsum placeholder dummy text"},
 {id:"password",cat:"text",icon:"🔐",name:"Password Generator",desc:"Strong random passwords with custom length and symbols.",kw:"password strong random secure generator"},
 {id:"uuid",cat:"text",icon:"🆔",name:"UUID Generator",desc:"Generate random UUID v4 values, one or many at a time.",kw:"uuid guid random id"},
 {id:"qr",cat:"dev",icon:"📱",name:"QR Code Generator",desc:"Create a QR code for a link, text, phone number or Wi-Fi.",kw:"qr code generator barcode link wifi"},
 {id:"json",cat:"dev",icon:"🧩",name:"JSON Formatter",desc:"Format, validate and minify JSON with clear error messages.",kw:"json format validate minify beautify"},
 {id:"base64",cat:"dev",icon:"🔡",name:"Base64 Encode / Decode",desc:"Encode text to Base64 or decode it back, UTF-8 safe.",kw:"base64 encode decode"},
 {id:"urlcodec",cat:"dev",icon:"🌐",name:"URL Encode / Decode",desc:"Percent-encode or decode any URL or text.",kw:"url encode decode percent uri"},
 {id:"hash",cat:"dev",icon:"#️⃣",name:"Hash Generator",desc:"SHA-1, SHA-256, SHA-384 and SHA-512 hashes of any text.",kw:"hash sha256 sha1 md5 checksum"},
 {id:"color",cat:"dev",icon:"🎯",name:"Color Converter",desc:"Convert HEX, RGB and HSL with a visual color picker.",kw:"color hex rgb hsl picker convert"},
 {id:"unit",cat:"calc",icon:"📏",name:"Unit Converter",desc:"Length, weight, temperature, data and speed conversions.",kw:"unit convert km miles kg pounds celsius data mb gb"},
 {id:"percent",cat:"calc",icon:"💯",name:"Percentage Calculator",desc:"Percent of a number, increase, decrease and difference.",kw:"percentage percent discount increase"},
 {id:"gst",cat:"calc",icon:"🧾",name:"GST Calculator",desc:"Add or remove GST with CGST and SGST split. Made for India.",kw:"gst tax cgst sgst india invoice"},
 {id:"emi",cat:"calc",icon:"🏦",name:"EMI Calculator",desc:"Monthly EMI, total interest and total payment for any loan.",kw:"emi loan interest monthly installment"},
 {id:"bmi",cat:"calc",icon:"⚖️",name:"BMI Calculator",desc:"Body Mass Index from height and weight with category.",kw:"bmi body mass index weight height health"},
 {id:"age",cat:"calc",icon:"🎂",name:"Age Calculator",desc:"Exact age in years, months and days from date of birth.",kw:"age date of birth years calculator"},
 {id:"bgremove",cat:"image",icon:"🪄",name:"Background Remover",desc:"Remove a photo background — AI person cutout or solid-color removal, transparent PNG.",kw:"background remove remover transparent cutout ai person chroma"},
 {id:"pdfmerge",cat:"pdf",icon:"📚",name:"Merge PDF",desc:"Combine two or more PDF files into one PDF, in your chosen order.",kw:"merge pdf combine join pdf files"},
 {id:"pdfsplit",cat:"pdf",icon:"✂️",name:"Split PDF",desc:"Extract selected pages from a PDF into a new PDF file.",kw:"split pdf extract pages separate"},
 {id:"pdfrotate",cat:"pdf",icon:"🔄",name:"Rotate PDF",desc:"Rotate every page of a PDF by 90, 180 or 270 degrees.",kw:"rotate pdf pages turn orientation"},
 {id:"text2pdf",cat:"pdf",icon:"📝",name:"Text to PDF",desc:"Turn typed or pasted text into a clean multi-page A4 PDF.",kw:"text to pdf create pdf document notes"},
 {id:"pdfinfo",cat:"pdf",icon:"ℹ️",name:"PDF Info & Text Extractor",desc:"See PDF page count, size and metadata, and extract its text.",kw:"pdf info pages extract text metadata read"},
 {id:"videocompress",cat:"video",icon:"🎬",name:"Video Compressor",desc:"Shrink a video by lowering resolution and bitrate. Downloads as WebM.",kw:"video compress shrink reduce size mp4 webm"},
 {id:"videotrim",cat:"video",icon:"✂️",name:"Video Trimmer",desc:"Cut a start-to-end clip from any video and download it.",kw:"video trim cut clip shorten"},
 {id:"videothumb",cat:"video",icon:"🖼️",name:"Video Thumbnail Extractor",desc:"Grab any frame from a video as a JPG or PNG thumbnail.",kw:"video thumbnail frame extract image snapshot"},
 {id:"summarize",cat:"ai",icon:"🧠",name:"AI Text Summarizer",desc:"Smart extractive summary — picks the most important sentences from long text.",kw:"ai summarize summary tldr shorten article"},
 {id:"sentiment",cat:"ai",icon:"💬",name:"AI Sentiment Analyzer",desc:"Check if text sounds positive, negative or neutral, with a score.",kw:"ai sentiment positive negative mood review analyze"},
 {id:"keywords",cat:"ai",icon:"🏷️",name:"AI Keyword Extractor",desc:"Find the most important keywords and phrases in any text for SEO.",kw:"ai keywords extract seo tags phrases"},
 {id:"grammar",cat:"ai",icon:"✅",name:"Grammar & Writing Checker",desc:"Fix capitalization, spacing, repeated words and punctuation mistakes.",kw:"grammar check spelling writing fix english"},
 {id:"imganalyze",cat:"ai",icon:"👁️",name:"AI Image Analyzer",desc:"Analyze brightness, contrast, sharpness, colors and quality of an image.",kw:"ai image analyze quality brightness sharpness colors"},
 {id:"audiotrim",cat:"audio",icon:"🎵",name:"Audio Trimmer",desc:"Cut a start-to-end clip from MP3, WAV, M4A or OGG audio and download it as WAV.",kw:"audio trim cut clip mp3 wav ringtone shorten"},
 {id:"audioconvert",cat:"audio",icon:"🔊",name:"Audio Converter & Compressor",desc:"Convert audio to WAV and shrink it with mono, sample-rate and bit-depth options.",kw:"audio convert compressor mp3 to wav m4a ogg shrink"},
 {id:"voicerecorder",cat:"audio",icon:"🎙️",name:"Voice Recorder",desc:"Record your voice with the microphone and download the recording.",kw:"voice recorder record audio microphone mic sound"},
 {id:"meme",cat:"image",icon:"😂",name:"Meme Maker",desc:"Add bold top and bottom text to any image and download your meme.",kw:"meme maker generator funny image text caption"},
 {id:"gifmaker",cat:"image",icon:"🎞️",name:"GIF Maker",desc:"Turn multiple images into an animated GIF with frame speed control.",kw:"gif maker animated images to gif animation frames"},
 {id:"invoice",cat:"business",icon:"🧾",name:"Invoice Generator",desc:"Create a professional invoice with items, GST, totals and PDF download.",kw:"invoice generator bill gst pdf business receipt"},
 {id:"resume",cat:"business",icon:"💼",name:"AI Resume Builder",desc:"AI writes your summary, suggests skills, improves bullets and matches job keywords — with professional templates and designed PDF.",kw:"ai resume builder cv maker job pdf biodata professional template ats"},
 {id:"signature",cat:"business",icon:"✍️",name:"Signature Maker",desc:"Draw or type your signature and download it as a transparent PNG.",kw:"signature maker sign draw transparent png digital"},
 {id:"barcode",cat:"dev",icon:"▦",name:"Barcode Generator",desc:"Generate Code 128, EAN-13, Code 39 and UPC barcodes as PNG or SVG.",kw:"barcode generator code128 ean13 code39 upc label"},
 {id:"ocr",cat:"ai",icon:"🔎",name:"OCR — Image to Text",desc:"Extract English or Hindi text from a photo, screenshot or scanned page.",kw:"ocr image to text extract scan photo hindi english tesseract"},
 {id:"speech2text",cat:"ai",icon:"🗣️",name:"Speech to Text",desc:"Speak into your microphone and turn your voice into typed text.",kw:"speech to text voice typing dictation microphone hindi english"},
 {id:"backlink",cat:"business",icon:"🔗",name:"Backlink Generator",desc:"Enter your website and tap AI Auto Fill, then get direct free submit links, ready-to-paste listings, backlink snippets and outreach emails.",kw:"backlink generator ai auto fill seo link building anchor text outreach guest post directory submission website promotion"},
];
const byId=id=>TOOLS.find(t=>t.id===id);
const slugify=s=>s.toLowerCase().replace(/&/g," and ").replace(/[^a-z0-9]+/g,"-").replace(/^-+|-+$/g,"");
const slugOf=t=>slugify(t.name);
const bySlug=s=>TOOLS.find(t=>slugOf(t)===s);
const toolURL=t=>"/tools/"+slugOf(t)+"/";
function navTo(url){history.pushState(null,"",url);route()}
/* Visitor analytics (real-time in Admin): anonymous counting only —
   page/tool, device type and referrer host. No file/text data is sent,
   no IP is stored server-side, bots are filtered, Do Not Track respected. */
const trackVisit=(()=>{let lastPath="",lastAt=0;
function storedId(store,key){try{if(!store)throw 0;let v=store.getItem(key);
if(!v){v=(window.crypto&&crypto.randomUUID)?crypto.randomUUID():("id-"+Date.now()+"-"+Math.random().toString(36).slice(2,14));store.setItem(key,v)}
return v}catch(e){return "id-"+Math.random().toString(36).slice(2,14)}}
const vid=storedId(typeof localStorage!=="undefined"?localStorage:null,"qtools_vid"),sid=storedId(typeof sessionStorage!=="undefined"?sessionStorage:null,"qtools_sid");
function payload(type){const path=location.pathname||"/";
const m=path.match(/^\/tools\/([a-z0-9-]+)\/?$/);
const tool=(m&&bySlug(m[1]))?m[1]:"";
const w=window.innerWidth||0;
let ref="";try{ref=document.referrer?new URL(document.referrer).hostname:""}catch(e){}
return JSON.stringify({type,path,tool,name:tool?bySlug(tool).name:"",vid,sid,ref,
device:w&&w<768?"mobile":(w&&w<1100?"tablet":"desktop")})}
function send(type){try{if(navigator.doNotTrack==="1"||window.doNotTrack==="1")return;
const data=payload(type);
if(navigator.sendBeacon)navigator.sendBeacon("/tools/visitor-log",new Blob([data],{type:"application/json"}));
else if(window.fetch)fetch("/tools/visitor-log",{method:"POST",headers:{"Content-Type":"application/json"},body:data,keepalive:true}).catch(()=>{});
}catch(e){}}
setInterval(()=>{if(!document.hidden)send("heartbeat")},30000);
document.addEventListener("visibilitychange",()=>{if(!document.hidden)send("heartbeat")});
return function(){const path=location.pathname||"/",now=Date.now();
if(path===lastPath&&now-lastAt<2500)return;lastPath=path;lastAt=now;send("view")};
})();
let toastTimer;
function toast(msg){const t=$("#toast");t.textContent=msg;t.classList.add("show");clearTimeout(toastTimer);toastTimer=setTimeout(()=>t.classList.remove("show"),2600)}
async function copyText(txt,label){try{await navigator.clipboard.writeText(txt);toast((label||"Copied")+" ✓")}catch(e){toast("Copy failed — select and copy manually")}}
function download(blob,name){const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download=name;document.body.appendChild(a);a.click();setTimeout(()=>{URL.revokeObjectURL(a.href);a.remove()},800)}
const fmtBytes=b=>b<1024?b+" B":b<1048576?(b/1024).toFixed(1)+" KB":(b/1048576).toFixed(2)+" MB";
const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const baseName=n=>n.replace(/\.[^.]+$/,"")||"image";

/* ---------- share row (home + every tool) ----------
   Always shares the canonical https://1qtools.com page URL with the
   tool name as title. The SEO pages ship the same row pre-filled;
   renderShareRows() only replaces the row contents on SPA navigation,
   so it never duplicates. */
const SHARE_ICONS={
 native:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="m8.6 13.5 6.8 4M15.4 6.5l-6.8 4"/></svg>',
 wa:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 11.5a8.5 8.5 0 0 1-12.4 7.5L3 21l2-5.4A8.5 8.5 0 1 1 21 11.5z"/></svg>',
 tg:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M22 2 11 13"/><path d="M22 2l-7 20-4-9-9-4 20-7z"/></svg>',
 x:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" aria-hidden="true"><path d="M4 4l16 16M20 4L4 20"/></svg>',
 fb:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M18 2h-3a5 5 0 0 0-5 5v3H7v4h3v8h4v-8h3l1-4h-4V7a1 1 0 0 1 1-1h3z"/></svg>',
 copy:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>'};
function shareRowHTML(title,url){
  const t=encodeURIComponent(title),u=encodeURIComponent(url),
        tu=encodeURIComponent(title+" "+url);
  const native=(typeof navigator!=="undefined"&&navigator.share)
    ?`<button type="button" class="share-btn share-native" data-share-native aria-label="Share">${SHARE_ICONS.native}<span>Share</span></button>`:"";
  return `<span class="share-label">Share</span>${native}`+
   `<a class="share-btn share-wa" href="https://wa.me/?text=${tu}" target="_blank" rel="noopener" aria-label="Share on WhatsApp">${SHARE_ICONS.wa}<span>WhatsApp</span></a>`+
   `<a class="share-btn share-tg" href="https://t.me/share/url?url=${u}&amp;text=${t}" target="_blank" rel="noopener" aria-label="Share on Telegram">${SHARE_ICONS.tg}<span>Telegram</span></a>`+
   `<a class="share-btn share-x" href="https://x.com/intent/post?text=${t}&amp;url=${u}" target="_blank" rel="noopener" aria-label="Share on X">${SHARE_ICONS.x}<span>X</span></a>`+
   `<a class="share-btn share-fb" href="https://www.facebook.com/sharer/sharer.php?u=${u}" target="_blank" rel="noopener" aria-label="Share on Facebook">${SHARE_ICONS.fb}<span>Facebook</span></a>`+
   `<button type="button" class="share-btn share-copy" data-share-copy aria-label="Copy link">${SHARE_ICONS.copy}<span>Copy Link</span></button>`;
}
let shareState={title:"1QTools — Free Online Tools",url:"https://1qtools.com/"};
function renderShareRows(title,url){
  if(title&&url)shareState={title,url};
  $$("[data-share-row]").forEach(r=>{r.innerHTML=shareRowHTML(shareState.title,shareState.url)});
}
document.addEventListener("click",async e=>{
  const b=e.target&&e.target.closest?e.target.closest("[data-share-native],[data-share-copy]"):null;
  if(!b)return;
  if(b.hasAttribute("data-share-native")){
    try{await navigator.share({title:shareState.title,text:shareState.title,url:shareState.url})}catch(err){/* user cancelled */}
    return;
  }
  let ok=false;
  try{await navigator.clipboard.writeText(shareState.url);ok=true}catch(err){
    try{const ta=document.createElement("textarea");ta.value=shareState.url;
      ta.style.position="fixed";ta.style.opacity="0";document.body.appendChild(ta);
      ta.select();ok=document.execCommand("copy");ta.remove()}catch(e2){ok=false}
  }
  if(ok){
    const label=b.querySelector("span"),old=label?label.textContent:"";
    b.classList.add("copied");if(label)label.textContent="Copied ✓";
    toast("Link copied ✓");
    setTimeout(()=>{b.classList.remove("copied");if(label)label.textContent=old},2200);
  }else toast("Copy failed — copy the address bar link");
});

/* ---------- home / routing ---------- */
let activeCat="all";
function cardHTML(t){return `<a class="card" href="${toolURL(t)}" data-tool="${t.id}"><span class="tool-icon" aria-hidden="true">${t.icon}</span><span class="card-main"><h3>${t.name}</h3><p>${t.desc}</p><span class="cat">${CATS[t.cat]}</span></span><span class="card-arrow" aria-hidden="true">→</span></a>`}
function renderChips(){
  $("#chips").innerHTML=[["all","All Tools"],...Object.entries(CATS)].map(([k,v])=>
    `<button class="chip${activeCat===k?" active":""}" data-cat="${k}">${v}</button>`).join("");
  $$("#chips .chip").forEach(c=>c.onclick=()=>{activeCat=c.dataset.cat;renderChips();renderGrid()});
}
function renderGrid(){
  const q=($("#search").value||"").toLowerCase().trim();
  const list=TOOLS.filter(t=>(activeCat==="all"||t.cat===activeCat)&&(!q||(t.name+" "+t.desc+" "+t.kw).toLowerCase().includes(q)));
  $("#grid").innerHTML=list.map(cardHTML).join("");
  $("#empty").hidden=list.length>0;
  bindCards($("#grid"));
}
function bindCards(root){root.querySelectorAll("[data-tool]").forEach(c=>c.onclick=e=>{e.preventDefault();navTo(toolURL(byId(c.dataset.tool)))})}
function showHome(cat){
  $("#tool-view").hidden=true;$("#home-view").hidden=false;
  if(cat&&CATS[cat])renderShareRows(CATS[cat],"https://1qtools.com/tools/category/"+cat+"/");
  else renderShareRows("1QTools — "+TOOLS.length+" Free Online Tools","https://1qtools.com/");
  if(cat&&CATS[cat]){activeCat=cat;renderChips();renderGrid()}
  $$(".topnav a,.drawer-nav a").forEach(a=>a.classList.toggle("active",a.dataset.nav===(cat||"home")));
  window.scrollTo(0,0);trackVisit();
}
function showTool(id){
  const t=byId(id);if(!t){navTo("/tools/");return}
  $("#home-view").hidden=true;$("#tool-view").hidden=false;
  $("#tool-icon").textContent=t.icon;$("#tool-title").textContent=t.name;$("#tool-desc").textContent=t.desc;
  document.title=t.name+" Online Free — 1QTools by 1QUANT";
  const md=document.querySelector('meta[name="description"]');if(md)md.content=t.desc+" Free online, no sign-up, runs in your browser — files are never uploaded.";
  const cl=document.querySelector('link[rel="canonical"]');if(cl)cl.href="https://1qtools.com"+toolURL(t);
  renderShareRows(t.name,"https://1qtools.com"+toolURL(t));
  $$(".topnav a,.drawer-nav a").forEach(a=>a.classList.toggle("active",a.dataset.nav===t.cat));
  const body=$("#tool-body");body.innerHTML="";
  (RENDER[t.id]||(()=>{body.innerHTML="<p>Coming soon.</p>"}))(body);
  const rel=TOOLS.filter(x=>x.cat===t.cat&&x.id!==t.id).slice(0,4);
  $("#related").innerHTML=rel.map(cardHTML).join("");bindCards($("#related"));
  window.scrollTo(0,0);trackVisit();
}
const initialPath=location.pathname.replace(/\/+$/,"")||"/";
function route(){
  const path=location.pathname.replace(/\/+$/,"")||"/";
  $$(".seo-content").forEach(s=>{s.hidden=path!==initialPath});
  const tm=path.match(/^\/tools\/([a-z0-9-]+)$/),cm=path.match(/^\/tools\/category\/([a-z]+)$/);
  if(tm&&bySlug(tm[1])){showTool(bySlug(tm[1]).id);return}
  if(cm&&CATS[cm[1]]){document.title=CATS[cm[1]]+" Online Free — 1QTools by 1QUANT";showHome(cm[1]);return}
  const pm=path.match(/^\/tools\/(about|privacy|terms)$/);
  if(pm){
    $("#home-view").hidden=true;$("#tool-view").hidden=true;
    renderShareRows({about:"About 1QTools",privacy:"Privacy Policy",terms:"Terms of Use"}[pm[1]],"https://1qtools.com/tools/"+pm[1]+"/");
    $$("[data-page]").forEach(a=>a.classList.toggle("active",a.dataset.page===pm[1]));
    $$(".topnav a,.drawer-nav a[data-nav]").forEach(a=>a.classList.remove("active"));
    trackVisit();return;
  }
  const h=location.hash||"";
  const m=h.match(/^#\/tool\/([\w-]+)/),c=h.match(/^#\/cat\/(\w+)/);
  if(m&&byId(m[1])){history.replaceState(null,"",toolURL(byId(m[1])));showTool(m[1]);return}
  if(c&&CATS[c[1]]){history.replaceState(null,"","/tools/category/"+c[1]+"/");showHome(c[1]);return}
  document.title="1QTools — "+TOOLS.length+" Free Online Tools by 1QUANT";
  const md=document.querySelector('meta[name="description"]');if(md)md.content=TOOLS.length+" free online tools: AI chat, image compressor, background remover, PDF tools, video and audio tools, invoice and AI resume builder, OCR and more. No sign-up, files never uploaded.";
  const cl=document.querySelector('link[rel="canonical"]');if(cl)cl.href="https://1qtools.com/";
  const q=new URLSearchParams(location.search).get("q");
  if(q){$("#search").value=q;showHome(null);renderGrid();return}
  showHome(null);
}
window.addEventListener("hashchange",route);
window.addEventListener("popstate",route);
/* Header hides on scroll; a 3-line button slides in from the left. */
const menuFab=$("#menu-fab"),sideDrawer=$("#side-drawer"),drawerOverlay=$("#drawer-overlay");
const menuButtons=$$(".menu-btn");
function setDrawer(open){
  document.body.classList.toggle("drawer-open",open);
  sideDrawer.setAttribute("aria-hidden",String(!open));
  menuButtons.forEach(b=>b.setAttribute("aria-expanded",String(open)));
  if(open){drawerOverlay.hidden=false;requestAnimationFrame(()=>drawerOverlay.classList.add("show"));$("#drawer-close").focus()}
  else{drawerOverlay.classList.remove("show");setTimeout(()=>{if(!document.body.classList.contains("drawer-open"))drawerOverlay.hidden=true},260)}
}
menuButtons.forEach(b=>b.addEventListener("click",()=>setDrawer(true)));
$("#drawer-close").addEventListener("click",()=>setDrawer(false));
drawerOverlay.addEventListener("click",()=>setDrawer(false));
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&document.body.classList.contains("drawer-open"))setDrawer(false)});
let headerTicking=false;
function updateHeader(){
  const hidden=window.scrollY>110;
  document.body.classList.toggle("header-hidden",hidden);
  menuFab.tabIndex=hidden?0:-1;
  headerTicking=false;
}
window.addEventListener("scroll",()=>{
  if(!headerTicking){headerTicking=true;requestAnimationFrame(updateHeader)}
},{passive:true});
updateHeader();
document.querySelectorAll(".topnav a,.drawer-nav a,.brand,.footer-col a,.footer-bottom a").forEach(a=>a.addEventListener("click",e=>{
  const href=a.getAttribute("href");
  if(href==="/"||href==="/tools/"||/^\/tools\/category\/[a-z]+\/$/.test(href||"")){
    e.preventDefault();setDrawer(false);navTo(href);
  }else if(href&&href.startsWith("/tools/")){
    setDrawer(false);
  }
}));
$("#search").addEventListener("input",renderGrid);
$("#back-btn").onclick=()=>navTo("/tools/");
$("#tool-count").textContent=TOOLS.length;
renderChips();renderGrid();

/* ---------- shared image helpers ---------- */
function dropHTML(label){return `<div class="drop" tabindex="0"><div class="big">🖼️</div><p><strong>${label||"Drop an image here"}</strong><br>or tap to choose from your device<br><small>JPG · PNG · WebP · GIF — processed in your browser</small></p><input type="file" accept="image/*" hidden></div>`}
function bindDrop(root,onFile,multiple){
  const drop=root.querySelector(".drop"),input=drop.querySelector("input");
  if(multiple)input.multiple=true;
  drop.onclick=()=>input.click();
  drop.onkeydown=e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();input.click()}};
  ["dragover","dragenter"].forEach(ev=>drop.addEventListener(ev,e=>{e.preventDefault();drop.classList.add("over")}));
  ["dragleave","drop"].forEach(ev=>drop.addEventListener(ev,e=>{e.preventDefault();drop.classList.remove("over")}));
  drop.addEventListener("drop",e=>{const f=[...e.dataTransfer.files].filter(x=>x.type.startsWith("image/"));if(f.length)onFile(multiple?f:f[0]);else toast("Please drop an image file")});
  input.onchange=()=>{const f=[...input.files];if(f.length)onFile(multiple?f:f[0]);input.value=""};
  return drop;
}
function loadImage(file){return new Promise((res,rej)=>{const url=URL.createObjectURL(file);const img=new Image();
  img.onload=()=>res({img,url});img.onerror=()=>rej(new Error("Could not read this image"));img.src=url})}
function canvasBlob(canvas,type,quality){return new Promise(res=>canvas.toBlob(res,type,quality))}
function drawTo(img,w,h,filter){const c=document.createElement("canvas");c.width=Math.max(1,Math.round(w));c.height=Math.max(1,Math.round(h));
  const x=c.getContext("2d");if(filter)x.filter=filter;x.drawImage(img,0,0,c.width,c.height);return c}
const EXT={"image/jpeg":"jpg","image/png":"png","image/webp":"webp"};
function formatSelect(id,val){return `<label class="f">Output format</label><select id="${id}">
  <option value="image/jpeg"${val==="image/jpeg"?" selected":""}>JPG</option>
  <option value="image/png"${val==="image/png"?" selected":""}>PNG</option>
  <option value="image/webp"${val==="image/webp"?" selected":""}>WebP</option></select>`}

/* ---------- image tools ---------- */
const RENDER={};
function imageTool(body,controlsHTML,setup){
  body.innerHTML=dropHTML()+`<div class="work" hidden></div>`;
  bindDrop(body,async file=>{
    try{const {img,url}=await loadImage(file);
      const work=body.querySelector(".work");work.hidden=false;
      work.innerHTML=`<img class="preview" src="${url}" alt="Preview" style="max-height:420px">
        <div class="kv"><div><b>${img.naturalWidth}×${img.naturalHeight}</b><span>Dimensions (px)</span></div>
        <div><b>${fmtBytes(file.size)}</b><span>Original size</span></div>
        <div><b>${esc((file.type.split("/")[1]||"image").toUpperCase())}</b><span>Format</span></div></div>${controlsHTML}`;
      setup(work,img,file);
      work.scrollIntoView({behavior:"smooth",block:"nearest"});
    }catch(e){toast(e.message)}
  });
}
RENDER.compress=body=>imageTool(body,`
  <label class="f">Quality: <b id="qv">75</b>%</label>
  <input type="range" id="q" min="5" max="100" value="75">
  ${formatSelect("fmt","image/jpeg")}
  <div class="result" id="out">Move the slider to preview the new size.</div>
  <div class="btnrow"><button class="btn gold" id="dl">⬇ Download Compressed Image</button></div>`,
  (w,img,file)=>{
    let blob=null;const q=w.querySelector("#q"),fmt=w.querySelector("#fmt"),out=w.querySelector("#out");
    async function run(){w.querySelector("#qv").textContent=q.value;
      blob=await canvasBlob(drawTo(img,img.naturalWidth,img.naturalHeight),fmt.value,q.value/100);
      const pct=file.size?Math.round((1-blob.size/file.size)*100):0;
      out.innerHTML=`New size: <span class="big-num">${fmtBytes(blob.size)}</span> &nbsp;(${pct>=0?pct+"% smaller":Math.abs(pct)+"% larger than original"})`;}
    q.oninput=run;fmt.onchange=run;run();
    w.querySelector("#dl").onclick=()=>{if(blob){download(blob,baseName(file.name)+"-compressed."+EXT[fmt.value]);toast("Downloaded ✓")}};
  });
RENDER.resize=body=>imageTool(body,`
  <div class="row"><div><label class="f">Width (px)</label><input type="number" id="rw" min="1"></div>
  <div><label class="f">Height (px)</label><input type="number" id="rh" min="1"></div></div>
  <div class="checks"><label><input type="checkbox" id="lock" checked> Keep aspect ratio</label></div>
  <label class="f">Quick scale</label>
  <div class="row">${[25,50,75,150,200].map(p=>`<button class="btn ghost" data-p="${p}">${p}%</button>`).join("")}</div>
  ${formatSelect("fmt","image/png")}
  <div class="btnrow"><button class="btn gold" id="dl">⬇ Download Resized Image</button></div>`,
  (w,img,file)=>{
    const rw=w.querySelector("#rw"),rh=w.querySelector("#rh"),lock=w.querySelector("#lock"),ratio=img.naturalWidth/img.naturalHeight;
    rw.value=img.naturalWidth;rh.value=img.naturalHeight;
    rw.oninput=()=>{if(lock.checked&&rw.value)rh.value=Math.round(rw.value/ratio)};
    rh.oninput=()=>{if(lock.checked&&rh.value)rw.value=Math.round(rh.value*ratio)};
    w.querySelectorAll("[data-p]").forEach(b=>b.onclick=()=>{rw.value=Math.round(img.naturalWidth*b.dataset.p/100);rh.value=Math.round(img.naturalHeight*b.dataset.p/100);toast(b.dataset.p+"% size set")});
    w.querySelector("#dl").onclick=async()=>{
      const W=+rw.value,H=+rh.value;if(!W||!H||W>20000||H>20000)return toast("Enter a valid size");
      const fmt=w.querySelector("#fmt").value;
      download(await canvasBlob(drawTo(img,W,H),fmt,.92),baseName(file.name)+`-${W}x${H}.`+EXT[fmt]);toast("Downloaded ✓")};
  });
RENDER.convert=body=>imageTool(body,`
  ${formatSelect("fmt","image/png")}
  <label class="f">Quality (JPG / WebP): <b id="qv">92</b>%</label>
  <input type="range" id="q" min="10" max="100" value="92">
  <div class="btnrow"><button class="btn gold" id="dl">⬇ Download Converted Image</button></div>`,
  (w,img,file)=>{
    const q=w.querySelector("#q");q.oninput=()=>w.querySelector("#qv").textContent=q.value;
    w.querySelector("#dl").onclick=async()=>{const fmt=w.querySelector("#fmt").value;
      download(await canvasBlob(drawTo(img,img.naturalWidth,img.naturalHeight),fmt,q.value/100),baseName(file.name)+"."+EXT[fmt]);toast("Downloaded ✓")};
  });
RENDER.crop=body=>{
  body.innerHTML=dropHTML("Drop an image to crop")+`<div class="work" hidden></div>`;
  bindDrop(body,async file=>{
    const {img,url}=await loadImage(file);const work=body.querySelector(".work");work.hidden=false;
    work.innerHTML=`
      <label class="f">Aspect ratio</label>
      <div class="row">${[["Free",0],["1:1",1],["4:3",4/3],["3:4",3/4],["16:9",16/9],["9:16",9/16]].map(([n,r],i)=>`<button class="btn ghost" data-r="${r}">${n}</button>`).join("")}</div>
      <div class="cropwrap"><img src="${url}" alt="Crop preview"><div class="cropbox"></div></div>
      <p style="color:var(--muted);text-align:center">Drag the gold box to move · drag its bottom-right corner area to resize</p>
      ${formatSelect("fmt","image/png")}
      <div class="btnrow"><button class="btn gold" id="dl">⬇ Download Cropped Image</button></div>`;
    const wrap=work.querySelector(".cropwrap"),im=wrap.querySelector("img"),box=work.querySelector(".cropbox");
    let ratio=0,sel={x:.15,y:.15,w:.7,h:.7};
    function paint(){const W=im.clientWidth,H=im.clientHeight;
      box.style.left=sel.x*W+"px";box.style.top=sel.y*H+"px";box.style.width=sel.w*W+"px";box.style.height=sel.h*H+"px"}
    function applyRatio(){if(!ratio)return;const W=im.clientWidth,H=im.clientHeight;
      sel.h=sel.w*W/(ratio*H);if(sel.y+sel.h>1){sel.h=1-sel.y;sel.w=sel.h*ratio*H/W}paint()}
    im.onload=paint;if(im.complete)paint();window.addEventListener("resize",paint);
    work.querySelectorAll("[data-r]").forEach(b=>b.onclick=()=>{ratio=+b.dataset.r;applyRatio();toast(b.textContent+" ratio")});
    let drag=null;
    box.addEventListener("pointerdown",e=>{e.preventDefault();box.setPointerCapture(e.pointerId);
      const r=box.getBoundingClientRect();
      drag={mode:(e.clientX>r.right-34&&e.clientY>r.bottom-34)?"resize":"move",sx:e.clientX,sy:e.clientY,sel:{...sel}}});
    box.addEventListener("pointermove",e=>{if(!drag)return;const W=im.clientWidth,H=im.clientHeight;
      const dx=(e.clientX-drag.sx)/W,dy=(e.clientY-drag.sy)/H;
      if(drag.mode==="move"){sel.x=Math.min(Math.max(0,drag.sel.x+dx),1-sel.w);sel.y=Math.min(Math.max(0,drag.sel.y+dy),1-sel.h)}
      else{sel.w=Math.min(Math.max(.05,drag.sel.w+dx),1-sel.x);sel.h=Math.min(Math.max(.05,drag.sel.h+dy),1-sel.y);
        if(ratio){sel.h=sel.w*W/(ratio*H);if(sel.y+sel.h>1){sel.h=1-sel.y;sel.w=sel.h*ratio*H/W}}}
      paint()});
    box.addEventListener("pointerup",()=>drag=null);
    work.querySelector("#dl").onclick=async()=>{
      const sx=sel.x*img.naturalWidth,sy=sel.y*img.naturalHeight,sw=sel.w*img.naturalWidth,sh=sel.h*img.naturalHeight;
      const c=document.createElement("canvas");c.width=Math.round(sw);c.height=Math.round(sh);
      c.getContext("2d").drawImage(img,sx,sy,sw,sh,0,0,c.width,c.height);
      const fmt=work.querySelector("#fmt").value;
      download(await canvasBlob(c,fmt,.92),baseName(file.name)+"-cropped."+EXT[fmt]);toast("Downloaded ✓")};
  });
};
RENDER.rotate=body=>imageTool(body,`
  <div class="row">
    <button class="btn ghost" data-a="left">↺ Rotate Left</button>
    <button class="btn ghost" data-a="right">↻ Rotate Right</button>
    <button class="btn ghost" data-a="fh">⇋ Flip Horizontal</button>
    <button class="btn ghost" data-a="fv">⇵ Flip Vertical</button>
  </div>
  ${formatSelect("fmt","image/png")}
  <div class="btnrow"><button class="btn gold" id="dl">⬇ Download Image</button></div>`,
  (w,img,file)=>{
    let deg=0,fh=1,fv=1;const prev=w.querySelector(".preview");
    function paint(){prev.style.transform=`rotate(${deg}deg) scale(${fh},${fv})`}
    w.querySelectorAll("[data-a]").forEach(b=>b.onclick=()=>{
      if(b.dataset.a==="left")deg=(deg+270)%360;if(b.dataset.a==="right")deg=(deg+90)%360;
      if(b.dataset.a==="fh")fh*=-1;if(b.dataset.a==="fv")fv*=-1;paint()});
    w.querySelector("#dl").onclick=async()=>{
      const swap=deg%180!==0,c=document.createElement("canvas");
      c.width=swap?img.naturalHeight:img.naturalWidth;c.height=swap?img.naturalWidth:img.naturalHeight;
      const x=c.getContext("2d");x.translate(c.width/2,c.height/2);x.rotate(deg*Math.PI/180);x.scale(fh,fv);
      x.drawImage(img,-img.naturalWidth/2,-img.naturalHeight/2);
      const fmt=w.querySelector("#fmt").value;
      download(await canvasBlob(c,fmt,.92),baseName(file.name)+"-rotated."+EXT[fmt]);toast("Downloaded ✓")};
  });
RENDER.effects=body=>imageTool(body,`
  ${[["brightness","Brightness",30,200,100,"%"],["contrast","Contrast",30,200,100,"%"],["saturate","Saturation",0,300,100,"%"],
     ["grayscale","Grayscale",0,100,0,"%"],["sepia","Sepia",0,100,0,"%"],["invert","Invert",0,100,0,"%"],
     ["hue-rotate","Hue Rotate",0,360,0,"deg"],["blur","Blur",0,20,0,"px"]]
    .map(([k,n,min,max,v,u])=>`<label class="f">${n}: <b id="v-${k}">${v}</b>${u==="deg"?"°":u}</label>
      <input type="range" id="e-${k}" min="${min}" max="${max}" value="${v}" data-k="${k}" data-u="${u}">`).join("")}
  <div class="btnrow"><button class="btn ghost" id="reset">Reset Effects</button>
  <button class="btn gold" id="dl">⬇ Download Edited Image</button></div>`,
  (w,img,file)=>{
    const prev=w.querySelector(".preview"),sliders=[...w.querySelectorAll("input[type=range]")];
    const filterStr=()=>sliders.map(s=>`${s.dataset.k}(${s.value}${s.dataset.u})`).join(" ");
    sliders.forEach(s=>s.oninput=()=>{w.querySelector("#v-"+s.dataset.k).textContent=s.value;prev.style.filter=filterStr()});
    w.querySelector("#reset").onclick=()=>{sliders.forEach(s=>{s.value=s.defaultValue;s.dispatchEvent(new Event("input"))});toast("Effects reset")};
    w.querySelector("#dl").onclick=async()=>{
      download(await canvasBlob(drawTo(img,img.naturalWidth,img.naturalHeight,filterStr()),"image/png"),baseName(file.name)+"-edited.png");
      toast("Downloaded ✓")};
  });

function buildPDF(pages){ /* pages: [{jpeg:Uint8Array,w,h}] A4 portrait fit */
  const enc=new TextEncoder();let out=[],offsets=[],pos=0;
  const push=b=>{out.push(b);pos+=b.length};
  const str=s=>push(enc.encode(s));
  str("%PDF-1.4\n");
  const n=pages.length,objs=[];
  objs[1]="<< /Type /Catalog /Pages 2 0 R >>";
  objs[2]=`<< /Type /Pages /Kids [${pages.map((_,i)=>`${3+i*3} 0 R`).join(" ")}] /Count ${n} >>`;
  pages.forEach((p,i)=>{
    const pageObj=3+i*3,imgObj=4+i*3,contObj=5+i*3;
    const scale=Math.min(555/p.w,802/p.h),dw=(p.w*scale).toFixed(2),dh=(p.h*scale).toFixed(2);
    const x=((595-dw)/2).toFixed(2),y=((842-dh)/2).toFixed(2);
    objs[pageObj]=`<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /XObject << /Im${i} ${imgObj} 0 R >> >> /Contents ${contObj} 0 R >>`;
    objs[imgObj]={dict:`<< /Type /XObject /Subtype /Image /Width ${p.w} /Height ${p.h} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ${p.jpeg.length} >>`,stream:p.jpeg};
    const content=`q ${dw} 0 0 ${dh} ${x} ${y} cm /Im${i} Do Q`;
    objs[contObj]={dict:`<< /Length ${content.length} >>`,stream:enc.encode(content)};
  });
  for(let i=1;i<objs.length;i++){if(!objs[i])continue;offsets[i]=pos;str(`${i} 0 obj\n`);
    if(typeof objs[i]==="string")str(objs[i]+"\n");
    else{str(objs[i].dict+"\nstream\n");push(objs[i].stream);str("\nendstream\n")}
    str("endobj\n")}
  const xref=pos;str(`xref\n0 ${objs.length}\n0000000000 65535 f \n`);
  for(let i=1;i<objs.length;i++)str(String(offsets[i]||0).padStart(10,"0")+" 00000 n \n");
  str(`trailer\n<< /Size ${objs.length} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF`);
  return new Blob(out,{type:"application/pdf"});
}
RENDER.img2pdf=body=>{
  body.innerHTML=dropHTML("Drop images to make a PDF")+`<div class="work" hidden>
    <div class="filelist" id="list"></div>
    <div class="btnrow"><button class="btn ghost" id="clear">Clear All</button>
    <button class="btn gold" id="dl">⬇ Download PDF</button></div></div>`;
  let files=[];
  const work=body.querySelector(".work"),list=body.querySelector("#list");
  function paint(){work.hidden=!files.length;
    list.innerHTML=files.map((f,i)=>`<div><b>${i+1}. ${esc(f.name)}</b><span>${fmtBytes(f.size)}</span></div>`).join("")}
  bindDrop(body,f=>{files=files.concat(f);paint();toast(files.length+" image(s) ready")},true);
  body.querySelector("#clear").onclick=()=>{files=[];paint()};
  body.querySelector("#dl").onclick=async()=>{
    if(!files.length)return toast("Add at least one image");
    toast("Building PDF…");
    const pages=[];
    for(const f of files){const {img}=await loadImage(f);
      const c=drawTo(img,img.naturalWidth,img.naturalHeight);
      const x=c.getContext("2d");x.globalCompositeOperation="destination-over";x.fillStyle="#fff";x.fillRect(0,0,c.width,c.height);
      const blob=await canvasBlob(c,"image/jpeg",.9);
      pages.push({jpeg:new Uint8Array(await blob.arrayBuffer()),w:c.width,h:c.height})}
    download(buildPDF(pages),"quanttools-images.pdf");toast("PDF downloaded ✓")};
};
RENDER.favicon=body=>imageTool(body,`
  <p style="color:var(--muted);margin-top:16px">Square images work best. Download each size, then add to your site:
  <code>&lt;link rel="icon" href="favicon-32.png"&gt;</code></p>
  <div class="btnrow">${[16,32,48,180,512].map(s=>`<button class="btn ghost" data-s="${s}">⬇ ${s}×${s} PNG</button>`).join("")}</div>`,
  (w,img)=>{
    w.querySelectorAll("[data-s]").forEach(b=>b.onclick=async()=>{
      const s=+b.dataset.s,c=document.createElement("canvas");c.width=s;c.height=s;
      const side=Math.min(img.naturalWidth,img.naturalHeight);
      c.getContext("2d").drawImage(img,(img.naturalWidth-side)/2,(img.naturalHeight-side)/2,side,side,0,0,s,s);
      download(await canvasBlob(c,"image/png"),`favicon-${s}.png`);toast(s+"×"+s+" downloaded ✓")});
  });
RENDER.palette=body=>imageTool(body,`
  <div class="btnrow"><button class="btn" id="go">Extract Colors</button></div>
  <div class="swatches" id="sw"></div>`,
  (w,img)=>{
    w.querySelector("#go").onclick=()=>{
      const S=120,c=drawTo(img,S,Math.max(1,Math.round(S*img.naturalHeight/img.naturalWidth)));
      const d=c.getContext("2d").getImageData(0,0,c.width,c.height).data,buckets={};
      for(let i=0;i<d.length;i+=16){if(d[i+3]<128)continue;
        const r=d[i]&0xf0,g=d[i+1]&0xf0,b=d[i+2]&0xf0,k=r+","+g+","+b;
        buckets[k]=(buckets[k]||0)+1}
      const top=Object.entries(buckets).sort((a,b)=>b[1]-a[1]).slice(0,12);
      const hex=([r,g,b])=>"#"+[r,g,b].map(v=>v.toString(16).padStart(2,"0")).join("").toUpperCase();
      w.querySelector("#sw").innerHTML=top.map(([k])=>{const h=hex(k.split(",").map(Number));
        return `<button class="swatch" data-h="${h}"><i style="background:${h}"></i><span>${h}</span></button>`}).join("");
      w.querySelectorAll(".swatch").forEach(s=>s.onclick=()=>copyText(s.dataset.h,s.dataset.h+" copied"));
      toast("Tap a color to copy its HEX code")};
  });
RENDER.imginfo=body=>imageTool(body,`
  <div class="result" id="info"></div>
  <p style="color:var(--muted);margin-top:14px">Downloading the clean copy re-creates the image from its pixels,
  which removes EXIF data such as camera model, date and GPS location.</p>
  <div class="btnrow"><button class="btn gold" id="dl">⬇ Download Clean Copy (No Metadata)</button></div>`,
  (w,img,file)=>{
    const mp=(img.naturalWidth*img.naturalHeight/1e6).toFixed(2);
    w.querySelector("#info").innerHTML=
      `<b>${esc(file.name)}</b><br>Dimensions: ${img.naturalWidth} × ${img.naturalHeight} px (${mp} megapixels)<br>
       File size: ${fmtBytes(file.size)}<br>Type: ${esc(file.type||"unknown")}<br>
       Aspect ratio: ${(img.naturalWidth/img.naturalHeight).toFixed(3)} : 1<br>
       Last modified: ${new Date(file.lastModified).toLocaleString()}`;
    w.querySelector("#dl").onclick=async()=>{
      const fmt=file.type==="image/jpeg"?"image/jpeg":"image/png";
      download(await canvasBlob(drawTo(img,img.naturalWidth,img.naturalHeight),fmt,.95),baseName(file.name)+"-clean."+EXT[fmt]);
      toast("Clean copy downloaded ✓")};
  });

/* ---------- text tools ---------- */
function textTool(body,extraHTML,setup,placeholder){
  body.innerHTML=`<label class="f">Your text</label>
    <textarea id="inp" placeholder="${placeholder||"Type or paste your text here…"}"></textarea>${extraHTML||""}`;
  setup(body,body.querySelector("#inp"));
}
RENDER.wordcount=body=>textTool(body,`<div class="kv" id="stats"></div>`,(w,inp)=>{
  const stats=w.querySelector("#stats");
  function run(){const t=inp.value;
    const words=(t.match(/\S+/g)||[]).length,chars=t.length,noSpace=t.replace(/\s/g,"").length;
    const sentences=(t.match(/[^.!?]+[.!?]+/g)||[]).length,paras=t.split(/\n\s*\n/).filter(s=>s.trim()).length;
    const lines=t?t.split("\n").length:0,read=Math.max(0,Math.ceil(words/200));
    stats.innerHTML=[[words,"Words"],[chars,"Characters"],[noSpace,"Without spaces"],[sentences,"Sentences"],
      [paras,"Paragraphs"],[lines,"Lines"],[read+" min","Reading time"]]
      .map(([v,n])=>`<div><b>${v}</b><span>${n}</span></div>`).join("")}
  inp.oninput=run;run();
});
RENDER.case=body=>textTool(body,`
  <label class="f">Convert to</label>
  <div class="row" style="flex-wrap:wrap">${["UPPERCASE","lowercase","Title Case","Sentence case","camelCase","PascalCase","snake_case","kebab-case","aLtErNaTiNg"].map(n=>`<button class="btn ghost" data-c="${n}">${n}</button>`).join("")}</div>
  <label class="f">Result</label><textarea id="out" readonly></textarea>
  <div class="btnrow"><button class="btn" id="copy">Copy Result</button></div>`,(w,inp)=>{
  const out=w.querySelector("#out");
  const words=t=>t.toLowerCase().replace(/[^a-z0-9]+/gi," ").trim().split(/\s+/).filter(Boolean);
  const fn={
    "UPPERCASE":t=>t.toUpperCase(),"lowercase":t=>t.toLowerCase(),
    "Title Case":t=>t.toLowerCase().replace(/\b\w/g,c=>c.toUpperCase()),
    "Sentence case":t=>t.toLowerCase().replace(/(^\s*\w|[.!?]\s*\w)/g,c=>c.toUpperCase()),
    "camelCase":t=>words(t).map((x,i)=>i?x[0].toUpperCase()+x.slice(1):x).join(""),
    "PascalCase":t=>words(t).map(x=>x[0].toUpperCase()+x.slice(1)).join(""),
    "snake_case":t=>words(t).join("_"),"kebab-case":t=>words(t).join("-"),
    "aLtErNaTiNg":t=>[...t].map((c,i)=>i%2?c.toUpperCase():c.toLowerCase()).join("")};
  w.querySelectorAll("[data-c]").forEach(b=>b.onclick=()=>{out.value=fn[b.dataset.c](inp.value);toast(b.dataset.c+" applied")});
  inp.oninput=()=>{if(out.value)out.value=fn["Title Case"](inp.value)};
  w.querySelector("#copy").onclick=()=>copyText(out.value);
});
RENDER.slug=body=>textTool(body,`
  <label class="f">Your slug</label><input type="text" id="out" readonly>
  <div class="btnrow"><button class="btn" id="copy">Copy Slug</button></div>`,(w,inp)=>{
  const out=w.querySelector("#out");
  inp.oninput=()=>{out.value=inp.value.toLowerCase().normalize("NFKD").replace(/[\u0300-\u036f]/g,"")
    .replace(/[^a-z0-9]+/g,"-").replace(/^-+|-+$/g,"")};
  w.querySelector("#copy").onclick=()=>copyText(out.value,"Slug copied");
},"Type a title, e.g. Best Hotels in Kashmir 2026");
RENDER.lines=body=>textTool(body,`
  <div class="checks"><label><input type="checkbox" id="trim" checked> Trim spaces</label>
  <label><input type="checkbox" id="empty" checked> Remove empty lines</label>
  <label><input type="checkbox" id="sort"> Sort A–Z</label>
  <label><input type="checkbox" id="casei"> Ignore case for duplicates</label></div>
  <label class="f">Result</label><textarea id="out" readonly></textarea>
  <div class="result" id="info"></div>
  <div class="btnrow"><button class="btn" id="copy">Copy Result</button></div>`,(w,inp)=>{
  const out=w.querySelector("#out"),info=w.querySelector("#info");
  function run(){let lines=inp.value.split("\n");const before=lines.length;
    if(w.querySelector("#trim").checked)lines=lines.map(l=>l.trim());
    if(w.querySelector("#empty").checked)lines=lines.filter(l=>l!=="");
    const seen=new Set(),ci=w.querySelector("#casei").checked;
    lines=lines.filter(l=>{const k=ci?l.toLowerCase():l;if(seen.has(k))return false;seen.add(k);return true});
    if(w.querySelector("#sort").checked)lines.sort((a,b)=>a.localeCompare(b));
    out.value=lines.join("\n");
    info.innerHTML=`<b>${before}</b> lines in → <b>${lines.length}</b> lines out (${before-lines.length} removed)`}
  inp.oninput=run;w.querySelectorAll("input[type=checkbox]").forEach(c=>c.onchange=run);run();
  w.querySelector("#copy").onclick=()=>copyText(out.value);
},"Paste your list, one item per line…");
RENDER.findreplace=body=>textTool(body,`
  <div class="row"><div><label class="f">Find</label><input type="text" id="find"></div>
  <div><label class="f">Replace with</label><input type="text" id="rep"></div></div>
  <div class="checks"><label><input type="checkbox" id="cs"> Case sensitive</label></div>
  <label class="f">Result</label><textarea id="out" readonly></textarea>
  <div class="result" id="info"></div>
  <div class="btnrow"><button class="btn" id="copy">Copy Result</button></div>`,(w,inp)=>{
  const out=w.querySelector("#out"),info=w.querySelector("#info");
  function run(){const f=w.querySelector("#find").value,r=w.querySelector("#rep").value;
    if(!f){out.value=inp.value;info.textContent="Type what to find.";return}
    const flags=w.querySelector("#cs").checked?"g":"gi";
    const re=new RegExp(f.replace(/[.*+?^${}()|[\]\\]/g,"\\$&"),flags);
    const count=(inp.value.match(re)||[]).length;
    out.value=inp.value.replace(re,r);
    info.innerHTML=`<b>${count}</b> replacement(s) made.`}
  [inp,w.querySelector("#find"),w.querySelector("#rep")].forEach(el=>el.oninput=run);
  w.querySelector("#cs").onchange=run;run();
  w.querySelector("#copy").onclick=()=>copyText(out.value);
});
RENDER.lorem=body=>{
  body.innerHTML=`<div class="row"><div><label class="f">How many</label><input type="number" id="n" value="3" min="1" max="100"></div>
    <div><label class="f">Type</label><select id="type"><option value="p">Paragraphs</option>
    <option value="s">Sentences</option><option value="w">Words</option></select></div></div>
    <div class="btnrow"><button class="btn" id="go">Generate</button><button class="btn ghost" id="copy">Copy</button></div>
    <label class="f">Result</label><textarea id="out" readonly style="min-height:220px"></textarea>`;
  const WORDS="lorem ipsum dolor sit amet consectetur adipiscing elit sed do eiusmod tempor incididunt ut labore et dolore magna aliqua enim ad minim veniam quis nostrud exercitation ullamco laboris nisi aliquip ex ea commodo consequat duis aute irure in reprehenderit voluptate velit esse cillum fugiat nulla pariatur".split(" ");
  const rnd=n=>Math.floor(Math.random()*n);
  const sentence=()=>{const len=6+rnd(10),s=Array.from({length:len},()=>WORDS[rnd(WORDS.length)]).join(" ");
    return s[0].toUpperCase()+s.slice(1)+"."};
  const para=()=>Array.from({length:3+rnd(4)},sentence).join(" ");
  const out=body.querySelector("#out");
  function gen(){const n=Math.min(100,Math.max(1,+body.querySelector("#n").value||1)),t=body.querySelector("#type").value;
    out.value=t==="p"?Array.from({length:n},para).join("\n\n")
      :t==="s"?Array.from({length:n},sentence).join(" ")
      :Array.from({length:n},()=>WORDS[rnd(WORDS.length)]).join(" ")}
  body.querySelector("#go").onclick=gen;gen();
  body.querySelector("#copy").onclick=()=>copyText(out.value);
};
RENDER.password=body=>{
  body.innerHTML=`<label class="f">Length: <b id="lv">16</b></label>
    <input type="range" id="len" min="6" max="64" value="16">
    <div class="checks">
      <label><input type="checkbox" id="lower" checked> a–z</label>
      <label><input type="checkbox" id="upper" checked> A–Z</label>
      <label><input type="checkbox" id="digits" checked> 0–9</label>
      <label><input type="checkbox" id="symbols" checked> Symbols !@#$</label>
    </div>
    <label class="f">Your password</label><input type="text" id="out" readonly style="font-family:monospace;font-size:19px">
    <div class="result" id="strength"></div>
    <div class="btnrow"><button class="btn" id="go">↻ Generate New</button>
    <button class="btn gold" id="copy">Copy Password</button></div>`;
  const out=body.querySelector("#out"),len=body.querySelector("#len");
  function gen(){body.querySelector("#lv").textContent=len.value;
    let pool="";
    if(body.querySelector("#lower").checked)pool+="abcdefghijklmnopqrstuvwxyz";
    if(body.querySelector("#upper").checked)pool+="ABCDEFGHIJKLMNOPQRSTUVWXYZ";
    if(body.querySelector("#digits").checked)pool+="0123456789";
    if(body.querySelector("#symbols").checked)pool+="!@#$%^&*()-_=+[]{}<>?";
    if(!pool){out.value="";body.querySelector("#strength").textContent="Select at least one character type.";return}
    const buf=new Uint32Array(+len.value);crypto.getRandomValues(buf);
    out.value=[...buf].map(n=>pool[n%pool.length]).join("");
    const bits=Math.round(len.value*Math.log2(pool.length));
    body.querySelector("#strength").innerHTML=`Strength: <b>${bits<50?"Weak":bits<80?"Good":bits<110?"Strong":"Very strong"}</b> (${bits} bits of entropy) · generated on your device, never sent anywhere.`}
  len.oninput=gen;body.querySelectorAll("input[type=checkbox]").forEach(c=>c.onchange=gen);
  body.querySelector("#go").onclick=gen;gen();
  body.querySelector("#copy").onclick=()=>copyText(out.value,"Password copied");
};
RENDER.uuid=body=>{
  body.innerHTML=`<label class="f">How many UUIDs</label><input type="number" id="n" value="5" min="1" max="500">
    <div class="btnrow"><button class="btn" id="go">Generate</button><button class="btn ghost" id="copy">Copy All</button></div>
    <label class="f">Result</label><textarea id="out" readonly style="font-family:monospace"></textarea>`;
  const out=body.querySelector("#out");
  function gen(){const n=Math.min(500,Math.max(1,+body.querySelector("#n").value||1));
    out.value=Array.from({length:n},()=>crypto.randomUUID()).join("\n")}
  body.querySelector("#go").onclick=gen;gen();
  body.querySelector("#copy").onclick=()=>copyText(out.value,"UUIDs copied");
};

/* ---------- developer tools ---------- */
RENDER.qr=body=>{
  body.innerHTML=`<label class="f">Text or link</label>
    <textarea id="inp" style="min-height:90px" placeholder="https://example.com — or any text, phone number, UPI ID…"></textarea>
    <div class="row"><div><label class="f">Size</label><select id="size">
      <option value="256">256 × 256</option><option value="384" selected>384 × 384</option>
      <option value="512">512 × 512</option><option value="1024">1024 × 1024</option></select></div>
    <div><label class="f">Color</label><input type="color" id="color" value="#111827"></div></div>
    <div class="btnrow"><button class="btn" id="go">Generate QR Code</button>
    <button class="btn gold" id="dl" disabled>⬇ Download PNG</button></div>
    <div id="qrwrap"></div>`;
  const wrap=body.querySelector("#qrwrap"),dl=body.querySelector("#dl");
  function gen(){const t=body.querySelector("#inp").value.trim();
    if(!t)return toast("Type a link or text first");
    const size=+body.querySelector("#size").value;
    wrap.innerHTML=`<div class="qrbox"><div id="qr"></div></div>`;
    try{new QRCode(wrap.querySelector("#qr"),{text:t,width:size,height:size,
      colorDark:body.querySelector("#color").value,colorLight:"#ffffff",correctLevel:QRCode.CorrectLevel.M});
      dl.disabled=false;toast("QR code ready ✓")}
    catch(e){wrap.innerHTML="";dl.disabled=true;toast("Text is too long for one QR code")}}
  body.querySelector("#go").onclick=gen;
  dl.onclick=()=>{const img=wrap.querySelector("img"),canvas=wrap.querySelector("canvas");
    const src=canvas?canvas.toDataURL("image/png"):(img&&img.src);
    if(!src)return toast("Generate the QR code first");
    fetch(src).then(r=>r.blob()).then(b=>{download(b,"quanttools-qr.png");toast("Downloaded ✓")})};
};
RENDER.json=body=>textTool(body,`
  <div class="btnrow"><button class="btn" id="fmt">Format / Beautify</button>
  <button class="btn ghost" id="min">Minify</button><button class="btn ghost" id="copy">Copy Result</button></div>
  <label class="f">Result</label><textarea id="out" readonly style="font-family:monospace"></textarea>
  <div class="result" id="info"></div>`,(w,inp)=>{
  const out=w.querySelector("#out"),info=w.querySelector("#info");
  function run(minify){try{const obj=JSON.parse(inp.value);
      out.value=minify?JSON.stringify(obj):JSON.stringify(obj,null,2);
      info.innerHTML=`✅ Valid JSON · ${fmtBytes(new Blob([out.value]).size)}`}
    catch(e){out.value="";info.innerHTML=`❌ Invalid JSON — ${esc(e.message)}`}}
  w.querySelector("#fmt").onclick=()=>run(false);
  w.querySelector("#min").onclick=()=>run(true);
  w.querySelector("#copy").onclick=()=>copyText(out.value);
},'Paste JSON, e.g. {"name":"1QTools","free":true}');
function codecTool(body,encode,decode,label){
  textTool(body,`
    <div class="btnrow"><button class="btn" id="enc">Encode</button>
    <button class="btn ghost" id="dec">Decode</button><button class="btn ghost" id="copy">Copy Result</button></div>
    <label class="f">Result</label><textarea id="out" readonly style="font-family:monospace;word-break:break-all"></textarea>`,
  (w,inp)=>{const out=w.querySelector("#out");
    w.querySelector("#enc").onclick=()=>{try{out.value=encode(inp.value);toast("Encoded ✓")}catch(e){toast("Could not encode this text")}};
    w.querySelector("#dec").onclick=()=>{try{out.value=decode(inp.value.trim());toast("Decoded ✓")}catch(e){toast("Invalid "+label+" input")}};
    w.querySelector("#copy").onclick=()=>copyText(out.value);});
}
RENDER.base64=body=>codecTool(body,
  t=>btoa(String.fromCharCode(...new TextEncoder().encode(t))),
  t=>new TextDecoder().decode(Uint8Array.from(atob(t),c=>c.charCodeAt(0))),"Base64");
RENDER.urlcodec=body=>codecTool(body,t=>encodeURIComponent(t),t=>decodeURIComponent(t),"URL");
RENDER.hash=body=>textTool(body,`
  <div class="btnrow"><button class="btn" id="go">Generate Hashes</button></div>
  <div class="result" id="out" style="font-family:monospace;font-size:14px">Your hashes will appear here.</div>`,
  (w,inp)=>{
    w.querySelector("#go").onclick=async()=>{
      if(!inp.value)return toast("Type some text first");
      const data=new TextEncoder().encode(inp.value);let html="";
      for(const algo of ["SHA-1","SHA-256","SHA-384","SHA-512"]){
        const buf=await crypto.subtle.digest(algo,data);
        const hex=[...new Uint8Array(buf)].map(b=>b.toString(16).padStart(2,"0")).join("");
        html+=`<div style="margin-bottom:12px"><b style="color:#c4b5fd">${algo}</b><br>${hex}
          <button class="btn ghost" data-h="${hex}" style="padding:5px 13px;min-height:36px;margin-left:8px">Copy</button></div>`}
      const out=w.querySelector("#out");out.innerHTML=html;
      out.querySelectorAll("[data-h]").forEach(b=>b.onclick=()=>copyText(b.dataset.h,"Hash copied"))};
  },"Type text to hash…");
RENDER.color=body=>{
  body.innerHTML=`<div class="row"><div><label class="f">Pick a color</label><input type="color" id="pick" value="#7c3aed"></div>
    <div><label class="f">Or type HEX</label><input type="text" id="hex" value="#7C3AED"></div></div>
    <div id="sw" style="height:110px;border-radius:16px;margin-top:18px;border:1px solid var(--border)"></div>
    <div class="kv" id="vals"></div>
    <p style="color:var(--muted);margin-top:12px">Tap any value to copy it.</p>`;
  const pick=body.querySelector("#pick"),hexIn=body.querySelector("#hex");
  function paint(hex){
    const m=hex.replace("#","").match(/^([0-9a-f]{6})$/i);if(!m)return;
    const n=parseInt(m[1],16),r=n>>16&255,g=n>>8&255,b=n&255;
    const mx=Math.max(r,g,b)/255,mn=Math.min(r,g,b)/255,d=mx-mn;let h=0;
    if(d){if(mx===r/255)h=((g-b)/255/d)%6;else if(mx===g/255)h=(b-r)/255/d+2;else h=(r-g)/255/d+4;h=Math.round(h*60);if(h<0)h+=360}
    const l=(mx+mn)/2,s=d?d/(1-Math.abs(2*l-1)):0;
    const vals=[["#"+m[1].toUpperCase(),"HEX"],[`rgb(${r}, ${g}, ${b})`,"RGB"],
      [`hsl(${h}, ${Math.round(s*100)}%, ${Math.round(l*100)}%)`,"HSL"],
      [`rgba(${r}, ${g}, ${b}, 1)`,"RGBA"]];
    body.querySelector("#sw").style.background="#"+m[1];
    body.querySelector("#vals").innerHTML=vals.map(([v,n2])=>`<div data-v="${v}" style="cursor:pointer"><b style="font-size:17px">${v}</b><span>${n2}</span></div>`).join("");
    body.querySelectorAll("[data-v]").forEach(d2=>d2.onclick=()=>copyText(d2.dataset.v,d2.dataset.v+" copied"));
    pick.value="#"+m[1].toLowerCase();hexIn.value="#"+m[1].toUpperCase();
  }
  pick.oninput=()=>paint(pick.value);
  hexIn.oninput=()=>paint(hexIn.value.trim());
  paint("#7C3AED");
};

/* ---------- calculators ---------- */
const inr=n=>"₹"+Number(n).toLocaleString("en-IN",{maximumFractionDigits:2});
RENDER.unit=body=>{
  const UNITS={
    Length:{m:1,km:1000,cm:.01,mm:.001,mile:1609.344,yard:.9144,foot:.3048,inch:.0254},
    Weight:{kg:1,g:.001,tonne:1000,pound:.453592,ounce:.0283495},
    Data:{MB:1,KB:.001,GB:1000,TB:1e6,byte:1e-6},
    Speed:{"km/h":1,"m/s":3.6,"mph":1.609344,knot:1.852},
    Area:{"sq m":1,"sq km":1e6,"sq ft":.092903,acre:4046.86,hectare:10000}};
  body.innerHTML=`<label class="f">Category</label><select id="cat">${[...Object.keys(UNITS),"Temperature"].map(c=>`<option>${c}</option>`).join("")}</select>
    <div class="row"><div><label class="f">Value</label><input type="number" id="val" value="1"></div>
    <div><label class="f">From</label><select id="from"></select></div>
    <div><label class="f">To</label><select id="to"></select></div></div>
    <div class="result" id="out"></div>`;
  const cat=body.querySelector("#cat"),from=body.querySelector("#from"),to=body.querySelector("#to"),
        val=body.querySelector("#val"),out=body.querySelector("#out");
  function fill(){const units=cat.value==="Temperature"?["°C","°F","K"]:Object.keys(UNITS[cat.value]);
    from.innerHTML=units.map(u=>`<option>${u}</option>`).join("");
    to.innerHTML=units.map((u,i)=>`<option${i===1?" selected":""}>${u}</option>`).join("");run()}
  function run(){const v=parseFloat(val.value);if(isNaN(v)){out.textContent="Enter a value.";return}
    let res;
    if(cat.value==="Temperature"){const c=from.value==="°C"?v:from.value==="°F"?(v-32)*5/9:v-273.15;
      res=to.value==="°C"?c:to.value==="°F"?c*9/5+32:c+273.15}
    else res=v*UNITS[cat.value][from.value]/UNITS[cat.value][to.value];
    out.innerHTML=`${v} ${from.value} = <span class="big-num">${Number(res.toPrecision(10)).toLocaleString("en-IN")}</span> ${to.value}`}
  cat.onchange=fill;[val,from,to].forEach(el=>el.oninput=run);fill();
};
RENDER.percent=body=>{
  body.innerHTML=`
    <div class="row"><div><label class="f">What is X% of Y?</label>
      <div class="row"><input type="number" id="p1" placeholder="%" value="20"><input type="number" id="p2" placeholder="of" value="500"></div></div></div>
    <div class="result" id="r1"></div>
    <div class="row"><div><label class="f">Change from A to B</label>
      <div class="row"><input type="number" id="c1" placeholder="From" value="400"><input type="number" id="c2" placeholder="To" value="500"></div></div></div>
    <div class="result" id="r2"></div>
    <div class="row"><div><label class="f">X is what % of Y?</label>
      <div class="row"><input type="number" id="w1" placeholder="X" value="50"><input type="number" id="w2" placeholder="of Y" value="200"></div></div></div>
    <div class="result" id="r3"></div>`;
  const g=id=>parseFloat(body.querySelector(id).value);
  function run(){
    body.querySelector("#r1").innerHTML=isNaN(g("#p1"))||isNaN(g("#p2"))?"Enter both numbers.":
      `${g("#p1")}% of ${g("#p2")} = <span class="big-num">${(g("#p1")/100*g("#p2")).toLocaleString("en-IN")}</span>`;
    const a=g("#c1"),b=g("#c2");
    body.querySelector("#r2").innerHTML=!a||isNaN(b)?"Enter both numbers.":
      `From ${a} to ${b} is a <span class="big-num">${Math.abs((b-a)/a*100).toFixed(2)}%</span> ${b>=a?"increase":"decrease"}`;
    body.querySelector("#r3").innerHTML=isNaN(g("#w1"))||!g("#w2")?"Enter both numbers.":
      `${g("#w1")} is <span class="big-num">${(g("#w1")/g("#w2")*100).toFixed(2)}%</span> of ${g("#w2")}`;
  }
  body.querySelectorAll("input").forEach(i=>i.oninput=run);run();
};
RENDER.gst=body=>{
  body.innerHTML=`<div class="row"><div><label class="f">Amount (₹)</label><input type="number" id="amt" value="10000" min="0"></div>
    <div><label class="f">GST rate</label><select id="rate">${[0,5,12,18,28].map(r=>`<option${r===18?" selected":""}>${r}</option>`).join("")}</select></div>
    <div><label class="f">Mode</label><select id="mode"><option value="add">Add GST (exclusive)</option>
    <option value="remove">Remove GST (inclusive)</option></select></div></div>
    <div class="kv" id="out"></div>`;
  const out=body.querySelector("#out");
  function run(){const amt=parseFloat(body.querySelector("#amt").value)||0,
      rate=+body.querySelector("#rate").value,mode=body.querySelector("#mode").value;
    let base,gst,total;
    if(mode==="add"){base=amt;gst=amt*rate/100;total=amt+gst}
    else{total=amt;base=amt*100/(100+rate);gst=total-base}
    out.innerHTML=[[inr(base),"Base amount"],[inr(gst/2),"CGST ("+rate/2+"%)"],[inr(gst/2),"SGST ("+rate/2+"%)"],
      [inr(gst),"Total GST"],[inr(total),"Final amount"]]
      .map(([v,n])=>`<div><b style="font-size:20px">${v}</b><span>${n}</span></div>`).join("")}
  body.querySelectorAll("input,select").forEach(el=>el.oninput=run);run();
};
RENDER.emi=body=>{
  body.innerHTML=`<div class="row"><div><label class="f">Loan amount (₹)</label><input type="number" id="p" value="500000" min="0"></div>
    <div><label class="f">Interest rate (% / year)</label><input type="number" id="r" value="9" step="0.1" min="0"></div>
    <div><label class="f">Tenure (years)</label><input type="number" id="y" value="5" step="0.5" min="0"></div></div>
    <div class="kv" id="out"></div>`;
  const out=body.querySelector("#out");
  function run(){const P=parseFloat(body.querySelector("#p").value)||0,
      r=(parseFloat(body.querySelector("#r").value)||0)/1200,
      n=Math.round((parseFloat(body.querySelector("#y").value)||0)*12);
    if(!P||!n){out.innerHTML="";return}
    const emi=r?P*r*Math.pow(1+r,n)/(Math.pow(1+r,n)-1):P/n;
    out.innerHTML=[[inr(Math.round(emi)),"Monthly EMI"],[inr(Math.round(emi*n-P)),"Total interest"],
      [inr(Math.round(emi*n)),"Total payment"],[n+" months","Tenure"]]
      .map(([v,n2])=>`<div><b style="font-size:20px">${v}</b><span>${n2}</span></div>`).join("")}
  body.querySelectorAll("input").forEach(el=>el.oninput=run);run();
};
RENDER.bmi=body=>{
  body.innerHTML=`<div class="row"><div><label class="f">Height (cm)</label><input type="number" id="h" value="170" min="0"></div>
    <div><label class="f">Weight (kg)</label><input type="number" id="w" value="65" min="0"></div></div>
    <div class="result" id="out"></div>`;
  const out=body.querySelector("#out");
  function run(){const h=parseFloat(body.querySelector("#h").value)/100,w=parseFloat(body.querySelector("#w").value);
    if(!h||!w){out.textContent="Enter height and weight.";return}
    const bmi=w/(h*h),cat=bmi<18.5?"Underweight":bmi<25?"Normal weight":bmi<30?"Overweight":"Obese";
    const lo=(18.5*h*h).toFixed(1),hi=(24.9*h*h).toFixed(1);
    out.innerHTML=`Your BMI is <span class="big-num">${bmi.toFixed(1)}</span> — <b>${cat}</b><br>
      Healthy weight range for your height: ${lo} – ${hi} kg`}
  body.querySelectorAll("input").forEach(el=>el.oninput=run);run();
};
RENDER.age=body=>{
  body.innerHTML=`<label class="f">Date of birth</label><input type="date" id="dob">
    <div class="result" id="out">Select your date of birth.</div>`;
  const dob=body.querySelector("#dob"),out=body.querySelector("#out");
  dob.max=new Date().toISOString().slice(0,10);
  dob.oninput=()=>{if(!dob.value)return;
    const b=new Date(dob.value+"T00:00:00"),now=new Date();
    if(b>now){out.textContent="Date of birth cannot be in the future.";return}
    let y=now.getFullYear()-b.getFullYear(),m=now.getMonth()-b.getMonth(),d=now.getDate()-b.getDate();
    if(d<0){m--;d+=new Date(now.getFullYear(),now.getMonth(),0).getDate()}
    if(m<0){y--;m+=12}
    const totalDays=Math.floor((now-b)/864e5);
    const next=new Date(now.getFullYear(),b.getMonth(),b.getDate());
    if(next<now)next.setFullYear(now.getFullYear()+1);
    const toNext=Math.ceil((next-now)/864e5);
    out.innerHTML=`You are <span class="big-num">${y} years</span> ${m} months and ${d} days old.<br>
      Total: ${totalDays.toLocaleString("en-IN")} days · Next birthday in ${toNext} day(s)`};
};

/* ---------- PDF / video / background / AI tools ---------- */
const scriptCache={};
/* If the main CDN is blocked/slow on a user's network, try mirror CDNs
   automatically instead of failing the tool. */
const SCRIPT_MIRRORS=[
  ["https://cdn.jsdelivr.net/npm/pdf-lib@1.17.1/dist/pdf-lib.min.js",
   "/tools/vendor/pdf-lib.min.js",
   "https://unpkg.com/pdf-lib@1.17.1/dist/pdf-lib.min.js",
   "https://cdnjs.cloudflare.com/ajax/libs/pdf-lib/1.17.1/pdf-lib.min.js"],
  ["https://cdn.jsdelivr.net/npm/jsbarcode@3.12.1/dist/JsBarcode.all.min.js",
   "/tools/vendor/JsBarcode.all.min.js",
   "https://unpkg.com/jsbarcode@3.12.1/dist/JsBarcode.all.min.js",
   "https://cdnjs.cloudflare.com/ajax/libs/jsbarcode/3.12.1/JsBarcode.all.min.js"],
  ["https://cdn.jsdelivr.net/npm/tesseract.js@5.1.1/dist/tesseract.min.js",
   "https://unpkg.com/tesseract.js@5.1.1/dist/tesseract.min.js",
   "https://cdnjs.cloudflare.com/ajax/libs/tesseract.js/5.1.1/tesseract.min.js"],
  ["https://cdn.jsdelivr.net/npm/@mediapipe/selfie_segmentation@0.1/selfie_segmentation.js",
   "https://unpkg.com/@mediapipe/selfie_segmentation@0.1/selfie_segmentation.js"],
];
function loadOneScript(src){return new Promise((res,rej)=>{
  const s=document.createElement("script");s.src=src;s.async=true;
  const timer=setTimeout(()=>{s.remove();rej(new Error("timeout"))},25000);
  s.onload=()=>{clearTimeout(timer);res()};
  s.onerror=()=>{clearTimeout(timer);s.remove();rej(new Error("load failed"))};
  document.head.appendChild(s)})}
function loadScript(src){if(scriptCache[src])return scriptCache[src];
  const chain=(SCRIPT_MIRRORS.find(m=>m.includes(src))||[src]);
  /* Prefer our own vendored copy (same server) over any CDN. */
  const ordered=[...chain.filter(u=>u.startsWith("/tools/vendor/")),...chain.filter(u=>!u.startsWith("/tools/vendor/"))];
  scriptCache[src]=(async()=>{
    let lastErr=null;
    for(const url of ordered){try{await loadOneScript(url);return}catch(e){lastErr=e}}
    delete scriptCache[src];
    throw new Error("Could not load the processing library. Check your internet and try again.");
  })();
  return scriptCache[src]}
function genericDrop(icon,label,hint,accept,multiple){
  return `<div class="drop" tabindex="0"><div class="big">${icon}</div>
  <p><strong>${label}</strong><br>or tap to choose from your device<br><small>${hint}</small></p>
  <input type="file" accept="${accept}"${multiple?" multiple":""} hidden></div>`}
function bindGeneric(root,onFiles){
  const drop=root.querySelector(".drop"),input=drop.querySelector("input");
  drop.onclick=()=>input.click();
  drop.onkeydown=e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();input.click()}};
  ["dragover","dragenter"].forEach(ev=>drop.addEventListener(ev,e=>{e.preventDefault();drop.classList.add("over")}));
  ["dragleave","drop"].forEach(ev=>drop.addEventListener(ev,e=>{e.preventDefault();drop.classList.remove("over")}));
  drop.addEventListener("drop",e=>{const f=[...e.dataTransfer.files];if(f.length)onFiles(f);else toast("Please drop a file")});
  input.onchange=()=>{const f=[...input.files];if(f.length)onFiles(f);input.value=""};
}
async function pdfLib(){await loadScript("https://cdn.jsdelivr.net/npm/pdf-lib@1.17.1/dist/pdf-lib.min.js");
  if(!window.PDFLib)throw new Error("PDF library failed to load");return window.PDFLib}
function pdfTool(body,label,multiple,setup){
  body.innerHTML=genericDrop("📄",label,"PDF files — processed in your browser, never uploaded","application/pdf,.pdf",multiple)
    +`<div class="work" hidden></div>`;
  let files=[];
  bindGeneric(body,f=>{
    const pdfs=f.filter(x=>x.type==="application/pdf"||/\.pdf$/i.test(x.name));
    if(!pdfs.length)return toast("Please choose PDF file(s)");
    files=multiple?files.concat(pdfs):pdfs.slice(0,1);
    const work=body.querySelector(".work");work.hidden=false;
    work.innerHTML=`<div class="filelist">${files.map((x,i)=>`<div><b>${i+1}. ${esc(x.name)}</b><span>${fmtBytes(x.size)}</span></div>`).join("")}</div><div id="pdf-ctl"></div>`;
    setup(work.querySelector("#pdf-ctl"),files);
    work.scrollIntoView({behavior:"smooth",block:"nearest"});
  });
}
RENDER.pdfmerge=body=>pdfTool(body,"Drop PDF files to merge",true,(ctl,files)=>{
  ctl.innerHTML=`<p style="color:var(--muted);margin-top:14px">Files merge in the order shown above. Add more files anytime.</p>
    <div class="btnrow"><button class="btn gold" id="go">⬇ Merge &amp; Download PDF</button></div>
    <div class="result" id="out" hidden></div>`;
  ctl.querySelector("#go").onclick=async()=>{
    if(files.length<2)return toast("Add at least 2 PDF files to merge");
    const out=ctl.querySelector("#out");out.hidden=false;out.textContent="Merging…";
    try{const {PDFDocument}=await pdfLib();const merged=await PDFDocument.create();let pages=0;
      for(const f of files){const src=await PDFDocument.load(await f.arrayBuffer(),{ignoreEncryption:true});
        const copied=await merged.copyPages(src,src.getPageIndices());
        copied.forEach(p=>merged.addPage(p));pages+=copied.length}
      const bytes=await merged.save();
      download(new Blob([bytes],{type:"application/pdf"}),"quanttools-merged.pdf");
      out.innerHTML=`✅ Merged <b>${files.length}</b> files, <b>${pages}</b> pages total (${fmtBytes(bytes.length)}). Downloaded ✓`;
    }catch(e){out.innerHTML="❌ "+esc(e.message||"Could not merge these PDFs. A file may be password-protected.")}};
});
RENDER.pdfsplit=body=>pdfTool(body,"Drop a PDF to split",false,(ctl,files)=>{
  ctl.innerHTML=`<label class="f">Pages to extract (e.g. 1-3, 5, 8-10)</label>
    <input type="text" id="pages" placeholder="Leave empty to extract every page as separate PDFs">
    <div class="btnrow"><button class="btn gold" id="go">⬇ Split &amp; Download</button></div>
    <div class="result" id="out" hidden></div>`;
  ctl.querySelector("#go").onclick=async()=>{
    const out=ctl.querySelector("#out");out.hidden=false;out.textContent="Working…";
    try{const {PDFDocument}=await pdfLib();
      const src=await PDFDocument.load(await files[0].arrayBuffer(),{ignoreEncryption:true});
      const total=src.getPageCount(),spec=ctl.querySelector("#pages").value.trim();
      if(!spec){ /* every page separate */
        for(let i=0;i<total;i++){const doc=await PDFDocument.create();
          const [p]=await doc.copyPages(src,[i]);doc.addPage(p);
          download(new Blob([await doc.save()],{type:"application/pdf"}),baseName(files[0].name)+`-page-${i+1}.pdf`);
          await new Promise(r=>setTimeout(r,350))}
        out.innerHTML=`✅ Downloaded <b>${total}</b> separate page PDFs.`;return}
      const wanted=new Set();
      for(const part of spec.split(",")){const m=part.trim().match(/^(\d+)\s*(?:-\s*(\d+))?$/);
        if(!m)throw new Error("Invalid page format — use something like 1-3, 5");
        let a=+m[1],b=m[2]?+m[2]:a;if(a>b)[a,b]=[b,a];
        for(let i=a;i<=b;i++)if(i>=1&&i<=total)wanted.add(i-1)}
      if(!wanted.size)throw new Error(`No valid pages. This PDF has ${total} page(s).`);
      const idx=[...wanted].sort((a,b)=>a-b),doc=await PDFDocument.create();
      (await doc.copyPages(src,idx)).forEach(p=>doc.addPage(p));
      download(new Blob([await doc.save()],{type:"application/pdf"}),baseName(files[0].name)+"-extracted.pdf");
      out.innerHTML=`✅ Extracted <b>${idx.length}</b> of ${total} pages. Downloaded ✓`;
    }catch(e){out.innerHTML="❌ "+esc(e.message||"Could not split this PDF.")}};
});
RENDER.pdfrotate=body=>pdfTool(body,"Drop a PDF to rotate",false,(ctl,files)=>{
  ctl.innerHTML=`<label class="f">Rotate every page by</label>
    <div class="row">${[90,180,270].map(d=>`<button class="btn ghost" data-d="${d}">${d}°</button>`).join("")}</div>
    <div class="result" id="out" hidden></div>`;
  ctl.querySelectorAll("[data-d]").forEach(b=>b.onclick=async()=>{
    const out=ctl.querySelector("#out");out.hidden=false;out.textContent="Rotating…";
    try{const {PDFDocument,degrees}=await pdfLib();
      const doc=await PDFDocument.load(await files[0].arrayBuffer(),{ignoreEncryption:true});
      doc.getPages().forEach(p=>p.setRotation(degrees((p.getRotation().angle+ +b.dataset.d)%360)));
      download(new Blob([await doc.save()],{type:"application/pdf"}),baseName(files[0].name)+"-rotated.pdf");
      out.innerHTML=`✅ Rotated <b>${doc.getPageCount()}</b> page(s) by ${b.dataset.d}°. Downloaded ✓`;
    }catch(e){out.innerHTML="❌ "+esc(e.message||"Could not rotate this PDF.")}});
});
RENDER.text2pdf=body=>{
  body.innerHTML=`<label class="f">Document title (optional)</label><input type="text" id="title" placeholder="My Document">
    <label class="f">Your text</label><textarea id="inp" style="min-height:260px" placeholder="Type or paste your text here…"></textarea>
    <div class="row"><div><label class="f">Font size</label><select id="fs">
      <option>11</option><option selected>12</option><option>14</option><option>16</option></select></div>
    <div><label class="f">Page</label><select id="pg"><option value="a4">A4</option><option value="letter">Letter</option></select></div></div>
    <div class="btnrow"><button class="btn gold" id="go">⬇ Download PDF</button></div>`;
  body.querySelector("#go").onclick=()=>{
    const text=body.querySelector("#inp").value.trim(),title=body.querySelector("#title").value.trim();
    if(!text&&!title)return toast("Type some text first");
    const fs=+body.querySelector("#fs").value,letter=body.querySelector("#pg").value==="letter";
    const PW=letter?612:595,PH=letter?792:842,margin=56,maxChars=Math.floor((PW-margin*2)/(fs*.52));
    const lines=[];
    if(title){lines.push({t:title,big:true});lines.push({t:""})}
    for(const para of text.split("\n")){if(!para.trim()){lines.push({t:""});continue}
      let cur="";for(const word of para.split(/\s+/)){
        if((cur+" "+word).trim().length>maxChars){lines.push({t:cur.trim()});cur=word}else cur+=" "+word}
      if(cur.trim())lines.push({t:cur.trim()})}
    const perPage=Math.floor((PH-margin*2)/(fs*1.55)),pages=[];
    for(let i=0;i<lines.length;i+=perPage)pages.push(lines.slice(i,i+perPage));
    if(!pages.length)pages.push([]);
    const escPdf=s=>s.replace(/[^\x20-\x7E]/g,"?").replace(/\\/g,"\\\\").replace(/\(/g,"\\(").replace(/\)/g,"\\)");
    const enc=new TextEncoder();let out=[],offsets=[],pos=0;
    const push=b=>{out.push(b);pos+=b.length},str=s=>push(enc.encode(s));
    str("%PDF-1.4\n");const objs=[];
    objs[1]="<< /Type /Catalog /Pages 2 0 R >>";
    objs[2]=`<< /Type /Pages /Kids [${pages.map((_,i)=>`${4+i*2} 0 R`).join(" ")}] /Count ${pages.length} >>`;
    objs[3]="<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>";
    pages.forEach((pageLines,i)=>{
      let content="",y=PH-margin;
      for(const ln of pageLines){const size=ln.big?fs+7:fs;
        if(ln.t)content+=`BT /F1 ${size} Tf ${margin} ${y.toFixed(1)} Td (${escPdf(ln.t)}) Tj ET\n`;
        y-=fs*1.55}
      objs[4+i*2]=`<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${PW} ${PH}] /Resources << /Font << /F1 3 0 R >> >> /Contents ${5+i*2} 0 R >>`;
      objs[5+i*2]={dict:`<< /Length ${enc.encode(content).length} >>`,stream:enc.encode(content)}});
    for(let i=1;i<objs.length;i++){if(!objs[i])continue;offsets[i]=pos;str(`${i} 0 obj\n`);
      if(typeof objs[i]==="string")str(objs[i]+"\n");
      else{str(objs[i].dict+"\nstream\n");push(objs[i].stream);str("\nendstream\n")}
      str("endobj\n")}
    const xref=pos;str(`xref\n0 ${objs.length}\n0000000000 65535 f \n`);
    for(let i=1;i<objs.length;i++)str(String(offsets[i]||0).padStart(10,"0")+" 00000 n \n");
    str(`trailer\n<< /Size ${objs.length} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF`);
    download(new Blob(out,{type:"application/pdf"}),(title?baseName(title):"quanttools-text")+".pdf");
    toast("PDF downloaded ✓ ("+pages.length+" page(s))")};
};
RENDER.pdfinfo=body=>pdfTool(body,"Drop a PDF to inspect",false,(ctl,files)=>{
  ctl.innerHTML=`<div class="result" id="out">Reading PDF…</div>
    <label class="f">Extracted text</label><textarea id="txt" readonly style="min-height:200px" placeholder="Text will appear here…"></textarea>
    <div class="btnrow"><button class="btn" id="copy">Copy Text</button>
    <button class="btn ghost" id="dl">⬇ Download .txt</button></div>`;
  const out=ctl.querySelector("#out"),txt=ctl.querySelector("#txt");
  (async()=>{try{const {PDFDocument}=await pdfLib();
      const doc=await PDFDocument.load(await files[0].arrayBuffer(),{ignoreEncryption:true});
      const meta=[["Pages",doc.getPageCount()],["File size",fmtBytes(files[0].size)],
        ["Title",doc.getTitle()||"—"],["Author",doc.getAuthor()||"—"],
        ["Creator",doc.getCreator()||"—"],["Producer",doc.getProducer()||"—"]];
      out.innerHTML=meta.map(([k,v])=>`<b>${k}:</b> ${esc(String(v))}`).join("<br>");
      /* text extraction from content streams */
      const raw=new Uint8Array(await files[0].arrayBuffer());
      const latin=new TextDecoder("latin1").decode(raw);let text="";
      const streamRe=/stream\r?\n([\s\S]*?)\r?\nendstream/g;let m;
      const chunks=[];
      while((m=streamRe.exec(latin))!==null){
        const bytes=Uint8Array.from(m[1],c=>c.charCodeAt(0));let decoded=null;
        for(const fmt of ["deflate","deflate-raw"]){try{
          const ds=new DecompressionStream(fmt);
          decoded=new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(ds)).arrayBuffer());break}catch(e){}}
        chunks.push(decoded?new TextDecoder("latin1").decode(decoded):m[1])}
      for(const chunk of chunks){
        const tj=/\((?:\\.|[^()\\])*\)\s*Tj/g;let t;
        while((t=tj.exec(chunk))!==null)
          text+=t[0].slice(1,t[0].lastIndexOf(")")).replace(/\\([()\\])/g,"$1")+" ";
        const arr=/\[((?:\((?:\\.|[^()\\])*\)|-?[\d.]+|\s)+)\]\s*TJ/g;
        while((t=arr.exec(chunk))!==null){
          const parts=t[1].match(/\((?:\\.|[^()\\])*\)/g)||[];
          text+=parts.map(p=>p.slice(1,-1).replace(/\\([()\\])/g,"$1")).join("")+" "}}
      text=text.replace(/\s+/g," ").trim();
      txt.value=text||"No extractable text found. This PDF may be scanned images — text extraction needs a text-based PDF.";
    }catch(e){out.innerHTML="❌ "+esc(e.message||"Could not read this PDF.")}})();
  ctl.querySelector("#copy").onclick=()=>copyText(txt.value,"Text copied");
  ctl.querySelector("#dl").onclick=()=>{download(new Blob([txt.value],{type:"text/plain"}),baseName(files[0].name)+".txt");toast("Downloaded ✓")};
});

/* ----- video helpers ----- */
function videoTool(body,label,setup){
  body.innerHTML=genericDrop("🎬",label,"MP4 · WebM · MOV — processed in your browser","video/*",false)
    +`<div class="work" hidden></div>`;
  bindGeneric(body,f=>{
    const file=f.find(x=>x.type.startsWith("video/"))||f[0];
    const url=URL.createObjectURL(file),work=body.querySelector(".work");work.hidden=false;
    work.innerHTML=`<video class="preview" src="${url}" controls playsinline style="max-height:420px;width:100%"></video>
      <div class="kv" id="vinfo"></div><div id="vctl"></div>`;
    const video=work.querySelector("video");
    video.onloadedmetadata=()=>{
      work.querySelector("#vinfo").innerHTML=
        [[video.videoWidth+"×"+video.videoHeight,"Resolution"],
         [Math.floor(video.duration/60)+":"+String(Math.round(video.duration%60)).padStart(2,"0"),"Duration"],
         [fmtBytes(file.size),"Original size"]]
        .map(([v,n])=>`<div><b>${v}</b><span>${n}</span></div>`).join("");
      setup(work.querySelector("#vctl"),video,file)};
    video.onerror=()=>toast("This video format cannot be played in your browser. Try MP4 or WebM.");
    work.scrollIntoView({behavior:"smooth",block:"nearest"});
  });
}
function recordCanvas(video,width,height,bitrateMbps,startAt,endAt,onProgress){
  return new Promise((resolve,reject)=>{
    const canvas=document.createElement("canvas");canvas.width=width;canvas.height=height;
    const ctx=canvas.getContext("2d");
    const stream=canvas.captureStream(30);
    try{const vs=video.captureStream?video.captureStream():null;
      if(vs)vs.getAudioTracks().forEach(t=>stream.addTrack(t))}catch(e){}
    const mime=["video/webm;codecs=vp9,opus","video/webm;codecs=vp8,opus","video/webm","video/mp4"]
      .find(m=>window.MediaRecorder&&MediaRecorder.isTypeSupported(m));
    if(!mime)return reject(new Error("Video recording is not supported in this browser. Try Chrome."));
    const rec=new MediaRecorder(stream,{mimeType:mime,videoBitsPerSecond:Math.round(bitrateMbps*1e6)});
    const chunks=[];rec.ondataavailable=e=>{if(e.data.size)chunks.push(e.data)};
    rec.onstop=()=>resolve(new Blob(chunks,{type:mime.split(";")[0]}));
    rec.onerror=()=>reject(new Error("Recording failed"));
    let raf;
    const draw=()=>{ctx.drawImage(video,0,0,width,height);
      if(onProgress&&endAt>startAt)onProgress(Math.min(1,Math.max(0,(video.currentTime-startAt)/(endAt-startAt))));
      if(video.currentTime>=endAt||video.ended){cancelAnimationFrame(raf);video.pause();if(rec.state!=="inactive")rec.stop();return}
      raf=requestAnimationFrame(draw)};
    video.currentTime=startAt;
    video.onseeked=()=>{video.onseeked=null;rec.start(250);video.play().then(draw).catch(reject)};
  });
}
const progressHTML=`<div class="result" id="prog" hidden>Processing in real time — keep this tab open… <b id="pct">0%</b></div>`;
RENDER.videocompress=body=>videoTool(body,"Drop a video to compress",(ctl,video,file)=>{
  ctl.innerHTML=`<label class="f">Output height</label><select id="h">
      <option value="1080">1080p (Full HD)</option><option value="720" selected>720p (HD)</option>
      <option value="480">480p</option><option value="360">360p (smallest)</option></select>
    <label class="f">Quality / bitrate: <b id="bv">1.5</b> Mbps</label>
    <input type="range" id="br" min="0.3" max="6" step="0.1" value="1.5">
    <p style="color:var(--muted)">Compression runs in real time (a 1-minute video takes about 1 minute) and downloads as WebM, which plays everywhere and is much smaller.</p>
    ${progressHTML}
    <div class="btnrow"><button class="btn gold" id="go">🗜️ Compress &amp; Download</button></div>
    <div class="result" id="out" hidden></div>`;
  const br=ctl.querySelector("#br");br.oninput=()=>ctl.querySelector("#bv").textContent=br.value;
  ctl.querySelector("#go").onclick=async()=>{
    const btn=ctl.querySelector("#go"),prog=ctl.querySelector("#prog"),out=ctl.querySelector("#out");
    const th=Math.min(+ctl.querySelector("#h").value,video.videoHeight);
    const tw=Math.round(video.videoWidth*th/video.videoHeight/2)*2;
    btn.disabled=true;prog.hidden=false;out.hidden=true;video.controls=false;
    try{const blob=await recordCanvas(video,tw,th,+br.value,0,video.duration,
        p=>ctl.querySelector("#pct").textContent=Math.round(p*100)+"%");
      download(blob,baseName(file.name)+"-compressed.webm");
      const pct=file.size?Math.round((1-blob.size/file.size)*100):0;
      out.hidden=false;
      out.innerHTML=`✅ Done: <span class="big-num">${fmtBytes(blob.size)}</span> (${pct>=0?pct+"% smaller":Math.abs(pct)+"% larger — try a lower bitrate"}) · ${tw}×${th}`;
    }catch(e){toast(e.message)}
    btn.disabled=false;prog.hidden=true;video.controls=true};
});
RENDER.videotrim=body=>videoTool(body,"Drop a video to trim",(ctl,video,file)=>{
  ctl.innerHTML=`<div class="row"><div><label class="f">Start (seconds)</label><input type="number" id="st" value="0" min="0" step="0.1"></div>
    <div><label class="f">End (seconds)</label><input type="number" id="en" min="0" step="0.1"></div></div>
    <div class="btnrow"><button class="btn ghost" id="setst">Set Start = Current Time</button>
    <button class="btn ghost" id="seten">Set End = Current Time</button></div>
    <p style="color:var(--muted);margin-top:12px">Play the video above, pause at the right moment, then tap Set Start / Set End. Trimming runs in real time and downloads as WebM.</p>
    ${progressHTML}
    <div class="btnrow"><button class="btn gold" id="go">✂️ Trim &amp; Download Clip</button></div>`;
  ctl.querySelector("#en").value=video.duration.toFixed(1);
  ctl.querySelector("#setst").onclick=()=>{ctl.querySelector("#st").value=video.currentTime.toFixed(1);toast("Start set to "+video.currentTime.toFixed(1)+"s")};
  ctl.querySelector("#seten").onclick=()=>{ctl.querySelector("#en").value=video.currentTime.toFixed(1);toast("End set to "+video.currentTime.toFixed(1)+"s")};
  ctl.querySelector("#go").onclick=async()=>{
    const st=Math.max(0,+ctl.querySelector("#st").value||0),
          en=Math.min(video.duration,+ctl.querySelector("#en").value||video.duration);
    if(en-st<0.2)return toast("End time must be after start time");
    const btn=ctl.querySelector("#go"),prog=ctl.querySelector("#prog");
    const scale=Math.min(1,1280/video.videoWidth);
    btn.disabled=true;prog.hidden=false;video.controls=false;
    try{const blob=await recordCanvas(video,Math.round(video.videoWidth*scale/2)*2,
        Math.round(video.videoHeight*scale/2)*2,4,st,en,
        p=>ctl.querySelector("#pct").textContent=Math.round(p*100)+"%");
      download(blob,baseName(file.name)+"-clip.webm");toast("Clip downloaded ✓ ("+fmtBytes(blob.size)+")");
    }catch(e){toast(e.message)}
    btn.disabled=false;prog.hidden=true;video.controls=true};
});
RENDER.videothumb=body=>videoTool(body,"Drop a video for thumbnails",(ctl,video,file)=>{
  ctl.innerHTML=`<label class="f">Seek to frame: <b id="tv">0.0</b>s</label>
    <input type="range" id="seek" min="0" max="1000" value="0">
    <div class="btnrow"><button class="btn" id="cap">📸 Capture This Frame</button></div>
    <div id="shots"></div>`;
  const seek=ctl.querySelector("#seek");
  seek.oninput=()=>{video.currentTime=seek.value/1000*video.duration;
    ctl.querySelector("#tv").textContent=video.currentTime.toFixed(1)};
  video.ontimeupdate=()=>{if(document.activeElement!==seek)seek.value=video.currentTime/video.duration*1000;
    ctl.querySelector("#tv").textContent=video.currentTime.toFixed(1)};
  ctl.querySelector("#cap").onclick=async()=>{
    const c=drawTo(video,video.videoWidth,video.videoHeight);
    const blob=await canvasBlob(c,"image/jpeg",.92);
    const url=URL.createObjectURL(blob);
    ctl.querySelector("#shots").insertAdjacentHTML("afterbegin",
      `<img class="preview" src="${url}" style="max-height:300px">
       <div class="btnrow"><button class="btn gold" data-dl>⬇ Download Thumbnail (${fmtBytes(blob.size)})</button></div>`);
    ctl.querySelector("[data-dl]").onclick=()=>{download(blob,baseName(file.name)+"-thumbnail.jpg");toast("Downloaded ✓")};
    toast("Frame captured ✓")};
});

/* ----- background remover ----- */
RENDER.bgremove=body=>imageTool(body,`
  <label class="f">Mode</label><select id="mode">
    <option value="ai">AI Person Cutout (best for people photos)</option>
    <option value="solid">Solid Color Background (logos, product shots)</option></select>
  <label class="f">Tolerance: <b id="tv2">42</b> (solid mode)</label>
  <input type="range" id="tol" min="8" max="140" value="42">
  <div class="btnrow"><button class="btn" id="go">🪄 Remove Background</button>
  <button class="btn gold" id="dl" disabled>⬇ Download Transparent PNG</button></div>
  <div class="result" id="out" hidden></div><div id="res"></div>`,
  (w,img,file)=>{
    const tol=w.querySelector("#tol");tol.oninput=()=>w.querySelector("#tv2").textContent=tol.value;
    let resultBlob=null;
    const dl=w.querySelector("#dl"),out=w.querySelector("#out");
    dl.onclick=()=>{if(resultBlob){download(resultBlob,baseName(file.name)+"-no-bg.png");toast("Downloaded ✓")}};
    function show(canvas,msg){canvas.className="preview";canvas.style.maxHeight="460px";
      const res=w.querySelector("#res");res.innerHTML="";res.appendChild(canvas);
      canvasBlob(canvas,"image/png").then(b=>{resultBlob=b;dl.disabled=false;
        out.hidden=false;out.innerHTML=msg+" · PNG size "+fmtBytes(b.size)})}
    w.querySelector("#go").onclick=async()=>{
      const btn=w.querySelector("#go");btn.disabled=true;dl.disabled=true;
      out.hidden=false;out.textContent="Working…";
      const scale=Math.min(1,2048/Math.max(img.naturalWidth,img.naturalHeight));
      const W=Math.round(img.naturalWidth*scale),H=Math.round(img.naturalHeight*scale);
      try{
        if(w.querySelector("#mode").value==="solid"){
          const c=drawTo(img,W,H),x=c.getContext("2d");
          const data=x.getImageData(0,0,W,H),px=data.data;
          const corners=[[2,2],[W-3,2],[2,H-3],[W-3,H-3]].map(([cx,cy])=>{
            const i=(cy*W+cx)*4;return[px[i],px[i+1],px[i+2]]});
          const bg=[0,1,2].map(k=>corners.reduce((s,c2)=>s+c2[k],0)/4);
          const t=+tol.value,feather=36;
          for(let i=0;i<px.length;i+=4){
            const d=Math.hypot(px[i]-bg[0],px[i+1]-bg[1],px[i+2]-bg[2]);
            px[i+3]=d<=t?0:d>=t+feather?255:Math.round(255*(d-t)/feather)}
          x.putImageData(data,0,0);
          show(c,"✅ Background removed (solid color mode). Adjust tolerance and retry if edges remain");
        }else{
          out.textContent="Loading AI model (first time may take a few seconds)…";
          await loadScript("https://cdn.jsdelivr.net/npm/@mediapipe/selfie_segmentation@0.1/selfie_segmentation.js");
          const seg=new SelfieSegmentation({locateFile:f=>
            "https://cdn.jsdelivr.net/npm/@mediapipe/selfie_segmentation@0.1/"+f});
          seg.setOptions({modelSelection:1});
          const results=await Promise.race([
            new Promise(res=>{seg.onResults(res);seg.send({image:img})}),
            new Promise((_,rej)=>setTimeout(()=>rej(new Error("AI model timed out. Try Solid Color mode.")),90000))]);
          const c=document.createElement("canvas");c.width=W;c.height=H;
          const x=c.getContext("2d");
          x.drawImage(results.image,0,0,W,H);
          x.globalCompositeOperation="destination-in";
          x.filter="blur(1.5px)";x.drawImage(results.segmentationMask,0,0,W,H);
          show(c,"✅ AI background removed. Best results come from a clear person photo");
          seg.close&&seg.close();
        }
      }catch(e){out.innerHTML="❌ "+esc(e.message||"Background removal failed. Try the other mode.")}
      btn.disabled=false};
  });

/* ----- AI tools (smart on-device analysis) ----- */
const STOPWORDS=new Set("the a an and or but if then else of at by for with about into through after over between out against during without before under around among is are was were be been being have has had do does did will would shall should can could may might must i you he she it we they this that these those am an as to in on from not no yes so very just also than too".split(" "));
const wordFreq=t=>{const f={};(t.toLowerCase().match(/[a-z][a-z'-]{2,}/g)||[])
  .forEach(w=>{if(!STOPWORDS.has(w))f[w]=(f[w]||0)+1});return f};
RENDER.summarize=body=>textTool(body,`
  <label class="f">Summary length</label><select id="len">
    <option value="3">Short (3 sentences)</option><option value="5" selected>Medium (5 sentences)</option>
    <option value="8">Long (8 sentences)</option></select>
  <div class="btnrow"><button class="btn" id="go">🧠 Summarize</button>
  <button class="btn ghost" id="copy">Copy Summary</button></div>
  <label class="f">Summary</label><textarea id="out" readonly style="min-height:180px"></textarea>
  <div class="result" id="info"></div>`,(w,inp)=>{
  const out=w.querySelector("#out"),info=w.querySelector("#info");
  w.querySelector("#go").onclick=()=>{
    const text=inp.value.trim();
    const sentences=text.match(/[^.!?]+[.!?]+/g)||[];
    if(sentences.length<3)return toast("Paste a longer text (at least 3 sentences)");
    const freq=wordFreq(text),maxF=Math.max(...Object.values(freq),1);
    const scored=sentences.map((s,i)=>{
      const words=s.toLowerCase().match(/[a-z][a-z'-]{2,}/g)||[];
      let score=words.reduce((sum,word)=>sum+(freq[word]||0)/maxF,0)/Math.max(6,words.length);
      if(i<2)score*=1.25; /* opening sentences matter */
      if(/\d/.test(s))score*=1.1;
      return{s:s.trim(),i,score}});
    const n=Math.min(+w.querySelector("#len").value,sentences.length);
    const picked=scored.sort((a,b)=>b.score-a.score).slice(0,n).sort((a,b)=>a.i-b.i);
    out.value=picked.map(p=>p.s).join(" ");
    const origWords=(text.match(/\S+/g)||[]).length,sumWords=(out.value.match(/\S+/g)||[]).length;
    info.innerHTML=`Reduced <b>${origWords}</b> words → <b>${sumWords}</b> words (${Math.round((1-sumWords/origWords)*100)}% shorter), keeping the most important sentences.`;
    toast("Summary ready ✓")};
  w.querySelector("#copy").onclick=()=>copyText(out.value,"Summary copied");
},"Paste a long article, essay or document text here…");
RENDER.sentiment=body=>textTool(body,`
  <div class="btnrow"><button class="btn" id="go">💬 Analyze Sentiment</button></div>
  <div class="result" id="out">Your result will appear here.</div>`,(w,inp)=>{
  const POS="good great excellent amazing awesome fantastic wonderful best love loved happy beautiful perfect superb brilliant outstanding pleasant glad enjoy enjoyed impressive quality fast easy helpful recommend satisfied wow nice cool sweet glad grateful thank thanks success successful win winning favorite favourite delicious fresh clean friendly professional reliable affordable value premium smooth powerful".split(" ");
  const NEG="bad worst terrible awful horrible poor hate hated sad ugly broken fail failed failure slow difficult hard problem problems issue issues disappointed disappointing useless waste boring dirty rude expensive overpriced scam fraud wrong error crash crashed bug bugs complaint complaints angry frustrated never again avoid regret pathetic disgusting weak noisy late missing damaged refund".split(" ");
  w.querySelector("#go").onclick=()=>{
    const words=inp.value.toLowerCase().match(/[a-z']+/g)||[];
    if(words.length<3)return toast("Type a few words first");
    let pos=0,neg=0;const posHits=[],negHits=[];
    words.forEach((word,i)=>{
      const negated=i>0&&["not","no","never","n't","dont","don't","cannot","can't"].includes(words[i-1]);
      if(POS.includes(word)){if(negated){neg++;negHits.push("not "+word)}else{pos++;posHits.push(word)}}
      if(NEG.includes(word)){if(negated){pos++;posHits.push("not "+word)}else{neg++;negHits.push(word)}}});
    const total=pos+neg,score=total?Math.round((pos-neg)/total*100):0;
    const label=!total?"Neutral 😐":score>=40?"Very Positive 😍":score>10?"Positive 🙂":
      score<=-40?"Very Negative 😡":score<-10?"Negative 🙁":"Mixed / Neutral 😐";
    w.querySelector("#out").innerHTML=
      `<span class="big-num">${label}</span><br>Sentiment score: <b>${score>0?"+":""}${score}</b> (from −100 to +100)<br>
       Positive words: <b>${pos}</b>${posHits.length?" ("+esc([...new Set(posHits)].join(", "))+")":""}<br>
       Negative words: <b>${neg}</b>${negHits.length?" ("+esc([...new Set(negHits)].join(", "))+")":""}<br>
       Analyzed ${words.length} words on your device.`;
    toast("Analysis complete ✓")};
},"Paste a review, message or any text to check its mood…");
RENDER.keywords=body=>textTool(body,`
  <div class="btnrow"><button class="btn" id="go">🏷️ Extract Keywords</button>
  <button class="btn ghost" id="copy">Copy Keywords</button></div>
  <div class="result" id="out">Keywords will appear here.</div>`,(w,inp)=>{
  let lastList=[];
  w.querySelector("#go").onclick=()=>{
    const text=inp.value.trim();
    if((text.match(/\S+/g)||[]).length<20)return toast("Paste at least 20 words for good keywords");
    const freq=wordFreq(text);
    const total=Object.values(freq).reduce((a,b)=>a+b,0);
    const singles=Object.entries(freq).filter(([,c])=>c>=2).sort((a,b)=>b[1]-a[1]).slice(0,15);
    const words=text.toLowerCase().match(/[a-z][a-z'-]{2,}/g)||[],phrases={};
    for(let i=0;i<words.length-1;i++){const a=words[i],b=words[i+1];
      if(STOPWORDS.has(a)||STOPWORDS.has(b))continue;
      const p=a+" "+b;phrases[p]=(phrases[p]||0)+1}
    const topPhrases=Object.entries(phrases).filter(([,c])=>c>=2).sort((a,b)=>b[1]-a[1]).slice(0,8);
    lastList=[...topPhrases.map(([p])=>p),...singles.map(([k])=>k)];
    w.querySelector("#out").innerHTML=
      (topPhrases.length?`<b style="color:#c4b5fd">Key phrases:</b><br>`+
        topPhrases.map(([p,c])=>`🏷️ <b>${esc(p)}</b> ×${c}`).join("<br>")+"<br><br>":"")+
      `<b style="color:#c4b5fd">Top keywords:</b><br>`+
      singles.map(([k,c])=>`• <b>${esc(k)}</b> — ${c} times (${(c/total*100).toFixed(1)}% density)`).join("<br>")+
      `<br><br>Use the top phrases in your title, headings and first paragraph for SEO.`;
    toast("Keywords extracted ✓")};
  w.querySelector("#copy").onclick=()=>copyText(lastList.join(", "),"Keywords copied");
},"Paste your article, blog post or product description…");
RENDER.grammar=body=>textTool(body,`
  <div class="btnrow"><button class="btn" id="go">✅ Check &amp; Fix Writing</button>
  <button class="btn ghost" id="copy">Copy Fixed Text</button></div>
  <label class="f">Fixed text</label><textarea id="out" readonly style="min-height:180px"></textarea>
  <div class="result" id="info"></div>`,(w,inp)=>{
  const out=w.querySelector("#out"),info=w.querySelector("#info");
  w.querySelector("#go").onclick=()=>{
    let t=inp.value;if(!t.trim())return toast("Type some text first");
    const fixes=[];const apply=(re,rep,label)=>{const before=t;t=t.replace(re,rep);
      if(t!==before)fixes.push(label)};
    apply(/[ \t]{2,}/g," ","Removed extra spaces");
    apply(/\s+([,.!?;:])/g,"$1","Fixed space before punctuation");
    apply(/([,.!?;:])([A-Za-z])/g,"$1 $2","Added space after punctuation");
    apply(/\b(\w+)(\s+\1\b)+/gi,"$1","Removed repeated words");
    apply(/\bi\b/g,"I","Capitalized “I”");
    apply(/(^\s*[a-z])|([.!?]\s+[a-z])/g,m=>m.toUpperCase(),"Capitalized sentence starts");
    apply(/\b(dont|cant|wont|isnt|didnt|doesnt|havent|wasnt|werent|shouldnt|couldnt|wouldnt)\b/gi,
      m=>({dont:"don't",cant:"can't",wont:"won't",isnt:"isn't",didnt:"didn't",doesnt:"doesn't",
        havent:"haven't",wasnt:"wasn't",werent:"weren't",shouldnt:"shouldn't",couldnt:"couldn't",
        wouldnt:"wouldn't"}[m.toLowerCase()]),"Fixed missing apostrophes");
    apply(/\b(teh|recieve|adress|seperate|occured|definately|goverment|enviroment|accomodate|neccessary|independant|existance|wierd|untill|withing|langage|publich|managment|sofware|websit|quik|becuase|freind|libary|calender|tommorrow|yestarday|happend|finaly|realy|truely)\b/gi,
      m=>({teh:"the",recieve:"receive",adress:"address",seperate:"separate",occured:"occurred",
        definately:"definitely",goverment:"government",enviroment:"environment",accomodate:"accommodate",
        neccessary:"necessary",independant:"independent",existance:"existence",wierd:"weird",untill:"until",
        withing:"within",langage:"language",publich:"publish",managment:"management",sofware:"software",
        websit:"website",quik:"quick",becuase:"because",freind:"friend",libary:"library",calender:"calendar",
        tommorrow:"tomorrow",yestarday:"yesterday",happend:"happened",finaly:"finally",realy:"really",
        truely:"truly"}[m.toLowerCase()]),"Fixed common spelling mistakes");
    if(t.trim()&&!/[.!?]["')\]]?\s*$/.test(t)){t=t.trimEnd()+".";fixes.push("Added final full stop")}
    out.value=t;
    info.innerHTML=fixes.length?`✅ Applied <b>${fixes.length}</b> fix type(s):<br>• `+fixes.join("<br>• ")
      :"🎉 No common mistakes found. Your writing looks clean!";
    toast("Check complete ✓")};
  w.querySelector("#copy").onclick=()=>copyText(out.value,"Fixed text copied");
},"Type or paste your English text here…");
RENDER.imganalyze=body=>imageTool(body,`
  <div class="btnrow"><button class="btn" id="go">👁️ Analyze Image</button></div>
  <div class="result" id="out">Tap Analyze to inspect this image.</div>`,
  (w,img,file)=>{
    w.querySelector("#go").onclick=()=>{
      const S=160,c=drawTo(img,S,Math.max(1,Math.round(S*img.naturalHeight/img.naturalWidth)));
      const d=c.getContext("2d").getImageData(0,0,c.width,c.height).data;
      let lum=0,sat=0,n=0;const grays=[];
      for(let i=0;i<d.length;i+=4){const r=d[i],g=d[i+1],b=d[i+2];
        const l=.299*r+.587*g+.114*b;lum+=l;grays.push(l);
        sat+=(Math.max(r,g,b)-Math.min(r,g,b))/255;n++}
      lum/=n;sat=sat/n*100;
      const variance=grays.reduce((s,g)=>s+(g-lum)**2,0)/n,contrast=Math.sqrt(variance);
      let edges=0;const W=c.width;
      for(let i=W;i<grays.length-W;i++)edges+=Math.abs(grays[i]-grays[i-1])+Math.abs(grays[i]-grays[i-W]);
      const sharp=edges/Math.max(1,grays.length);
      const mp=img.naturalWidth*img.naturalHeight/1e6;
      const brightness=lum<70?"Dark 🌙":lum<120?"Slightly dark":lum<185?"Well lit ☀️":"Very bright";
      const contrastLabel=contrast<28?"Low (flat)":contrast<58?"Balanced":"High (punchy)";
      const sharpLabel=sharp<4?"Soft / possibly blurry":sharp<10?"Moderately sharp":"Very sharp 🔍";
      const colorLabel=sat<12?"Muted / near monochrome":sat<35?"Natural colors":"Vivid colors 🌈";
      const quality=mp>=8?"Excellent — print & 4K ready":mp>=2?"Great — full HD ready":
        mp>=.5?"Good for web & social":"Low resolution — web thumbnails only";
      const orient=img.naturalWidth>img.naturalHeight?"Landscape":img.naturalWidth<img.naturalHeight?"Portrait":"Square";
      w.querySelector("#out").innerHTML=
        `<b>Resolution:</b> ${img.naturalWidth}×${img.naturalHeight} (${mp.toFixed(2)} MP, ${orient})<br>
         <b>Quality:</b> ${quality}<br>
         <b>Brightness:</b> ${brightness} (${Math.round(lum)}/255)<br>
         <b>Contrast:</b> ${contrastLabel}<br>
         <b>Sharpness:</b> ${sharpLabel}<br>
         <b>Colors:</b> ${colorLabel} (saturation ${Math.round(sat)}%)<br>
         <b>File:</b> ${esc(file.name)} · ${fmtBytes(file.size)}`;
      toast("Analysis complete ✓")};
  });

/* ---------- audio tools ---------- */
function audioTool(body,label,setup){
  body.innerHTML=genericDrop("🎵",label,"MP3 · WAV · M4A · OGG — processed in your browser","audio/*",false)
    +`<div class="work" hidden></div>`;
  bindGeneric(body,async f=>{
    const file=f.find(x=>x.type.startsWith("audio/"))||f[0];
    const work=body.querySelector(".work");work.hidden=false;
    work.innerHTML=`<div class="result">Decoding audio…</div>`;
    try{
      const AC=window.AudioContext||window.webkitAudioContext;
      if(!AC)throw new Error("Audio decoding is not supported in this browser. Try Chrome.");
      const ctx=new AC();
      const buffer=await ctx.decodeAudioData(await file.arrayBuffer());
      const url=URL.createObjectURL(file);
      const dur=buffer.duration;
      work.innerHTML=`<audio controls src="${url}" style="width:100%;margin-top:14px"></audio>
        <div class="kv"><div><b>${Math.floor(dur/60)}:${String(Math.round(dur%60)).padStart(2,"0")}</b><span>Duration</span></div>
        <div><b>${buffer.sampleRate.toLocaleString()} Hz</b><span>Sample rate</span></div>
        <div><b>${buffer.numberOfChannels===1?"Mono":"Stereo"}</b><span>Channels</span></div>
        <div><b>${fmtBytes(file.size)}</b><span>Original size</span></div></div><div id="actl"></div>`;
      setup(work.querySelector("#actl"),buffer,file);
      work.scrollIntoView({behavior:"smooth",block:"nearest"});
    }catch(e){work.innerHTML=`<div class="result">❌ ${esc(e.message||"Could not decode this audio file.")}</div>`}
  });
}
function encodeWAV(buffer,startSec,endSec,opts){
  opts=opts||{};
  const rate=opts.sampleRate||buffer.sampleRate;
  const mono=opts.mono||buffer.numberOfChannels===1;
  const bits=opts.bits||16;
  const srcStart=Math.max(0,Math.floor((startSec||0)*buffer.sampleRate));
  const srcEnd=Math.min(buffer.length,Math.ceil((endSec==null?buffer.duration:endSec)*buffer.sampleRate));
  const srcLen=Math.max(1,srcEnd-srcStart);
  const outLen=Math.max(1,Math.round(srcLen*rate/buffer.sampleRate));
  const channels=mono?1:Math.min(2,buffer.numberOfChannels);
  const bytesPerSample=bits/8,blockAlign=channels*bytesPerSample;
  const dataSize=outLen*blockAlign;
  const ab=new ArrayBuffer(44+dataSize),v=new DataView(ab);
  const wstr=(o,s)=>{for(let i=0;i<s.length;i++)v.setUint8(o+i,s.charCodeAt(i))};
  wstr(0,"RIFF");v.setUint32(4,36+dataSize,true);wstr(8,"WAVEfmt ");
  v.setUint32(16,16,true);v.setUint16(20,1,true);v.setUint16(22,channels,true);
  v.setUint32(24,rate,true);v.setUint32(28,rate*blockAlign,true);
  v.setUint16(32,blockAlign,true);v.setUint16(34,bits,true);
  wstr(36,"data");v.setUint32(40,dataSize,true);
  const chans=[];for(let c=0;c<buffer.numberOfChannels;c++)chans.push(buffer.getChannelData(c));
  let off=44;
  for(let i=0;i<outLen;i++){
    const pos=srcStart+i*buffer.sampleRate/rate;
    const i0=Math.min(buffer.length-1,Math.floor(pos)),i1=Math.min(buffer.length-1,i0+1),frac=pos-i0;
    for(let c=0;c<channels;c++){
      let s;
      if(mono&&buffer.numberOfChannels>1)s=chans.reduce((sum,ch)=>sum+(ch[i0]+(ch[i1]-ch[i0])*frac),0)/buffer.numberOfChannels;
      else{const ch=chans[Math.min(c,chans.length-1)];s=ch[i0]+(ch[i1]-ch[i0])*frac}
      s=Math.max(-1,Math.min(1,s));
      if(bits===16){v.setInt16(off,s<0?s*32768:s*32767,true);off+=2}
      else{v.setUint8(off,Math.round((s+1)*127.5));off+=1}
    }
  }
  return new Blob([ab],{type:"audio/wav"});
}
RENDER.audiotrim=body=>audioTool(body,"Drop an audio file to trim",(ctl,buffer,file)=>{
  ctl.innerHTML=`<div class="row">
    <div><label class="f">Start (seconds)</label><input type="number" id="start" min="0" step="0.1" value="0"></div>
    <div><label class="f">End (seconds)</label><input type="number" id="end" min="0" step="0.1" value="${buffer.duration.toFixed(1)}"></div></div>
    <div class="btnrow"><button class="btn gold" id="go">✂️ Trim &amp; Download WAV</button></div>
    <div class="result" id="out" hidden></div>`;
  ctl.querySelector("#go").onclick=()=>{
    const start=parseFloat(ctl.querySelector("#start").value)||0;
    const end=parseFloat(ctl.querySelector("#end").value)||0;
    if(start<0||end<=start||start>=buffer.duration)return toast("Enter a valid start and end time");
    const blob=encodeWAV(buffer,start,Math.min(end,buffer.duration));
    download(blob,baseName(file.name)+"-trim.wav");
    const out=ctl.querySelector("#out");out.hidden=false;
    out.innerHTML=`✅ Trimmed clip downloaded — ${(Math.min(end,buffer.duration)-start).toFixed(1)} seconds · ${fmtBytes(blob.size)}`;
    toast("Trimmed audio downloaded ✓")};
});
RENDER.audioconvert=body=>audioTool(body,"Drop an audio file to convert",(ctl,buffer,file)=>{
  ctl.innerHTML=`<div class="row">
    <div><label class="f">Sample rate</label><select id="rate">
      <option value="44100">44,100 Hz — CD quality</option>
      <option value="22050" selected>22,050 Hz — smaller</option>
      <option value="16000">16,000 Hz — voice</option>
      <option value="11025">11,025 Hz — smallest</option></select></div>
    <div><label class="f">Channels</label><select id="ch">
      <option value="mono" selected>Mono — smaller</option><option value="stereo">Stereo</option></select></div>
    <div><label class="f">Bit depth</label><select id="bits">
      <option value="16" selected>16-bit — best quality</option><option value="8">8-bit — half size</option></select></div></div>
    <div class="btnrow"><button class="btn gold" id="go">⬇ Convert &amp; Download WAV</button></div>
    <div class="result" id="out" hidden></div>`;
  ctl.querySelector("#go").onclick=()=>{
    const blob=encodeWAV(buffer,0,buffer.duration,{
      sampleRate:parseInt(ctl.querySelector("#rate").value,10),
      mono:ctl.querySelector("#ch").value==="mono",
      bits:parseInt(ctl.querySelector("#bits").value,10)});
    download(blob,baseName(file.name)+".wav");
    const out=ctl.querySelector("#out");out.hidden=false;
    out.innerHTML=`✅ Converted WAV downloaded — ${fmtBytes(file.size)} → <b>${fmtBytes(blob.size)}</b>`;
    toast("Audio downloaded ✓")};
});
RENDER.voicerecorder=body=>{
  body.innerHTML=`<p style="color:var(--muted);line-height:1.6">Tap Start and allow microphone access. Your recording stays on this device until you download it.</p>
    <div class="kv"><div><b id="timer">0:00</b><span>Recording time</span></div>
    <div><b id="state">Ready</b><span>Status</span></div></div>
    <div class="btnrow"><button class="btn gold" id="start">⏺ Start Recording</button>
    <button class="btn ghost" id="stop" disabled>⏹ Stop</button></div>
    <div id="rec-out"></div>`;
  let rec=null,chunks=[],stream=null,timerInt=null,startedAt=0;
  const startBtn=body.querySelector("#start"),stopBtn=body.querySelector("#stop");
  const timer=body.querySelector("#timer"),state=body.querySelector("#state");
  startBtn.onclick=async()=>{
    try{
      if(!navigator.mediaDevices||!window.MediaRecorder)throw new Error("Recording is not supported in this browser. Try Chrome.");
      stream=await navigator.mediaDevices.getUserMedia({audio:true});
      const mime=["audio/webm;codecs=opus","audio/webm","audio/mp4","audio/ogg;codecs=opus"]
        .find(m=>MediaRecorder.isTypeSupported(m));
      rec=new MediaRecorder(stream,mime?{mimeType:mime}:undefined);
      chunks=[];rec.ondataavailable=e=>{if(e.data.size)chunks.push(e.data)};
      rec.onstop=()=>{
        stream.getTracks().forEach(t=>t.stop());clearInterval(timerInt);
        const type=(rec.mimeType||"audio/webm").split(";")[0];
        const ext=type.includes("mp4")?"m4a":type.includes("ogg")?"ogg":"webm";
        const blob=new Blob(chunks,{type}),url=URL.createObjectURL(blob);
        body.querySelector("#rec-out").innerHTML=`<audio controls src="${url}" style="width:100%;margin-top:16px"></audio>
          <div class="btnrow"><button class="btn gold" id="dl">⬇ Download Recording (${fmtBytes(blob.size)})</button></div>`;
        body.querySelector("#dl").onclick=()=>download(blob,"voice-recording."+ext);
        state.textContent="Done";startBtn.disabled=false;stopBtn.disabled=true;
        toast("Recording ready ✓")};
      rec.start(250);startedAt=Date.now();state.textContent="Recording…";
      startBtn.disabled=true;stopBtn.disabled=false;
      timerInt=setInterval(()=>{const s=Math.floor((Date.now()-startedAt)/1000);
        timer.textContent=Math.floor(s/60)+":"+String(s%60).padStart(2,"0")},250);
    }catch(e){state.textContent="Ready";toast(e.name==="NotAllowedError"?"Microphone permission was denied":e.message)}
  };
  stopBtn.onclick=()=>{if(rec&&rec.state!=="inactive")rec.stop()};
};

/* ---------- meme + GIF ---------- */
RENDER.meme=body=>imageTool(body,`
  <label class="f">Top text</label><input type="text" id="top" placeholder="WHEN THE CODE WORKS">
  <label class="f">Bottom text</label><input type="text" id="bottom" placeholder="ON THE FIRST TRY">
  <div class="row"><div><label class="f">Text size</label><input type="range" id="size" min="5" max="16" value="10"></div>
  <div><label class="f">Text color</label><input type="color" id="color" value="#ffffff"></div></div>
  <div class="btnrow"><button class="btn gold" id="dl">⬇ Download Meme</button></div>`,
  (w,img,file)=>{
    const preview=w.querySelector(".preview");
    const draw=()=>{
      const c=drawTo(img,img.naturalWidth,img.naturalHeight),x=c.getContext("2d");
      const fs=Math.round(c.width*parseInt(w.querySelector("#size").value,10)/100);
      x.font=`900 ${fs}px Impact, 'Arial Black', Arial, sans-serif`;
      x.textAlign="center";x.lineJoin="round";
      x.fillStyle=w.querySelector("#color").value;
      x.strokeStyle="#000";x.lineWidth=Math.max(2,fs/9);
      const lines=(txt,y,fromBottom)=>{
        const words=String(txt||"").toUpperCase().trim().split(/\s+/).filter(Boolean);
        if(!words.length)return;
        const wrapped=[];let line="";
        for(const word of words){
          const test=line?line+" "+word:word;
          if(x.measureText(test).width>c.width*.94&&line){wrapped.push(line);line=word}else line=test}
        if(line)wrapped.push(line);
        wrapped.forEach((l,i)=>{
          const yy=fromBottom?y-(wrapped.length-1-i)*fs*1.08:y+i*fs*1.08;
          x.strokeText(l,c.width/2,yy);x.fillText(l,c.width/2,yy)})};
      x.textBaseline="top";lines(w.querySelector("#top").value,fs*.25,false);
      x.textBaseline="bottom";lines(w.querySelector("#bottom").value,c.height-fs*.25,true);
      return c};
    const refresh=()=>{preview.src=draw().toDataURL("image/jpeg",.92)};
    ["#top","#bottom","#size","#color"].forEach(s=>w.querySelector(s).addEventListener("input",refresh));
    refresh();
    w.querySelector("#dl").onclick=async()=>{
      download(await canvasBlob(draw(),"image/jpeg",.94),baseName(file.name)+"-meme.jpg");
      toast("Meme downloaded ✓")};
  });
function gifEncode(frames,width,height,delayCs){
  const bytes=[];const pushStr=s=>{for(let i=0;i<s.length;i++)bytes.push(s.charCodeAt(i))};
  const push16=n=>{bytes.push(n&255,(n>>8)&255)};
  pushStr("GIF89a");push16(width);push16(height);
  bytes.push(0xF7,0,0);
  for(let i=0;i<256;i++)bytes.push(((i>>5)&7)*36,((i>>2)&7)*36,(i&3)*85);
  pushStr("\x21\xFF\x0BNETSCAPE2.0\x03\x01\x00\x00\x00");
  const lzw=data=>{
    const CLEAR=256,EOI=257;let codeSize=9,nextCode=258;
    let dict=new Map();const out=[];let cur=0,curBits=0;
    const emit=code=>{cur|=code<<curBits;curBits+=codeSize;
      while(curBits>=8){out.push(cur&255);cur>>=8;curBits-=8}};
    emit(CLEAR);
    let prefix=[data[0]];
    for(let i=1;i<data.length;i++){
      const k=data[i],key=prefix.join(",")+","+k;
      if(dict.has(key)){prefix.push(k);continue}
      emit(prefix.length===1?prefix[0]:dict.get(prefix.join(",")));
      if(nextCode<4096){
        dict.set(key,nextCode++);
        if(nextCode-1>=(1<<codeSize)&&codeSize<12)codeSize++;
      }else{emit(CLEAR);dict=new Map();nextCode=258;codeSize=9}
      prefix=[k];
    }
    emit(prefix.length===1?prefix[0]:dict.get(prefix.join(",")));
    emit(EOI);
    if(curBits>0)out.push(cur&255);
    return out};
  for(const frame of frames){
    bytes.push(0x21,0xF9,4,0);push16(delayCs);bytes.push(0,0);
    bytes.push(0x2C);push16(0);push16(0);push16(width);push16(height);bytes.push(0);
    const indexed=new Uint8Array(width*height);
    for(let i=0,p=0;i<frame.length;i+=4,p++){
      indexed[p]=((frame[i]>>5)<<5)|((frame[i+1]>>5)<<2)|(frame[i+2]>>6)}
    bytes.push(8);
    const compressed=lzw(indexed);
    for(let i=0;i<compressed.length;i+=255){
      const chunk=compressed.slice(i,i+255);bytes.push(chunk.length,...chunk)}
    bytes.push(0);
  }
  bytes.push(0x3B);
  return new Blob([new Uint8Array(bytes)],{type:"image/gif"});
}
RENDER.gifmaker=body=>{
  body.innerHTML=genericDrop("🎞️","Drop 2 or more images for your GIF","JPG · PNG · WebP — processed in your browser","image/*",true)
    +`<div class="work" hidden></div>`;
  let files=[];
  bindGeneric(body,f=>{
    const imgs=f.filter(x=>x.type.startsWith("image/"));
    if(!imgs.length)return toast("Please choose image files");
    files=files.concat(imgs).slice(0,40);
    const work=body.querySelector(".work");work.hidden=false;
    work.innerHTML=`<div class="filelist">${files.map((x,i)=>`<div><b>${i+1}. ${esc(x.name)}</b><span>${fmtBytes(x.size)}</span></div>`).join("")}</div>
      <div class="row"><div><label class="f">Frame delay: <b id="delay-val">500</b> ms</label>
      <input type="range" id="delay" min="100" max="2000" step="50" value="500"></div>
      <div><label class="f">GIF width</label><select id="width">
      <option value="320">320 px — small</option><option value="480" selected>480 px — recommended</option>
      <option value="640">640 px — large</option></select></div></div>
      <div class="btnrow"><button class="btn gold" id="go">🎞️ Create &amp; Download GIF</button>
      <button class="btn ghost" id="clear">Clear images</button></div>
      <div class="result" id="out" hidden></div><div id="gif-preview"></div>`;
    work.querySelector("#delay").oninput=e=>work.querySelector("#delay-val").textContent=e.target.value;
    work.querySelector("#clear").onclick=()=>{files=[];work.hidden=true;work.innerHTML=""};
    work.querySelector("#go").onclick=async()=>{
      if(files.length<2)return toast("Add at least 2 images");
      const out=work.querySelector("#out");out.hidden=false;out.textContent="Creating GIF…";
      try{
        const loaded=[];
        for(const f of files)loaded.push((await loadImage(f)).img);
        const width=parseInt(work.querySelector("#width").value,10);
        const ratio=loaded[0].naturalHeight/loaded[0].naturalWidth;
        const height=Math.max(1,Math.round(width*ratio));
        const frames=loaded.map(img=>{
          const c=document.createElement("canvas");c.width=width;c.height=height;
          const x=c.getContext("2d");x.fillStyle="#fff";x.fillRect(0,0,width,height);
          const scale=Math.max(width/img.naturalWidth,height/img.naturalHeight);
          const dw=img.naturalWidth*scale,dh=img.naturalHeight*scale;
          x.drawImage(img,(width-dw)/2,(height-dh)/2,dw,dh);
          return x.getImageData(0,0,width,height).data});
        const delayCs=Math.max(2,Math.round(parseInt(work.querySelector("#delay").value,10)/10));
        const blob=gifEncode(frames,width,height,delayCs);
        const url=URL.createObjectURL(blob);
        work.querySelector("#gif-preview").innerHTML=`<img class="preview" src="${url}" alt="Your animated GIF">`;
        download(blob,"quanttools.gif");
        out.innerHTML=`✅ GIF downloaded — ${files.length} frames · ${width}×${height} · ${fmtBytes(blob.size)}`;
        toast("GIF downloaded ✓");
      }catch(e){out.innerHTML="❌ "+esc(e.message||"Could not create the GIF")}};
    work.scrollIntoView({behavior:"smooth",block:"nearest"});
  });
};

/* ---------- business tools ---------- */
const money=n=>"₹"+Number(n||0).toLocaleString("en-IN",{minimumFractionDigits:2,maximumFractionDigits:2});
/* Self-contained A4 text PDF writer (no library/CDN needed, so Invoice,
   Resume and Text-to-PDF downloads can never fail on a blocked CDN).
   Standard Helvetica metrics are approximated for wrapping. */
function buildTextPdf(lines,title){
  const clean=s=>String(s||"").replace(/[₹]/g,"Rs.").replace(/[^\x20-\x7E]/g,"").trim();
  const escPdf=s=>s.replace(/\\/g,"\\\\").replace(/\(/g,"\\(").replace(/\)/g,"\\)");
  const charW=size=>size*0.52; /* avg Helvetica char width factor */
  const wrap=(s,size)=>{
    const max=Math.max(10,Math.floor(495/charW(size)));
    const words=clean(s).split(/\s+/).filter(Boolean),out=[];let line="";
    for(const word of words){
      if(word.length>max){if(line)out.push(line);
        for(let i=0;i<word.length;i+=max)out.push(word.slice(i,i+max));
        line="";continue}
      const test=line?line+" "+word:word;
      if(test.length>max&&line){out.push(line);line=word}else line=test}
    if(line||!out.length)out.push(line);return out};
  const pages=[[]];let y=790;
  const newPage=()=>{pages.push([]);y=790};
  for(const item of lines){
    const size=item.size||11;
    for(const line of wrap(item.text,size)){
      if(y<55)newPage();
      if(line)pages[pages.length-1].push(
        `BT /${item.bold?"F2":"F1"} ${size} Tf 0.08 0.08 0.16 rg ${item.x||50} ${y.toFixed(1)} Td (${escPdf(line)}) Tj ET`);
      y-=item.gap||size*1.45;
    }
    if(item.rule){if(y<55)newPage();
      pages[pages.length-1].push(
        `0.75 0.75 0.82 RG 1 w 50 ${(y+6).toFixed(1)} m 545 ${(y+6).toFixed(1)} l S`);
      y-=8}
  }
  /* Assemble objects: 1 catalog, 2 pages, 3/4 fonts, then page+content pairs */
  const objects=[];
  const pageIds=pages.map((_,i)=>5+i*2);
  objects[1]="<< /Type /Catalog /Pages 2 0 R >>";
  objects[2]=`<< /Type /Pages /Kids [${pageIds.map(id=>id+" 0 R").join(" ")}] /Count ${pages.length} >>`;
  objects[3]="<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>";
  objects[4]="<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>";
  pages.forEach((ops,i)=>{
    const content=ops.join("\n");
    objects[5+i*2]=`<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595.28 841.89] `+
      `/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents ${6+i*2} 0 R >>`;
    objects[6+i*2]=`<< /Length ${content.length} >>\nstream\n${content}\nendstream`;
  });
  const infoId=5+pages.length*2;
  objects[infoId]=`<< /Title (${escPdf(clean(title||"1QTools"))}) /Creator (1QTools by 1QUANT) >>`;
  let pdf="%PDF-1.4\n";const offsets=[];
  for(let i=1;i<=infoId;i++){offsets[i]=pdf.length;pdf+=`${i} 0 obj\n${objects[i]}\nendobj\n`}
  const xref=pdf.length;
  pdf+=`xref\n0 ${infoId+1}\n0000000000 65535 f \n`;
  for(let i=1;i<=infoId;i++)pdf+=String(offsets[i]).padStart(10,"0")+" 00000 n \n";
  pdf+=`trailer\n<< /Size ${infoId+1} /Root 1 0 R /Info ${infoId} 0 R >>\nstartxref\n${xref}\n%%EOF`;
  return new Blob([pdf],{type:"application/pdf"});
}
async function textPdf(lines,filename,title){
  download(buildTextPdf(lines,title||filename),filename);
}
RENDER.invoice=body=>{
  const today=new Date().toISOString().slice(0,10);
  body.innerHTML=`
    <div class="row"><div><label class="f">Your business name</label><input type="text" id="from" placeholder="1QUANT"></div>
    <div><label class="f">Invoice number</label><input type="text" id="invno" value="INV-001"></div>
    <div><label class="f">Date</label><input type="date" id="date" value="${today}"></div></div>
    <div class="row"><div><label class="f">Bill to (customer)</label><input type="text" id="to" placeholder="Customer name"></div>
    <div><label class="f">Customer email / phone</label><input type="text" id="contact" placeholder="Optional"></div>
    <div><label class="f">GST (%)</label><input type="number" id="gst" min="0" max="100" step="0.01" value="18"></div></div>
    <label class="f">Items</label><div id="items"></div>
    <div class="btnrow"><button class="btn ghost" id="add">＋ Add item</button></div>
    <div class="result" id="preview"></div>
    <div class="btnrow"><button class="btn gold" id="dl">⬇ Download Invoice PDF</button></div>`;
  const itemsEl=body.querySelector("#items");
  const addItem=(name,qty,price)=>{
    const row=document.createElement("div");row.className="row item-row";row.style.marginBottom="10px";
    row.innerHTML=`<div style="flex:2"><input type="text" class="iname" placeholder="Item / service" value="${esc(name||"")}"></div>
      <div><input type="number" class="iqty" min="0" step="any" value="${qty||1}" aria-label="Quantity"></div>
      <div><input type="number" class="iprice" min="0" step="any" value="${price||0}" aria-label="Price"></div>
      <button class="btn ghost narrow del" type="button" aria-label="Remove item">✕</button>`;
    row.querySelector(".del").onclick=()=>{row.remove();refresh()};
    row.querySelectorAll("input").forEach(i=>i.addEventListener("input",refresh));
    itemsEl.appendChild(row)};
  const read=()=>{
    const items=[...itemsEl.querySelectorAll(".item-row")].map(r=>({
      name:r.querySelector(".iname").value.trim(),
      qty:parseFloat(r.querySelector(".iqty").value)||0,
      price:parseFloat(r.querySelector(".iprice").value)||0})).filter(i=>i.name||i.price);
    const subtotal=items.reduce((s,i)=>s+i.qty*i.price,0);
    const gstRate=Math.max(0,parseFloat(body.querySelector("#gst").value)||0);
    const gst=subtotal*gstRate/100;
    return {items,subtotal,gstRate,gst,total:subtotal+gst}};
  const refresh=()=>{
    const d=read();
    body.querySelector("#preview").innerHTML=
      `<b>${esc(body.querySelector("#from").value||"Your Business")}</b> · ${esc(body.querySelector("#invno").value||"INV-001")}<br>
       Bill to: <b>${esc(body.querySelector("#to").value||"Customer")}</b><br>
       ${d.items.map(i=>`${esc(i.name||"Item")} — ${i.qty} × ${money(i.price)} = <b>${money(i.qty*i.price)}</b>`).join("<br>")||"Add an item above."}<br>
       Subtotal: ${money(d.subtotal)} · GST (${d.gstRate}%): ${money(d.gst)}<br>
       <span class="big-num">${money(d.total)}</span> total payable`};
  addItem("",1,0);
  body.querySelector("#add").onclick=()=>addItem("",1,0);
  body.querySelectorAll("input").forEach(i=>i.addEventListener("input",refresh));
  refresh();
  body.querySelector("#dl").onclick=async()=>{
    const d=read();
    if(!d.items.length)return toast("Add at least one item");
    const invno=body.querySelector("#invno").value.trim()||"INV-001";
    const lines=[
      {text:body.querySelector("#from").value.trim()||"Your Business",size:22,bold:true,gap:30},
      {text:"INVOICE "+invno,size:15,bold:true,gap:24},
      {text:"Date: "+(body.querySelector("#date").value||today)},
      {text:"Bill to: "+(body.querySelector("#to").value.trim()||"Customer"),bold:true},
    ];
    const contact=body.querySelector("#contact").value.trim();
    if(contact)lines.push({text:contact});
    lines.push({text:"",rule:true});
    d.items.forEach(i=>lines.push({text:`${i.name||"Item"}    ${i.qty} x Rs. ${i.price.toFixed(2)}    =    Rs. ${(i.qty*i.price).toFixed(2)}`}));
    lines.push({text:"",rule:true},
      {text:"Subtotal: Rs. "+d.subtotal.toFixed(2)},
      {text:`GST (${d.gstRate}%): Rs. ${d.gst.toFixed(2)}`},
      {text:"Total payable: Rs. "+d.total.toFixed(2),size:15,bold:true,gap:26},
      {text:"Thank you for your business."});
    try{await textPdf(lines,invno.replace(/[^\w-]+/g,"-")+".pdf","Invoice "+invno);toast("Invoice PDF downloaded ✓")}
    catch(e){toast(e.message)}};
};
/* ---------- AI Resume Builder ---------- */
/*RESUME-AI-START*/
const RESUME_ROLE_SKILLS=[
  {keys:["software","developer","programmer","full stack","frontend","backend","web developer","app developer"],
   skills:["JavaScript","HTML","CSS","React","Node.js","REST APIs","SQL","Git","Problem Solving","Debugging"]},
  {keys:["hotel","front desk","front office","hospitality","guest relations","receptionist"],
   skills:["Guest Relations","Reservation Management","Check-in / Check-out","Billing","Complaint Handling","Housekeeping Coordination","PMS","Upselling","Communication"]},
  {keys:["sales","business development","marketing executive"],
   skills:["Lead Generation","Client Relationship Management","Negotiation","Product Presentation","CRM","Follow-up","Target Achievement","Communication"]},
  {keys:["customer support","customer service","support executive","call center","bpo"],
   skills:["Customer Support","Problem Solving","CRM","Email Support","Phone Support","Complaint Handling","Communication","Documentation"]},
  {keys:["accountant","accounts","finance","bookkeeper"],
   skills:["Tally","GST","Bookkeeping","Bank Reconciliation","MS Excel","Invoicing","Financial Reporting","Attention to Detail"]},
  {keys:["graphic designer","designer","ui","ux","visual designer"],
   skills:["Adobe Photoshop","Illustrator","Figma","Branding","Typography","Social Media Design","Creativity","Attention to Detail"]},
  {keys:["digital marketing","seo","social media","content writer"],
   skills:["SEO","Social Media Marketing","Content Writing","Google Analytics","Keyword Research","Email Marketing","Canva","Copywriting"]},
  {keys:["data analyst","data entry","mis executive","analyst"],
   skills:["MS Excel","SQL","Data Analysis","Reporting","Power BI","Data Cleaning","Attention to Detail","Communication"]},
  {keys:["teacher","tutor","educator","trainer"],
   skills:["Lesson Planning","Classroom Management","Student Assessment","Communication","Mentoring","Curriculum Development","Patience"]},
  {keys:["store","retail","shop","inventory"],
   skills:["Inventory Management","Customer Service","Billing","Stock Handling","Visual Merchandising","Cash Handling","Team Coordination"]},
  {keys:["admin","office assistant","operations","coordinator"],
   skills:["MS Office","Documentation","Scheduling","Data Entry","Email Communication","Record Management","Coordination","Time Management"]},
  {keys:["chef","cook","kitchen","restaurant"],
   skills:["Food Preparation","Kitchen Hygiene","Menu Planning","Inventory Control","Team Coordination","Quality Control","Time Management"]},
];
const RESUME_KNOWN_SKILLS=[...new Set(RESUME_ROLE_SKILLS.flatMap(r=>r.skills).concat([
  "Communication","Teamwork","Leadership","Time Management","Problem Solving","MS Office","MS Excel",
  "Customer Service","Project Management","Python","Java","C++","PHP","WordPress","MySQL","MongoDB",
  "TypeScript","Angular","Vue.js","Docker","AWS","Linux","Accounting","GST Filing","Tally Prime",
  "Hindi","English","Urdu","Driving","Cash Handling","Sales","Marketing","Social Media","Photography"
]))];
function resumeGrammar(t){
  return String(t||"").replace(/[ \t]{2,}/g," ").replace(/\s+([,.!?;:])/g,"$1")
    .replace(/([,.!?;:])([A-Za-z])/g,"$1 $2").replace(/\b(\w+)(\s+\1\b)+/gi,"$1")
    .replace(/\bi\b/g,"I")
    .replace(/\b(dont|cant|wont|isnt|didnt|doesnt|havent|wasnt|werent|teh|recieve|adress|seperate|occured|definately|becuase|freind|managment|experiance|responsibilites)\b/gi,
      m=>({dont:"don't",cant:"can't",wont:"won't",isnt:"isn't",didnt:"didn't",doesnt:"doesn't",havent:"haven't",
        wasnt:"wasn't",werent:"weren't",teh:"the",recieve:"receive",adress:"address",seperate:"separate",
        occured:"occurred",definately:"definitely",becuase:"because",freind:"friend",managment:"management",
        experiance:"experience",responsibilites:"responsibilities"}[m.toLowerCase()]))
    .replace(/(^\s*[a-z])|([.!?]\s+[a-z])/g,m=>m.toUpperCase()).trim();
}
function resumeSkillCase(s){
  const clean=String(s||"").replace(/\s+/g," ").trim().replace(/[.;]+$/,"");
  if(!clean)return "";
  const known=RESUME_KNOWN_SKILLS.find(k=>k.toLowerCase()===clean.toLowerCase());
  if(known)return known;
  const acronyms={html:"HTML",css:"CSS",js:"JavaScript",sql:"SQL",api:"API",apis:"APIs",seo:"SEO",crm:"CRM",
    pms:"PMS",pos:"POS",gst:"GST",ui:"UI",ux:"UX",aws:"AWS",php:"PHP",ms:"MS",hr:"HR",it:"IT"};
  return clean.split(" ").map(w=>acronyms[w.toLowerCase()]||
    (w.length<=3&&w===w.toUpperCase()?w:w.charAt(0).toUpperCase()+w.slice(1))).join(" ");
}
function resumeCleanSkills(input){
  const list=Array.isArray(input)?input:String(input||"").split(/[,\n;|•]+/);
  const seen=new Set(),out=[];
  for(const raw of list){
    const skill=resumeSkillCase(raw),key=skill.toLowerCase();
    if(skill&&!seen.has(key)){seen.add(key);out.push(skill)}
  }
  return out;
}
function resumeSuggestedSkills(title,existing){
  const low=String(title||"").toLowerCase();
  const have=new Set(resumeCleanSkills(existing).map(s=>s.toLowerCase()));
  let pool=[];
  for(const role of RESUME_ROLE_SKILLS)if(role.keys.some(k=>low.includes(k)))pool=pool.concat(role.skills);
  if(!pool.length)pool=["Communication","Teamwork","Time Management","Problem Solving","MS Office","Customer Service","Attention to Detail","Adaptability"];
  return resumeCleanSkills(pool).filter(s=>!have.has(s.toLowerCase())).slice(0,10);
}
function resumeActionBullet(line){
  let s=resumeGrammar(String(line||"").replace(/^\s*(?:[-*•·]|\d+[.)])\s*/,""));
  if(!s)return "";
  const swaps=[
    [/^(?:was\s+)?responsible for\s+/i,"Managed "],
    [/^worked on\s+/i,"Delivered "],
    [/^helped\s+(?:to\s+)?/i,"Supported "],
    [/^did\s+/i,"Completed "],
    [/^made\s+/i,"Created "],
    [/^involved in\s+/i,"Contributed to "],
    [/^tasked with\s+/i,"Handled "],
    [/^in charge of\s+/i,"Led "],
  ];
  for(const[re,repl]of swaps)if(re.test(s)){s=s.replace(re,repl);break}
  s=s.charAt(0).toUpperCase()+s.slice(1);
  return s.replace(/[.\s]+$/,"");
}
function resumeIsHeading(line){
  const s=String(line||"").trim();
  if(!s||/^\s*(?:[-*•·]|\d+[.)])/.test(s))return false;
  return /(?:19|20)\d{2}|present|current/i.test(s)||/\s[—–-]\s/.test(s)||/\bat\b/i.test(s)||s.endsWith(":");
}
function resumeImproveExperience(text){
  const lines=String(text||"").split(/\n/);
  return lines.map((line,i)=>{
    const s=line.trim();
    if(!s)return "";
    if(resumeIsHeading(s)||(i===0&&s.length<=90&&!/[.!?]$/.test(s)&&lines.length>1))
      return resumeGrammar(s.replace(/\s+-\s+/g," — "));
    return "• "+resumeActionBullet(s);
  }).join("\n").replace(/\n{3,}/g,"\n\n").trim();
}
function resumeGenerateSummary(data){
  const title=(data.title||"Professional").trim();
  const skills=resumeCleanSkills(data.skills).slice(0,5);
  const skillText=skills.length?skills.slice(0,-1).join(", ")+(skills.length>1?" and ":"")+skills[skills.length-1]:"communication, teamwork and problem solving";
  const yearsRaw=String(data.years||"").trim();
  const yearsMatch=yearsRaw.match(/\d+(?:\.\d+)?(?:\s*-\s*\d+(?:\.\d+)?)?/);
  const years=/fresher|no experience/i.test(yearsRaw)?"":(yearsMatch?yearsMatch[0].replace(/\s+/g,""):"");
  const hasExperience=String(data.exp||"").trim().length>20;
  let first;
  if(years)first=`Results-driven ${title} with ${years} years of experience in ${skillText}.`;
  else if(hasExperience)first=`Dedicated ${title} with hands-on experience in ${skillText}.`;
  else first=`Motivated ${title} with strong skills in ${skillText}.`;
  const second=hasExperience
    ?"Recognised for clear communication, attention to detail and delivering reliable results in fast-paced environments."
    :"Brings clear communication, attention to detail and a strong willingness to learn and contribute from day one.";
  const third=`Seeking an opportunity to grow as a ${title} and add measurable value to the team.`;
  return `${first} ${second} ${third}`;
}
function resumeKeywordMatch(jobText,resumeText){
  const jd=String(jobText||""),low=jd.toLowerCase(),resumeLow=String(resumeText||"").toLowerCase();
  const stop=new Set(("the and for with you your our are will have has from this that who can all any per job work team role years year experience required requirements skills ability strong good excellent including include includes using use used day days month months candidate candidates apply application company business opportunity responsibilities qualifications preferred minimum maximum knowledge understanding environment support ensure help build manage develop maintain provide across within into their they them then than such other more most well able must should would could about over under between through during before after when where which while what how why not but its it's need needs every looking seek seeking join joining hiring vacancy position").split(" "));
  const found=new Map();
  for(const phrase of RESUME_KNOWN_SKILLS){
    const key=phrase.toLowerCase();
    if(key.length>2&&low.includes(key))found.set(key,{label:phrase,weight:3+(low.split(key).length-1)});
  }
  const freq={};
  (low.match(/[a-z][a-z+#.-]{2,}/g)||[]).forEach(w=>{
    const clean=w.replace(/^[.-]+|[.-]+$/g,"");
    if(clean.length>=4&&!stop.has(clean))freq[clean]=(freq[clean]||0)+1;
  });
  const phraseWords=new Set([...found.keys()].flatMap(k=>k.split(/[^a-z0-9+#]+/).filter(Boolean)));
  Object.entries(freq).sort((a,b)=>b[1]-a[1]).slice(0,28).forEach(([w,n])=>{
    if(!found.has(w)&&!phraseWords.has(w))found.set(w,{label:resumeSkillCase(w),weight:n});
  });
  const keywords=[...found.values()].sort((a,b)=>b.weight-a.weight).slice(0,20);
  const matched=[],missing=[];
  for(const k of keywords)(resumeLow.includes(k.label.toLowerCase())?matched:missing).push(k.label);
  return{keywords:keywords.map(k=>k.label),matched,missing,
    score:keywords.length?Math.round(matched.length/keywords.length*100):0};
}
function resumeScore(data){
  const skills=resumeCleanSkills(data.skills);
  const expLines=String(data.exp||"").split(/\n/).filter(l=>l.trim());
  const bullets=expLines.filter(l=>/^\s*[•\-*]/.test(l)).length;
  const checks=[
    {label:"Full name",ok:!!String(data.name||"").trim(),points:10,tip:"Add your full name."},
    {label:"Job title",ok:!!String(data.title||"").trim(),points:10,tip:"Add the exact job title you are applying for."},
    {label:"Professional email",ok:/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(String(data.email||"").trim()),points:10,tip:"Add a valid professional email address."},
    {label:"Phone number",ok:String(data.phone||"").replace(/\D/g,"").length>=10,points:10,tip:"Add a 10-digit phone / WhatsApp number."},
    {label:"Strong summary",ok:String(data.summary||"").trim().length>=180&&String(data.summary||"").trim().length<=750,points:15,tip:"Write a focused 3–4 line professional summary."},
    {label:"6+ skills",ok:skills.length>=6,points:15,tip:"Add at least 6 relevant skills."},
    {label:"Experience bullets",ok:bullets>=3||expLines.length>=4,points:15,tip:"Add experience with at least 3 achievement bullets."},
    {label:"Measurable results",ok:/\d|%|₹|rs\.?/i.test(String(data.exp||"")),points:5,tip:"Add numbers where true — guests, sales, rooms, % or time saved."},
    {label:"Education",ok:!!String(data.edu||"").trim(),points:10,tip:"Add your education."},
  ];
  return{score:checks.reduce((sum,c)=>sum+(c.ok?c.points:0),0),checks};
}
function resumePdfClean(s){
  return String(s||"")
    .replace(/[•·]/g,"-").replace(/[—–]/g,"-").replace(/[‘’]/g,"'")
    .replace(/[“”]/g,'"').replace(/₹/g,"Rs. ").replace(/…/g,"...")
    .replace(/[^\x20-\x7E]/g,"").replace(/[ \t]{2,}/g," ").trim();
}
function resumeWrapText(text,size,font,width){
  const words=resumePdfClean(text).split(/\s+/).filter(Boolean),lines=[];
  let line="";
  const fits=s=>font.widthOfTextAtSize(s,size)<=width;
  for(let word of words){
    while(word&&!fits(word)){
      let cut=word.length;
      while(cut>1&&!fits(word.slice(0,cut)))cut--;
      if(line){lines.push(line);line=""}
      lines.push(word.slice(0,cut));word=word.slice(cut);
    }
    const test=line?line+" "+word:word;
    if(fits(test)||!line)line=test;
    else{lines.push(line);line=word}
  }
  if(line||!lines.length)lines.push(line);
  return lines;
}
function resumeHexRgb(hex){
  const m=String(hex||"#4338ca").match(/^#?([0-9a-f]{6})$/i);
  const n=m?parseInt(m[1],16):0x4338ca;
  return{r:((n>>16)&255)/255,g:((n>>8)&255)/255,b:(n&255)/255};
}
function resumeShade(hex,amount){
  const c=resumeHexRgb(hex),mix=v=>amount>=0?v+(1-v)*amount:v*(1+amount);
  return{r:mix(c.r),g:mix(c.g),b:mix(c.b)};
}
/*RESUME-AI-END*/

async function downloadDesignedResumePdf(data,template,accentHex){
  const {PDFDocument,StandardFonts,rgb}=await pdfLib();
  const doc=await PDFDocument.create();
  const regular=await doc.embedFont(StandardFonts.Helvetica);
  const bold=await doc.embedFont(StandardFonts.HelveticaBold);
  const oblique=await doc.embedFont(StandardFonts.HelveticaOblique);
  const PW=595.28,PH=841.89;
  const C={
    accent:(()=>{const c=resumeHexRgb(accentHex);return rgb(c.r,c.g,c.b)})(),
    dark:(()=>{const c=resumeShade(accentHex,-.58);return rgb(c.r,c.g,c.b)})(),
    deep:(()=>{const c=resumeShade(accentHex,-.78);return rgb(c.r,c.g,c.b)})(),
    tint:(()=>{const c=resumeShade(accentHex,.88);return rgb(c.r,c.g,c.b)})(),
    ink:rgb(.09,.12,.20),muted:rgb(.36,.41,.52),line:rgb(.82,.85,.91),
    white:rgb(1,1,1),softWhite:rgb(.88,.91,1)
  };
  const skills=resumeCleanSkills(data.skills);
  const contact=[data.email,data.phone,data.city,data.link].filter(Boolean);
  const initials=(data.name||"Your Name").trim().split(/\s+/).slice(0,2).map(w=>w[0]||"").join("").toUpperCase()||"YN";
  let page=null,pageNo=0,y=0,x=50,width=495;
  function drawWrapped(text,opts={}){
    const size=opts.size||10,font=opts.font||regular,color=opts.color||C.ink;
    const tx=opts.x??x,tw=opts.width??width,lh=opts.lineHeight||size*1.42;
    const lines=resumeWrapText(text,size,font,tw);
    lines.forEach((line,i)=>{
      let lx=tx;
      if(opts.align==="center")lx=tx+(tw-font.widthOfTextAtSize(line,size))/2;
      if(opts.align==="right")lx=tx+tw-font.widthOfTextAtSize(line,size);
      if(line)page.drawText(line,{x:lx,y:y-i*lh,size,font,color});
    });
    const h=lines.length*lh;
    if(opts.advance!==false)y-=h;
    return h;
  }
  function newPage(){
    page=doc.addPage([PW,PH]);pageNo++;
    page.drawRectangle({x:0,y:0,width:PW,height:PH,color:C.white});
    if(template==="modern"&&pageNo===1){
      page.drawRectangle({x:0,y:0,width:178,height:PH,color:C.deep});
      page.drawRectangle({x:178,y:0,width:5,height:PH,color:C.accent});
      x=205;width=342;y=786;
    }else if(template==="modern"){
      page.drawRectangle({x:0,y:PH-12,width:PW,height:12,color:C.accent});
      x=50;width=495;y=786;
    }else if(template==="executive"&&pageNo===1){
      page.drawRectangle({x:0,y:PH-132,width:PW,height:132,color:C.deep});
      page.drawRectangle({x:0,y:PH-138,width:PW,height:6,color:C.accent});
      x=50;width=495;y=664;
    }else if(template==="creative"&&pageNo===1){
      page.drawRectangle({x:0,y:PH-148,width:PW,height:148,color:C.accent});
      page.drawRectangle({x:392,y:PH-148,width:203,height:148,color:C.dark,opacity:.55});
      page.drawEllipse({x:548,y:PH-28,xScale:72,yScale:72,color:C.white,opacity:.13});
      page.drawEllipse({x:42,y:PH-142,xScale:54,yScale:54,color:C.white,opacity:.12});
      x=50;width=495;y=650;
    }else{
      if(pageNo>1)page.drawRectangle({x:0,y:PH-10,width:PW,height:10,color:C.accent});
      x=50;width=495;y=pageNo===1?786:786;
    }
  }
  function ensure(height){
    if(y-height<52){newPage();return true}
    return false;
  }
  function section(title){
    ensure(48);y-=8;
    if(template==="creative"){
      page.drawRectangle({x,y:y-4,width:7,height:17,color:C.accent});
      page.drawText(resumePdfClean(title).toUpperCase(),{x:x+15,y,size:11.5,font:bold,color:C.dark});
    }else{
      page.drawText(resumePdfClean(title).toUpperCase(),{x,y,size:11.5,font:bold,color:template==="minimal"?C.ink:C.dark});
      page.drawLine({start:{x,y:y-7},end:{x:x+width,y:y-7},thickness:1.1,color:template==="minimal"?C.line:C.accent});
    }
    y-=25;
  }
  function paragraph(text,size=10){
    if(!String(text||"").trim())return;
    const lines=resumeWrapText(text,size,regular,width);
    let i=0;
    while(i<lines.length){
      const room=Math.max(1,Math.floor((y-52)/(size*1.48)));
      const chunk=lines.slice(i,i+room);
      chunk.forEach((line,j)=>{if(line)page.drawText(line,{x,y:y-j*size*1.48,size,font:regular,color:C.ink})});
      y-=chunk.length*size*1.48;i+=chunk.length;
      if(i<lines.length)newPage();
    }
    y-=7;
  }
  function detailLines(text){
    const raw=String(text||"").split(/\n/).map(s=>s.trim()).filter(Boolean);
    raw.forEach((line,idx)=>{
      const bullet=/^[•\-*]\s*/.test(line);
      const clean=line.replace(/^[•\-*]\s*/,"");
      if(bullet){
        const lines=resumeWrapText(clean,9.8,regular,width-18);
        ensure(lines.length*14+3);
        page.drawEllipse({x:x+4,y:y+3.4,xScale:2.4,yScale:2.4,color:C.accent});
        lines.forEach((l,j)=>page.drawText(l,{x:x+15,y:y-j*14,size:9.8,font:regular,color:C.ink}));
        y-=lines.length*14+2;
      }else if(resumeIsHeading(clean)||idx===0){
        const lines=resumeWrapText(clean,10.6,bold,width);
        ensure(lines.length*15+5);
        lines.forEach((l,j)=>page.drawText(l,{x,y:y-j*15,size:10.6,font:bold,color:C.dark}));
        y-=lines.length*15+3;
      }else paragraph(clean,9.8);
    });
    if(raw.length)y-=5;
  }
  function avatar(cx,cy,r,fill,textColor){
    page.drawEllipse({x:cx,y:cy,xScale:r,yScale:r,color:fill});
    const size=r*.72,tw=bold.widthOfTextAtSize(initials,size);
    page.drawText(initials,{x:cx-tw/2,y:cy-size*.36,size,font:bold,color:textColor});
  }
  newPage();
  if(template==="modern"){
    let sy=758;
    avatar(89,sy,35,C.accent,C.white);sy-=58;
    const savedY=y,savedX=x,savedW=width;
    y=sy;x=20;width=138;
    drawWrapped(data.name||"Your Name",{size:19,font:bold,color:C.white,lineHeight:23,align:"center"});
    if(data.title)drawWrapped(data.title,{size:10.5,font:oblique,color:C.softWhite,lineHeight:15,align:"center"});
    y-=18;
    const sideSection=(title,items)=>{
      if(!items.length)return;
      page.drawText(title.toUpperCase(),{x:22,y,size:10,font:bold,color:C.white});
      page.drawLine({start:{x:22,y:y-6},end:{x:156,y:y-6},thickness:1,color:C.accent});
      y-=23;x=22;width=134;
      items.forEach(item=>{
        if(y<48)return;
        const lines=resumeWrapText(item,8.8,regular,122);
        page.drawEllipse({x:25,y:y+3,xScale:1.8,yScale:1.8,color:C.accent});
        lines.forEach((l,j)=>page.drawText(l,{x:34,y:y-j*12,size:8.8,font:regular,color:C.softWhite}));
        y-=lines.length*12+4;
      });
      y-=12;
    };
    sideSection("Contact",contact);
    sideSection("Skills",skills.slice(0,18));
    sideSection("Languages",resumeCleanSkills(data.languages));
    x=savedX;width=savedW;y=savedY;
  }else if(template==="executive"||template==="creative"){
    const top=template==="creative"?PH-74:PH-66;
    avatar(88,top,34,C.white,C.dark);
    const savedY=y,savedX=x,savedW=width;
    x=140;width=405;y=top+22;
    drawWrapped(data.name||"Your Name",{size:25,font:bold,color:C.white,lineHeight:29});
    if(data.title)drawWrapped(data.title,{size:12.5,font:oblique,color:C.softWhite,lineHeight:17});
    if(contact.length)drawWrapped(contact.join("  |  "),{size:8.8,color:C.softWhite,lineHeight:12.5});
    x=savedX;width=savedW;y=savedY;
  }else{
    const savedY=y;
    y=790;
    drawWrapped(data.name||"Your Name",{size:27,font:bold,color:C.ink,lineHeight:32,align:"center"});
    if(data.title)drawWrapped(data.title,{size:13,font:bold,color:C.accent,lineHeight:18,align:"center"});
    if(contact.length)drawWrapped(contact.join("  |  "),{size:9,color:C.muted,lineHeight:13,align:"center"});
    y-=8;
    page.drawLine({start:{x:50,y},end:{x:545,y},thickness:1.4,color:C.accent});
    y-=30;
    if(y>savedY)y=savedY;
  }
  if(data.summary){section("Professional Summary");paragraph(data.summary,10.2)}
  if(template!=="modern"&&skills.length){
    section("Skills");
    paragraph(skills.join("  •  "),10);
  }
  if(template==="modern"&&skills.length>18){
    section("Additional Skills");paragraph(skills.slice(18).join("  •  "),10);
  }
  if(data.exp){section("Experience");detailLines(data.exp)}
  if(data.edu){section("Education");detailLines(data.edu)}
  if(data.projects){section("Projects & Certifications");detailLines(data.projects)}
  if(template!=="modern"&&data.languages){section("Languages");paragraph(resumeCleanSkills(data.languages).join("  •  "),10)}
  const pages=doc.getPages();
  pages.forEach((p,i)=>{
    const label=`${resumePdfClean(data.name||"Resume")} - Resume`;
    p.drawText(label,{x:50,y:28,size:7.5,font:regular,color:template==="modern"&&i===0?C.softWhite:C.muted});
    const num=`${i+1} / ${pages.length}`;
    p.drawText(num,{x:PW-50-regular.widthOfTextAtSize(num,7.5),y:28,size:7.5,font:regular,color:C.muted});
  });
  doc.setTitle(`Resume - ${data.name||"Candidate"}`);
  doc.setAuthor(data.name||"1QTools");
  doc.setSubject(data.title||"Professional Resume");
  doc.setKeywords(skills);
  download(new Blob([await doc.save()],{type:"application/pdf"}),
    (data.name||"Resume").replace(/[^\w]+/g,"-").replace(/^-+|-+$/g,"")+"-Resume.pdf");
}

RENDER.resume=body=>{
  const templates=[
    ["modern","Modern","Sidebar design"],
    ["executive","Executive","Corporate header"],
    ["creative","Creative","Colourful header"],
    ["minimal","Minimal ATS","Clean & simple"],
  ];
  const accents=["#4338ca","#17365d","#0f766e","#9f1239","#334155","#b45309"];
  body.innerHTML=`
  <div class="resume-builder">
    <div class="resume-toolbar">
      <div>
        <div class="resume-ai-badge">✨ AI Resume Builder</div>
        <p>AI helps write and improve your resume. Choose a professional design, check the live A4 preview, then download the PDF.</p>
      </div>
      <div class="resume-scorebox">
        <div class="resume-score-num"><span id="r-score">0</span><small>/100</small></div>
        <div class="resume-score-label">Resume score</div>
        <div class="resume-scorebar"><i id="r-scorebar"></i></div>
      </div>
    </div>
    <div class="resume-layout">
      <section class="resume-editor" aria-label="Resume editor">
        <div class="resume-panel">
          <h3>1. Choose design</h3>
          <div class="resume-templates" id="r-templates">
            ${templates.map(([id,name,desc])=>`
              <button type="button" class="resume-template template-${id}" data-template="${id}">
                <span class="resume-template-art"><i></i><b></b><em></em></span>
                <strong>${name}</strong><small>${desc}</small>
              </button>`).join("")}
          </div>
          <label class="f">Accent colour</label>
          <div class="resume-accents" id="r-accents">
            ${accents.map(c=>`<button type="button" data-accent="${c}" style="--swatch:${c}" aria-label="Accent ${c}"></button>`).join("")}
            <input type="color" id="r-accent-custom" value="#4338ca" aria-label="Custom accent colour">
          </div>
        </div>

        <div class="resume-panel">
          <h3>2. Your details</h3>
          <div class="resume-fields">
            <div><label class="f">Full name *</label><input type="text" data-rf="name" placeholder="Your full name" autocomplete="name"></div>
            <div><label class="f">Job title *</label><input type="text" data-rf="title" placeholder="Software Developer / Hotel Manager"></div>
            <div><label class="f">Email</label><input type="email" data-rf="email" placeholder="you@example.com" autocomplete="email"></div>
            <div><label class="f">Phone / WhatsApp</label><input type="tel" data-rf="phone" placeholder="+91 98765 43210" autocomplete="tel"></div>
            <div><label class="f">City</label><input type="text" data-rf="city" placeholder="Srinagar, India"></div>
            <div><label class="f">Experience (years)</label><input type="text" data-rf="years" placeholder="e.g. 3"></div>
            <div class="full"><label class="f">LinkedIn / portfolio link</label><input type="text" data-rf="link" placeholder="linkedin.com/in/yourname"></div>
          </div>
        </div>

        <div class="resume-panel resume-ai-panel">
          <h3>🤖 3. AI assistant</h3>
          <p>Instant AI runs privately on your device. It improves only the details you provide — it does not invent jobs or achievements. Always review before sending.</p>
          <div class="btnrow resume-ai-actions">
            <button type="button" class="btn gold" id="r-ai-all">✨ AI Improve Everything</button>
            <button type="button" class="btn" id="r-ai-summary">Write Summary</button>
            <button type="button" class="btn" id="r-ai-skills">Suggest Skills</button>
            <button type="button" class="btn" id="r-ai-bullets">Improve Bullets</button>
          </div>
          <div id="r-ai-output" class="resume-ai-output" hidden></div>
          <label class="f">Job description (optional — AI keyword match)</label>
          <textarea id="r-job" class="resume-job" placeholder="Paste the job description here. AI will compare its keywords with your resume."></textarea>
          <div class="btnrow"><button type="button" class="btn ghost" id="r-match">🎯 Analyze Job Match</button></div>
          <div id="r-match-output" class="resume-ai-output" hidden></div>
        </div>

        <div class="resume-panel">
          <h3>4. Resume content</h3>
          <label class="f">Professional summary</label>
          <textarea data-rf="summary" class="resume-short" placeholder="2–4 lines about your experience, strengths and goal. Or tap AI Write Summary."></textarea>
          <label class="f">Skills (comma separated)</label>
          <textarea data-rf="skills" class="resume-skills" placeholder="Communication, MS Excel, Customer Service, Teamwork"></textarea>
          <label class="f">Experience</label>
          <textarea data-rf="exp" placeholder="Job Title — Company (2023–Present)&#10;• What you did and achieved&#10;• Add numbers where true, e.g. handled 40+ guests daily"></textarea>
          <label class="f">Education</label>
          <textarea data-rf="edu" class="resume-short" placeholder="Degree — Institute (Year)"></textarea>
          <label class="f">Projects &amp; certifications (optional)</label>
          <textarea data-rf="projects" class="resume-short" placeholder="Project / certificate name — what you built or learned"></textarea>
          <label class="f">Languages (optional)</label>
          <input type="text" data-rf="languages" placeholder="English, Hindi, Urdu">
        </div>

        <div class="resume-panel">
          <h3>✅ Professional checklist</h3>
          <div id="r-checklist" class="resume-checklist"></div>
        </div>
      </section>

      <section class="resume-preview-wrap" aria-label="Resume preview">
        <div class="resume-preview-head">
          <div><strong>Live A4 Preview</strong><span id="r-template-name">Modern template</span></div>
          <span class="resume-live-dot">● Live</span>
        </div>
        <div id="r-preview" class="resume-paper template-modern"></div>
        <p class="resume-note">Your draft auto-saves only on this device. PDF uses clean English text for maximum compatibility.</p>
        <div class="btnrow resume-download-row">
          <button type="button" class="btn gold" id="r-download">⬇ Download Designed PDF</button>
          <button type="button" class="btn ghost" id="r-sample">Load Sample</button>
          <button type="button" class="btn ghost" id="r-clear">Clear</button>
        </div>
      </section>
    </div>
  </div>`;

  const fieldEls={};
  body.querySelectorAll("[data-rf]").forEach(el=>fieldEls[el.dataset.rf]=el);
  let template="modern",accent="#4338ca",missingKeywords=[];
  const preview=body.querySelector("#r-preview");
  const aiOutput=body.querySelector("#r-ai-output");
  const matchOutput=body.querySelector("#r-match-output");
  const data=()=>{
    const out={};
    Object.entries(fieldEls).forEach(([k,el])=>out[k]=el.value.trim());
    return out;
  };
  const setField=(key,value)=>{if(fieldEls[key])fieldEls[key].value=value||""};
  const save=()=>{
    try{localStorage.setItem("quanttools-resume-v2",JSON.stringify({template,accent,fields:data(),
      job:body.querySelector("#r-job").value}))}catch(e){}
  };
  const linesHTML=text=>String(text||"").split(/\n/).map(s=>s.trim()).filter(Boolean).map(line=>{
    const bullet=/^[•\-*]\s*/.test(line),clean=line.replace(/^[•\-*]\s*/,"");
    if(bullet)return `<div class="rp-bullet"><span></span><p>${esc(clean)}</p></div>`;
    if(resumeIsHeading(clean))return `<h4>${esc(clean)}</h4>`;
    return `<p>${esc(clean)}</p>`;
  }).join("");
  const sectionHTML=(title,content,cls="")=>content?
    `<section class="rp-section ${cls}"><h3>${title}</h3>${content}</section>`:"";
  function refresh(){
    const d=data(),skills=resumeCleanSkills(d.skills),languages=resumeCleanSkills(d.languages);
    const name=d.name||"Your Name",title=d.title||"Your Job Title";
    const initials=name.split(/\s+/).slice(0,2).map(w=>w[0]||"").join("").toUpperCase()||"YN";
    const contact=[d.email,d.phone,d.city,d.link].filter(Boolean);
    const contactHTML=contact.length?contact.map(c=>`<span>${esc(c)}</span>`).join(""):`<span>email@example.com</span><span>+91 98765 43210</span><span>Your City</span>`;
    const skillsHTML=skills.length?`<div class="rp-skills">${skills.map(s=>`<span>${esc(s)}</span>`).join("")}</div>`:
      `<p class="rp-placeholder">Add your skills and AI will help you choose the best ones.</p>`;
    const sideSkills=skills.length?`<ul class="rp-side-list">${skills.map(s=>`<li>${esc(s)}</li>`).join("")}</ul>`:skillsHTML;
    preview.className="resume-paper template-"+template;
    preview.style.setProperty("--resume-accent",accent);
    preview.innerHTML=`
      <aside class="rp-sidebar">
        <div class="rp-avatar">${esc(initials)}</div>
        <h2>${esc(name)}</h2><p class="rp-side-title">${esc(title)}</p>
        <section class="rp-side-section"><h3>Contact</h3><div class="rp-side-contact">${contactHTML}</div></section>
        <section class="rp-side-section"><h3>Skills</h3>${sideSkills}</section>
        ${languages.length?`<section class="rp-side-section"><h3>Languages</h3><ul class="rp-side-list">${languages.map(s=>`<li>${esc(s)}</li>`).join("")}</ul></section>`:""}
      </aside>
      <div class="rp-main">
        <header class="rp-header">
          <div class="rp-avatar">${esc(initials)}</div>
          <div class="rp-identity"><h2>${esc(name)}</h2><p>${esc(title)}</p><div class="rp-contact">${contactHTML}</div></div>
        </header>
        ${sectionHTML("Professional Summary",d.summary?`<p>${esc(d.summary)}</p>`:
          `<p class="rp-placeholder">Your professional summary will appear here. Tap “AI Write Summary” to create one from your title and skills.</p>`)}
        ${sectionHTML("Skills",skillsHTML,"rp-main-skills")}
        ${sectionHTML("Experience",d.exp?linesHTML(d.exp):
          `<h4>Job Title — Company</h4><div class="rp-bullet"><span></span><p>Add your work, achievements and measurable results.</p></div>`)}
        ${sectionHTML("Education",d.edu?linesHTML(d.edu):`<p class="rp-placeholder">Degree — Institute (Year)</p>`)}
        ${d.projects?sectionHTML("Projects & Certifications",linesHTML(d.projects)):""}
        ${languages.length?sectionHTML("Languages",`<p>${esc(languages.join(" • "))}</p>`,"rp-main-languages"):""}
      </div>`;
    body.querySelector("#r-template-name").textContent=
      (templates.find(t=>t[0]===template)||templates[0])[1]+" template";
    body.querySelectorAll("[data-template]").forEach(b=>
      b.classList.toggle("active",b.dataset.template===template));
    body.querySelectorAll("[data-accent]").forEach(b=>
      b.classList.toggle("active",b.dataset.accent.toLowerCase()===accent.toLowerCase()));
    body.querySelector("#r-accent-custom").value=accent;
    const scored=resumeScore(d);
    body.querySelector("#r-score").textContent=scored.score;
    body.querySelector("#r-scorebar").style.width=scored.score+"%";
    body.querySelector("#r-checklist").innerHTML=scored.checks.map(c=>
      `<div class="${c.ok?"ok":"todo"}"><span>${c.ok?"✓":"○"}</span><div><strong>${esc(c.label)}</strong>${c.ok?"":`<small>${esc(c.tip)}</small>`}</div></div>`).join("");
    save();
  }
  function showAI(html){
    aiOutput.hidden=false;aiOutput.innerHTML=html;
  }
  function applySummary(){
    const d=data();
    if(!d.title&&!d.skills){toast("Add your job title or skills first");return false}
    setField("summary",resumeGenerateSummary(d));
    return true;
  }
  function showSkillSuggestions(){
    const d=data(),suggestions=resumeSuggestedSkills(d.title,d.skills);
    if(!suggestions.length){showAI("<strong>✅ Your skill list already covers the main suggestions for this role.</strong>");return}
    showAI(`<strong>✨ Suggested skills for ${esc(d.title||"your role")}</strong>
      <p>Tap only the skills you truly have:</p>
      <div class="resume-chiprow">${suggestions.map(s=>`<button type="button" data-add-skill="${esc(s)}">＋ ${esc(s)}</button>`).join("")}</div>`);
    aiOutput.querySelectorAll("[data-add-skill]").forEach(btn=>btn.onclick=()=>{
      const current=resumeCleanSkills(fieldEls.skills.value);
      if(!current.some(s=>s.toLowerCase()===btn.dataset.addSkill.toLowerCase()))
        current.push(btn.dataset.addSkill);
      setField("skills",current.join(", "));btn.remove();refresh();toast("Skill added ✓");
    });
  }
  function improveBullets(){
    const d=data();
    if(!d.exp){toast("Add your experience first");return false}
    setField("exp",resumeImproveExperience(d.exp));
    return true;
  }
  body.querySelector("#r-ai-summary").onclick=()=>{
    if(applySummary()){refresh();showAI("<strong>✅ Professional summary created.</strong><p>Review it and make sure every line is true for you.</p>");toast("AI summary ready ✓")}
  };
  body.querySelector("#r-ai-skills").onclick=showSkillSuggestions;
  body.querySelector("#r-ai-bullets").onclick=()=>{
    if(improveBullets()){refresh();showAI("<strong>✅ Experience bullets improved.</strong><p>Add true numbers where possible — for example guests handled, sales, rooms, customers or time saved.</p>");toast("Bullets improved ✓")}
  };
  body.querySelector("#r-ai-all").onclick=()=>{
    const d=data(),changes=[];
    if(!d.title&&!d.skills&&!d.exp){toast("Add your title, skills or experience first");return}
    const cleaned=resumeCleanSkills(d.skills);
    if(cleaned.length&&cleaned.join(", ")!==d.skills){setField("skills",cleaned.join(", "));changes.push("cleaned and organised your skills")}
    if(!d.summary||d.summary.length<140){
      if(applySummary())changes.push("wrote a professional summary");
    }else{
      setField("summary",resumeGrammar(d.summary));changes.push("polished your summary");
    }
    if(d.exp&&improveBullets())changes.push("rewrote experience as strong action bullets");
    if(d.edu)setField("edu",d.edu.split(/\n/).map(l=>resumeGrammar(l.replace(/\s+-\s+/g," — "))).join("\n"));
    if(d.projects)setField("projects",resumeImproveExperience(d.projects));
    refresh();
    const scored=resumeScore(data());
    const tips=scored.checks.filter(c=>!c.ok).slice(0,3).map(c=>`<li>${esc(c.tip)}</li>`).join("");
    showAI(`<strong>✨ AI improvement complete — score ${scored.score}/100</strong>
      <p>AI ${changes.length?changes.join(", "):"checked your resume"}.</p>
      ${tips?`<p><strong>Next improvements:</strong></p><ul>${tips}</ul>`:"<p>Your resume covers the professional checklist. Review it once before sending.</p>"}`);
    toast("AI resume improved ✓");
  };
  body.querySelector("#r-match").onclick=()=>{
    const jd=body.querySelector("#r-job").value.trim(),d=data();
    if(jd.length<60){toast("Paste a longer job description first");return}
    const resumeText=[d.title,d.summary,d.skills,d.exp,d.edu,d.projects].join(" ");
    const result=resumeKeywordMatch(jd,resumeText);
    missingKeywords=result.missing;
    matchOutput.hidden=false;
    matchOutput.innerHTML=`
      <strong>🎯 Job match: ${result.score}%</strong>
      <div class="resume-matchbar"><i style="width:${result.score}%"></i></div>
      ${result.matched.length?`<p><strong>Already matched:</strong></p><div class="resume-chiprow matched">${result.matched.map(s=>`<span>✓ ${esc(s)}</span>`).join("")}</div>`:""}
      ${result.missing.length?`<p><strong>Missing keywords:</strong> tap only those that are true for you.</p>
        <div class="resume-chiprow">${result.missing.map(s=>`<button type="button" data-add-keyword="${esc(s)}">＋ ${esc(s)}</button>`).join("")}</div>`:
        "<p>✅ Your resume already contains the main keywords from this job description.</p>"}`;
    matchOutput.querySelectorAll("[data-add-keyword]").forEach(btn=>btn.onclick=()=>{
      const current=resumeCleanSkills(fieldEls.skills.value);
      if(!current.some(s=>s.toLowerCase()===btn.dataset.addKeyword.toLowerCase()))
        current.push(btn.dataset.addKeyword);
      setField("skills",current.join(", "));refresh();body.querySelector("#r-match").click();toast("Keyword added to skills ✓");
    });
    save();
  };
  body.querySelector("#r-templates").addEventListener("click",e=>{
    const btn=e.target.closest("[data-template]");if(!btn)return;
    template=btn.dataset.template;refresh();
  });
  body.querySelector("#r-accents").addEventListener("click",e=>{
    const btn=e.target.closest("[data-accent]");if(!btn)return;
    accent=btn.dataset.accent;refresh();
  });
  body.querySelector("#r-accent-custom").addEventListener("input",e=>{accent=e.target.value;refresh()});
  Object.values(fieldEls).forEach(el=>el.addEventListener("input",refresh));
  body.querySelector("#r-job").addEventListener("input",save);
  body.querySelector("#r-sample").onclick=()=>{
    const sample={name:"Aarav Sharma",title:"Hotel Front Desk Executive",email:"aarav.sharma@example.com",
      phone:"+91 98765 43210",city:"Srinagar, India",years:"3",link:"linkedin.com/in/aaravsharma",
      summary:"",skills:"Guest Relations, Reservation Management, Billing, PMS, Complaint Handling, Communication, MS Excel, Upselling",
      exp:"Front Desk Executive — Lake View Hotel (2023–Present)\n• Responsible for check-in and check-out of 40+ guests daily\n• Handled guest complaints and maintained a 4.8-star service rating\n• Increased room upgrade sales by 18% through polite upselling\n• Coordinated with housekeeping to prepare rooms on time",
      edu:"Bachelor of Hotel Management — Institute of Hospitality (2022)",
      projects:"Customer Service Excellence Certificate — Hospitality Training Institute (2024)",
      languages:"English, Hindi, Urdu"};
    Object.entries(sample).forEach(([k,v])=>setField(k,v));
    applySummary();refresh();
    showAI("<strong>Sample loaded.</strong><p>This is demo data only — replace it with your own details before downloading.</p>");
    toast("Sample resume loaded ✓");
  };
  body.querySelector("#r-clear").onclick=()=>{
    if(!confirm("Clear this resume draft from this device?"))return;
    Object.values(fieldEls).forEach(el=>el.value="");
    body.querySelector("#r-job").value="";
    aiOutput.hidden=true;matchOutput.hidden=true;
    try{localStorage.removeItem("quanttools-resume-v2")}catch(e){}
    refresh();toast("Resume cleared ✓");
  };
  body.querySelector("#r-download").onclick=async()=>{
    const d=data();
    if(!d.name)return toast("Enter your full name first");
    const btn=body.querySelector("#r-download");
    btn.disabled=true;btn.textContent="Creating PDF…";
    try{
      await downloadDesignedResumePdf(d,template,accent);
      toast("Designed resume PDF downloaded ✓");
    }catch(e){toast(e.message||"Could not create the resume PDF")}
    btn.disabled=false;btn.textContent="⬇ Download Designed PDF";
  };
  try{
    const saved=JSON.parse(localStorage.getItem("quanttools-resume-v2")||"null");
    if(saved){
      if(templates.some(t=>t[0]===saved.template))template=saved.template;
      if(/^#[0-9a-f]{6}$/i.test(saved.accent||""))accent=saved.accent;
      Object.entries(saved.fields||{}).forEach(([k,v])=>setField(k,v));
      body.querySelector("#r-job").value=saved.job||"";
    }
  }catch(e){}
  refresh();
};
RENDER.signature=body=>{
  body.innerHTML=`
    <label class="f">Draw your signature</label>
    <canvas id="pad" width="900" height="320" style="width:100%;height:220px;background:#fff;border-radius:14px;touch-action:none;cursor:crosshair"></canvas>
    <div class="row"><div><label class="f">Ink color</label><input type="color" id="ink" value="#111827"></div>
    <div><label class="f">Pen size</label><input type="range" id="pen" min="2" max="10" value="4"></div></div>
    <div class="btnrow"><button class="btn ghost" id="clear">Clear</button>
    <button class="btn gold" id="dl-draw">⬇ Download Transparent PNG</button></div>
    <label class="f">Or type your name</label>
    <div class="row"><div style="flex:2"><input type="text" id="typed" placeholder="Your name"></div>
    <div><select id="style"><option value="'Segoe Script',cursive">Script</option>
    <option value="'Brush Script MT',cursive">Brush</option>
    <option value="Georgia,serif">Classic</option></select></div></div>
    <div id="typed-preview" style="background:#fff;color:#111827;border-radius:14px;padding:22px;margin-top:14px;text-align:center;font-size:44px;min-height:96px"></div>
    <div class="btnrow"><button class="btn" id="dl-typed">⬇ Download Typed Signature</button></div>`;
  const pad=body.querySelector("#pad"),x=pad.getContext("2d");
  let drawing=false,last=null,hasInk=false;
  const pos=e=>{const r=pad.getBoundingClientRect();
    return {x:(e.clientX-r.left)*pad.width/r.width,y:(e.clientY-r.top)*pad.height/r.height}};
  pad.addEventListener("pointerdown",e=>{drawing=true;last=pos(e);pad.setPointerCapture(e.pointerId)});
  pad.addEventListener("pointermove",e=>{
    if(!drawing)return;const p=pos(e);
    x.strokeStyle=body.querySelector("#ink").value;
    x.lineWidth=parseInt(body.querySelector("#pen").value,10);
    x.lineCap="round";x.lineJoin="round";
    x.beginPath();x.moveTo(last.x,last.y);x.lineTo(p.x,p.y);x.stroke();
    last=p;hasInk=true});
  ["pointerup","pointercancel"].forEach(ev=>pad.addEventListener(ev,()=>drawing=false));
  body.querySelector("#clear").onclick=()=>{x.clearRect(0,0,pad.width,pad.height);hasInk=false};
  body.querySelector("#dl-draw").onclick=async()=>{
    if(!hasInk)return toast("Draw your signature first");
    download(await canvasBlob(pad,"image/png"),"signature.png");toast("Signature downloaded ✓")};
  const typed=body.querySelector("#typed"),preview=body.querySelector("#typed-preview"),style=body.querySelector("#style");
  const refreshTyped=()=>{preview.textContent=typed.value;preview.style.fontFamily=style.value};
  typed.addEventListener("input",refreshTyped);style.addEventListener("change",refreshTyped);
  body.querySelector("#dl-typed").onclick=async()=>{
    if(!typed.value.trim())return toast("Type your name first");
    const c=document.createElement("canvas");c.width=1000;c.height=300;
    const cx=c.getContext("2d");cx.fillStyle="#111827";cx.textAlign="center";cx.textBaseline="middle";
    let size=110;cx.font=`${size}px ${style.value}`;
    while(cx.measureText(typed.value).width>920&&size>24){size-=6;cx.font=`${size}px ${style.value}`}
    cx.fillText(typed.value,500,150);
    download(await canvasBlob(c,"image/png"),"signature.png");toast("Signature downloaded ✓")};
};

/* ---------- barcode / OCR / speech ---------- */
RENDER.barcode=body=>{
  body.innerHTML=`
    <label class="f">Barcode content</label><input type="text" id="content" value="1QUANT-2026" placeholder="Text or number">
    <div class="row"><div><label class="f">Format</label><select id="format">
      <option value="CODE128">Code 128 — any text</option>
      <option value="EAN13">EAN-13 — 12 or 13 digits</option>
      <option value="CODE39">Code 39 — A–Z, 0–9, -</option>
      <option value="UPC">UPC-A — 11 or 12 digits</option></select></div>
    <div><label class="f">Bar height</label><input type="range" id="height" min="50" max="180" value="100"></div></div>
    <div class="qrbox"><svg id="barcode"></svg></div>
    <div class="result" id="out" hidden></div>
    <div class="btnrow"><button class="btn gold" id="dl-png">⬇ Download PNG</button>
    <button class="btn ghost" id="dl-svg">⬇ Download SVG</button></div>`;
  const out=body.querySelector("#out");
  let valid=false;
  const draw=async()=>{
    try{
      await loadScript("https://cdn.jsdelivr.net/npm/jsbarcode@3.12.1/dist/JsBarcode.all.min.js");
      const content=body.querySelector("#content").value.trim();
      if(!content)throw new Error("Enter barcode content");
      window.JsBarcode(body.querySelector("#barcode"),content,{
        format:body.querySelector("#format").value,
        height:parseInt(body.querySelector("#height").value,10),
        width:2.4,displayValue:true,fontSize:18,margin:14,background:"#ffffff",lineColor:"#111111"});
      valid=true;out.hidden=true;
    }catch(e){valid=false;out.hidden=false;
      out.innerHTML="❌ "+esc(e.message||"This content is not valid for the selected format.")}};
  body.querySelectorAll("input,select").forEach(i=>i.addEventListener("input",draw));
  draw();
  body.querySelector("#dl-svg").onclick=()=>{
    if(!valid)return toast("Fix the barcode content first");
    const svg=new XMLSerializer().serializeToString(body.querySelector("#barcode"));
    download(new Blob([svg],{type:"image/svg+xml"}),"barcode.svg");toast("Barcode SVG downloaded ✓")};
  body.querySelector("#dl-png").onclick=async()=>{
    if(!valid)return toast("Fix the barcode content first");
    const svg=body.querySelector("#barcode");
    const xml=new XMLSerializer().serializeToString(svg);
    const img=new Image();
    img.onload=async()=>{
      const c=document.createElement("canvas");
      c.width=img.naturalWidth*2;c.height=img.naturalHeight*2;
      const x=c.getContext("2d");x.fillStyle="#fff";x.fillRect(0,0,c.width,c.height);
      x.drawImage(img,0,0,c.width,c.height);
      download(await canvasBlob(c,"image/png"),"barcode.png");toast("Barcode PNG downloaded ✓")};
    img.onerror=()=>toast("Could not create PNG — download SVG instead");
    img.src="data:image/svg+xml;charset=utf-8,"+encodeURIComponent(xml)};
};
RENDER.ocr=body=>imageTool(body,`
  <label class="f">Text language</label><select id="lang">
    <option value="eng">English</option>
    <option value="eng+hin">English + Hindi</option>
    <option value="hin">Hindi</option></select>
  <div class="btnrow"><button class="btn gold" id="go">🔎 Extract Text</button></div>
  <div class="result" id="prog" hidden></div>
  <label class="f">Extracted text</label>
  <textarea id="out" placeholder="Extracted text will appear here…"></textarea>
  <div class="btnrow"><button class="btn" id="copy">📋 Copy Text</button>
  <button class="btn ghost" id="dl">⬇ Download .txt</button></div>`,
  (w,img,file)=>{
    const prog=w.querySelector("#prog"),out=w.querySelector("#out"),go=w.querySelector("#go");
    go.onclick=async()=>{
      go.disabled=true;prog.hidden=false;prog.textContent="Loading OCR engine (first time only)…";
      try{
        await loadScript("https://cdn.jsdelivr.net/npm/tesseract.js@5.1.1/dist/tesseract.min.js");
        if(!window.Tesseract)throw new Error("OCR engine failed to load");
        const result=await window.Tesseract.recognize(file,w.querySelector("#lang").value,{
          logger:m=>{if(m.status==="recognizing text")
            prog.innerHTML=`Reading text… <b>${Math.round((m.progress||0)*100)}%</b>`}});
        out.value=(result.data.text||"").trim();
        prog.innerHTML=out.value?"✅ Text extracted. Check it before using — OCR can make mistakes.":
          "No readable text found. Try a clearer, straight, well-lit image.";
        if(out.value)toast("Text extracted ✓");
      }catch(e){prog.innerHTML="❌ "+esc(e.message||"OCR failed. Check your internet and try again.")}
      go.disabled=false};
    w.querySelector("#copy").onclick=()=>out.value?copyText(out.value,"Text copied"):toast("Extract text first");
    w.querySelector("#dl").onclick=()=>{
      if(!out.value)return toast("Extract text first");
      download(new Blob([out.value],{type:"text/plain"}),baseName(file.name)+"-text.txt");toast("Downloaded ✓")};
  });
RENDER.speech2text=body=>{
  const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
  body.innerHTML=`
    <p style="color:var(--muted);line-height:1.6">Tap Start and speak. Works best in Chrome. Depending on your browser, speech recognition may use its online speech service.</p>
    <label class="f">Language</label><select id="lang">
      <option value="en-IN">English (India)</option>
      <option value="hi-IN">Hindi</option>
      <option value="ur-PK">Urdu</option>
      <option value="en-US">English (US)</option></select>
    <div class="kv"><div><b id="state">${SR?"Ready":"Not supported"}</b><span>Status</span></div>
    <div><b id="words">0</b><span>Words</span></div></div>
    <label class="f">Your text</label>
    <textarea id="out" placeholder="Your spoken words will appear here. You can also type or edit…"></textarea>
    <div class="btnrow"><button class="btn gold" id="start" ${SR?"":"disabled"}>🎙️ Start Listening</button>
    <button class="btn ghost" id="stop" disabled>⏹ Stop</button></div>
    <div class="btnrow"><button class="btn" id="copy">📋 Copy Text</button>
    <button class="btn ghost" id="dl">⬇ Download .txt</button>
    <button class="btn ghost" id="clear">Clear</button></div>
    ${SR?"":`<div class="result">❌ Speech recognition is not supported in this browser. Please open this page in Chrome.</div>`}`;
  const out=body.querySelector("#out"),state=body.querySelector("#state");
  const startBtn=body.querySelector("#start"),stopBtn=body.querySelector("#stop");
  const count=()=>body.querySelector("#words").textContent=
    out.value.trim()?out.value.trim().split(/\s+/).length:0;
  out.addEventListener("input",count);
  let rec=null,baseText="";
  if(SR){
    startBtn.onclick=()=>{
      rec=new SR();
      rec.lang=body.querySelector("#lang").value;
      rec.continuous=true;rec.interimResults=true;
      baseText=out.value?out.value.replace(/\s+$/,"")+" ":"";
      rec.onresult=e=>{
        let finalText="",interim="";
        for(let i=e.resultIndex;i<e.results.length;i++){
          if(e.results[i].isFinal)finalText+=e.results[i][0].transcript;
          else interim+=e.results[i][0].transcript}
        if(finalText)baseText+=finalText.trim()+" ";
        out.value=baseText+interim;count()};
      rec.onerror=e=>{
        state.textContent="Ready";startBtn.disabled=false;stopBtn.disabled=true;
        toast(e.error==="not-allowed"?"Microphone permission was denied":"Speech error: "+e.error)};
      rec.onend=()=>{state.textContent="Ready";startBtn.disabled=false;stopBtn.disabled=true};
      try{rec.start();state.textContent="Listening…";startBtn.disabled=true;stopBtn.disabled=false}
      catch(e){toast("Could not start speech recognition")}};
    stopBtn.onclick=()=>{if(rec)rec.stop()};
  }
  body.querySelector("#copy").onclick=()=>out.value?copyText(out.value,"Text copied"):toast("Speak or type something first");
  body.querySelector("#dl").onclick=()=>{
    if(!out.value)return toast("Speak or type something first");
    download(new Blob([out.value],{type:"text/plain"}),"speech-to-text.txt");toast("Downloaded ✓")};
  body.querySelector("#clear").onclick=()=>{out.value="";baseText="";count()};
};


/* ---------- AI Chat (on-device assistant + optional real AI model) ---------- */
/*CHAT-BRAIN-START*/
function chatMath(expr){
  const s=expr.replace(/,/g,"").replace(/×/g,"*").replace(/÷/g,"/").replace(/\^/g,"**");
  if(!/^[\d\s.+\-*/%()]+$/.test(s)||!/\d/.test(s))return null;
  const tokens=s.match(/\d+(?:\.\d+)?|\*\*|[+\-*/%()]/g);if(!tokens)return null;
  let i=0;
  const peek=()=>tokens[i],next=()=>tokens[i++];
  function parseExpr(){let v=parseTerm();while(peek()==="+"||peek()==="-"){const op=next();const r=parseTerm();v=op==="+"?v+r:v-r}return v}
  function parseTerm(){let v=parseFactor();while(["*","/","%"].includes(peek())){const op=next();const r=parseFactor();
    if((op==="/"||op==="%")&&r===0)throw new Error("div0");v=op==="*"?v*r:op==="/"?v/r:v%r}return v}
  function parseFactor(){let v=parseUnary();while(peek()==="**"){next();v=Math.pow(v,parseUnary())}return v}
  function parseUnary(){if(peek()==="-"){next();return -parseUnary()}if(peek()==="+"){next();return parseUnary()}return parseAtom()}
  function parseAtom(){const t=next();if(t==="("){const v=parseExpr();if(next()!==")")throw new Error("paren");return v}
    const n=parseFloat(t);if(isNaN(n))throw new Error("num");return n}
  try{const v=parseExpr();if(i<tokens.length||!isFinite(v))return null;return v}catch(e){return null}
}
const chatNum=n=>Number.isInteger(n)?n.toLocaleString("en-IN"):parseFloat(n.toFixed(4)).toLocaleString("en-IN",{maximumFractionDigits:4});
const chatMoney=n=>"₹"+Math.round(n).toLocaleString("en-IN");
function chatSummarize(text,count){
  const sentences=text.match(/[^.!?]+[.!?]+/g)||[];
  if(sentences.length<3)return null;
  const freq=wordFreq(text),maxF=Math.max(...Object.values(freq),1);
  const scored=sentences.map((s,i)=>{
    const words=s.toLowerCase().match(/[a-z][a-z'-]{2,}/g)||[];
    let score=words.reduce((sum,w)=>sum+(freq[w]||0)/maxF,0)/Math.max(6,words.length);
    if(i<2)score*=1.25;if(/\d/.test(s))score*=1.1;
    return{s:s.trim(),i,score}});
  return scored.sort((a,b)=>b.score-a.score).slice(0,Math.min(count||3,sentences.length))
    .sort((a,b)=>a.i-b.i).map(p=>p.s).join(" ");
}
function chatGrammar(t){
  return t.replace(/[ \t]{2,}/g," ").replace(/\s+([,.!?;:])/g,"$1")
    .replace(/([,.!?;:])([A-Za-z])/g,"$1 $2").replace(/\b(\w+)(\s+\1\b)+/gi,"$1")
    .replace(/\bi\b/g,"I")
    .replace(/(^\s*[a-z])|([.!?]\s+[a-z])/g,m=>m.toUpperCase())
    .replace(/\b(dont|cant|wont|isnt|didnt|doesnt|havent|wasnt|werent|shouldnt|couldnt|wouldnt|teh|recieve|adress|seperate|occured|definately|becuase|freind|tommorrow|yestarday|happend|finaly|realy)\b/gi,
      m=>({dont:"don't",cant:"can't",wont:"won't",isnt:"isn't",didnt:"didn't",doesnt:"doesn't",havent:"haven't",
        wasnt:"wasn't",werent:"weren't",shouldnt:"shouldn't",couldnt:"couldn't",wouldnt:"wouldn't",teh:"the",
        recieve:"receive",adress:"address",seperate:"separate",occured:"occurred",definately:"definitely",
        becuase:"because",freind:"friend",tommorrow:"tomorrow",yestarday:"yesterday",happend:"happened",
        finaly:"finally",realy:"really"}[m.toLowerCase()]));
}
const CHAT_EXPLAIN={
  "ai":"**Artificial Intelligence (AI)** means software that can learn patterns from data and do tasks like understanding text, recognising images and generating answers. Examples: chatbots, background removers and recommendation systems.",
  "seo":"**SEO (Search Engine Optimisation)** means improving a website so it appears higher on Google. The basics: useful content, the right keywords in titles and headings, fast loading, mobile-friendly design and good links from other sites.",
  "gst":"**GST (Goods and Services Tax)** is India's indirect tax on goods and services. Common slabs are 5%, 12%, 18% and 28%. For sales inside one state it splits into CGST + SGST; between states it is IGST. Try our [GST Calculator](#/tool/gst).",
  "emi":"**EMI (Equated Monthly Instalment)** is the fixed monthly payment for a loan, covering principal + interest. Higher loan, higher interest rate or shorter time means a bigger EMI. Try our [EMI Calculator](#/tool/emi).",
  "website":"A **website** is a collection of pages on the internet under one domain name (like 1quant.dev). It needs a domain, hosting (a server) and the pages themselves, built with HTML, CSS and JavaScript or a framework.",
  "marketing":"**Marketing** means reaching the right people with the right message so they buy. For a small business the highest-return channels are usually Google search, Instagram/WhatsApp, and happy-customer referrals.",
  "hotel pms":"A **Hotel PMS (Property Management System)** is software hotels use to manage rooms, reservations, check-in/check-out, billing and housekeeping in one place — like StayNexa by 1QUANT.",
  "qr code":"A **QR code** is a square barcode a phone camera can scan to open a link, pay via UPI, join Wi-Fi or read text. Make one free with our [QR Code Generator](#/tool/qr).",
  "password":"A **strong password** is long (16+ characters), unique for every account, and mixes letters, numbers and symbols. Generate one with our [Password Generator](#/tool/password) and store it in a password manager.",
  "upi":"**UPI (Unified Payments Interface)** is India's instant payment system. You pay using a UPI ID or by scanning a QR code from apps like PhonePe, Google Pay or Paytm — money moves bank-to-bank in seconds.",
  "invoice":"An **invoice** is a bill a seller gives a buyer listing items, quantities, tax (GST) and the total due. Create one free with our [Invoice Generator](#/tool/invoice).",
  "resume":"A **resume** is a one-page summary of your skills, experience and education for a job application. Keep it clean, measurable and honest. Build one with our [AI Resume Builder](#/tool/resume) — AI summary, skill suggestions, professional templates and designed PDF.",
};
const CHAT_JOKES=[
  "Why do programmers prefer dark mode? Because light attracts bugs. 🐛",
  "Why did the smartphone go to the doctor? It had too many apps and not enough storage. 📱",
  "What do you call a hotel with great Wi-Fi? A five-star connection. ⭐",
  "Why don't scientists trust atoms? Because they make up everything. ⚛️",
  "I told my computer I needed a break. Now it won't stop sending me KitKat ads. 🍫",
];
function chatReply(raw){
  const text=raw.trim(),low=text.toLowerCase().replace(/[?!.\s]+$/,"");
  const has=(...ws)=>ws.some(w=>low.includes(w));
  /* greetings / identity / help */
  if(/^(hi|hello|hey|namaste|salam|assalam|hii+|yo)\b/.test(low))
    return "Hello! 👋 I'm the **1QTools AI assistant**, running privately on your device.\n\nI can:\n• Answer questions and explain topics\n• Write emails, applications, captions and messages\n• Calculate — maths, GST, EMI, BMI, percentages\n• Summarize or fix grammar of your text\n• Suggest business ideas\n\nTry a suggestion below, or tap **Load AI Model** for a real on-device language model.";
  if(has("who are you","your name","tum kaun","aap kaun"))
    return "I'm the **1QTools AI assistant** by **1QUANT**. I run on your device, so your chat stays private. Ask me to write, calculate, summarize or explain something.";
  if(has("what can you do","help me","your features","kya kar sakte"))
    return "Here's what I can do:\n\n• **Write** — \"Write an email for leave\", \"Instagram caption for a hotel\"\n• **Calculate** — \"18% GST on 10000\", \"EMI for 5 lakh loan at 10% for 5 years\", \"1250 + 340 * 2\"\n• **Summarize** — \"Summarize:\" followed by long text\n• **Fix grammar** — \"Fix grammar: i dont has teh time\"\n• **Explain** — \"What is SEO?\", \"Explain GST\"\n• **Ideas** — \"Business ideas for a small hotel\"\n• **Tools** — \"I want to compress an image\"\n\nFor open-ended chat, tap **Load AI Model** — a real AI model then runs fully on your device.";
  if(has("thank","shukriya","dhanyavad"))return "You're welcome! 😊 Anything else I can help with?";
  if(has("bye","goodbye","allah hafiz"))return "Goodbye! 👋 Come back anytime — 1QTools is always free.";
  if(has("joke","funny"))return CHAT_JOKES[Math.floor(Math.random()*CHAT_JOKES.length)];
  if(has("motivat","inspire","sad","tired","give up"))
    return "Remember: every big product started as one small step taken on an ordinary day. 💪\n\nDo the next small thing, not everything. One page, one call, one improvement — momentum beats motivation.";
  if(has("time now","current time","what time"))
    return "The time on your device is **"+new Date().toLocaleTimeString("en-IN",{hour:"numeric",minute:"2-digit"})+"**.";
  if(has("today date","date today","what is the date","aaj ki date"))
    return "Today is **"+new Date().toLocaleDateString("en-IN",{weekday:"long",day:"numeric",month:"long",year:"numeric"})+"**.";
  /* tool finder */
  const toolHints=[["compress image","compress"],["resize image","resize"],["background","bgremove"],
    ["merge pdf","pdfmerge"],["split pdf","pdfsplit"],["qr code","qr"],["barcode","barcode"],
    ["invoice","invoice"],["resume","resume"],["meme","meme"],["gif","gifmaker"],["ocr","ocr"],
    ["signature","signature"],["password","password"],["video compress","videocompress"],
    ["audio trim","audiotrim"],["speech to text","speech2text"]];
  if(has("i want to","i need to","how to","tool for","which tool")){
    for(const[k,id]of toolHints)if(low.includes(k)){const t=byId(id);
      return `Use our free **${t.name}** tool: [Open ${t.name}](#/tool/${id})\n\n${t.desc} It runs in your browser — your file is never uploaded.`}}
  /* summarize / grammar */
  const sumMatch=text.match(/^(summar(?:ize|ise|y)|tldr)\s*[:\-]?\s*([\s\S]+)$/i);
  if(sumMatch){const s=chatSummarize(sumMatch[2],3);
    return s?"**Summary:**\n\n"+s:"Please paste a longer text (at least 3 sentences) after \"Summarize:\" and I'll pick the most important points."}
  const gramMatch=text.match(/^(fix grammar|correct grammar|grammar fix|correct this)\s*[:\-]?\s*([\s\S]+)$/i);
  if(gramMatch){const fixed=chatGrammar(gramMatch[2].trim());
    return "**Corrected text:**\n\n"+fixed+(fixed===gramMatch[2].trim()?"\n\n(No common mistakes found.)":"")}
  if(text.split(/\s+/).length>70){const s=chatSummarize(text,3);
    if(s)return "That's a long text — here's a quick **summary**:\n\n"+s+"\n\nWant grammar fixing or keywords instead? Say \"Fix grammar:\" or open the [AI Keyword Extractor](#/tool/keywords)."}
  /* calculators */
  let m;
  if(m=low.match(/(\d+(?:\.\d+)?)\s*(?:%|percent)\s+of\s+([\d,]+(?:\.\d+)?)/)){
    const p=+m[1],n=+m[2].replace(/,/g,"");
    return `**${p}% of ${chatNum(n)} = ${chatNum(p/100*n)}**`;}
  if(has("gst")&&(m=low.match(/([\d,]+(?:\.\d+)?)/g))&&m.length>=1){
    const nums=m.map(x=>+x.replace(/,/g,""));
    const rate=nums.find(n=>[5,12,18,28].includes(n))||18;
    const amount=nums.find(n=>n!==rate)||nums[0];
    if(amount&&amount!==rate){const tax=amount*rate/100;
      return `**GST calculation**\n\nAmount: ${chatMoney(amount)}\nGST (${rate}%): ${chatMoney(tax)} (CGST ${chatMoney(tax/2)} + SGST ${chatMoney(tax/2)})\n**Total: ${chatMoney(amount+tax)}**\n\nMore options in the [GST Calculator](#/tool/gst).`}}
  if(has("emi","loan")&&(m=low.match(/([\d,]+(?:\.\d+)?)\s*(lakh|lac|crore|k)?/g))){
    const vals=[...low.matchAll(/([\d,]+(?:\.\d+)?)\s*(lakh|lac|crore|thousand|k)?/g)]
      .map(x=>+x[1].replace(/,/g,"")*({lakh:1e5,lac:1e5,crore:1e7,thousand:1e3,k:1e3}[x[2]]||1));
    const principal=Math.max(...vals);
    const rateM=low.match(/(\d+(?:\.\d+)?)\s*(?:%|percent)/);
    const yearM=low.match(/(\d+(?:\.\d+)?)\s*(?:years?|yrs?)/);
    const monthM=low.match(/(\d+)\s*(?:months?|mahine)/);
    const rate=rateM?+rateM[1]:10,months=monthM?+monthM[1]:(yearM?Math.round(+yearM[1]*12):60);
    if(principal>1000&&months>0){const r=rate/1200;
      const emi=principal*r*Math.pow(1+r,months)/(Math.pow(1+r,months)-1);
      return `**EMI calculation**\n\nLoan: ${chatMoney(principal)} at ${rate}% for ${months} months\n**Monthly EMI: ${chatMoney(emi)}**\nTotal interest: ${chatMoney(emi*months-principal)}\nTotal payment: ${chatMoney(emi*months)}\n\nTry other values in the [EMI Calculator](#/tool/emi).`}}
  if(has("bmi")&&(m=low.match(/([\d.]+)\s*(?:kg|kilo)/))&&(low.match(/([\d.]+)\s*(?:cm|feet|ft|inch)/))){
    const weight=+m[1];const hm=low.match(/([\d.]+)\s*(cm|feet|ft|inch)/);
    let heightM=+hm[1];if(hm[2]==="cm")heightM/=100;if(hm[2]==="feet"||hm[2]==="ft")heightM*=0.3048;if(hm[2]==="inch")heightM*=0.0254;
    const bmi=weight/(heightM*heightM);
    const cat=bmi<18.5?"Underweight":bmi<25?"Normal ✅":bmi<30?"Overweight":"Obese";
    return `Your **BMI is ${bmi.toFixed(1)}** (${cat}) for ${weight} kg and ${heightM.toFixed(2)} m height.`;}
  /* password / uuid / slug */
  if(has("generate password","strong password","new password")){
    const chars="ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz23456789!@#$%&*?";
    let pw="";const arr=new Uint32Array(16);crypto.getRandomValues(arr);
    arr.forEach(n=>pw+=chars[n%chars.length]);
    return "Here's a strong 16-character password:\n\n`"+pw+"`\n\nDon't reuse it anywhere. More options in the [Password Generator](#/tool/password).";}
  if(has("uuid","guid"))return "Here's a fresh UUID:\n\n`"+(crypto.randomUUID?crypto.randomUUID():"xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g,c=>{const r=Math.random()*16|0;return(c==="x"?r:(r&0x3|0x8)).toString(16)}))+"`";
  const slugMatch=text.match(/slug\s*(?:for|of|:)?\s+(.+)/i);
  if(slugMatch)return "URL slug:\n\n`"+slugMatch[1].toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g,"").replace(/[^a-z0-9]+/g,"-").replace(/^-+|-+$/g,"")+"`";
  /* writing help */
  const topic=(re)=>{const x=text.match(re);return x?x[1].trim().replace(/[?.!]+$/,""):""};
  if(has("write an email","write email","email for","email to")){
    const forWhat=topic(/email (?:for|to|about)\s+(.+)/i)||"your request";
    return `Here's a professional email draft for **${forWhat}**:\n\n**Subject:** Regarding ${forWhat}\n\nDear Sir/Madam,\n\nI hope you are well. I am writing regarding ${forWhat}. I would be grateful if you could look into this at your convenience and let me know the next steps.\n\nThank you for your time and support.\n\nKind regards,\n[Your Name]\n[Your Phone Number]\n\nWant it shorter, more formal, or for a specific person? Tell me the details and I'll refine it.`;}
  if(has("application for","write an application","leave application")){
    const forWhat=topic(/application (?:for|to)\s+(.+)/i)||"leave";
    return `**Application for ${forWhat}**\n\nTo,\nThe Manager,\n[Company / School Name]\n\nSubject: Application for ${forWhat}\n\nRespected Sir/Madam,\n\nWith due respect, I request you to kindly grant me ${forWhat}. I assure you that my pending work will be completed on time and there will be no inconvenience caused.\n\nI shall be thankful to you for your kind consideration.\n\nYours faithfully,\n[Your Name]\n[Date]`;}
  if(has("caption")){
    const forWhat=topic(/caption (?:for|on|about)\s+(.+)/i)||"your post";
    return `Here are caption ideas for **${forWhat}**:\n\n1. ✨ ${forWhat} — small moments, big memories.\n2. Good vibes only. 💫 #${forWhat.replace(/[^a-z0-9]+/gi,"")} #InstaDaily\n3. Chasing dreams, one day at a time. 🚀\n4. Less perfection, more authenticity. ❤️\n5. This is your sign to start today. 🔥\n\nTell me the mood (funny, professional, romantic) and I'll write more.`;}
  if(has("business idea","startup idea","business ideas")){
    const forWhat=topic(/(?:ideas? (?:for|in))\s+(.+)/i)||"a small business";
    return `**Business ideas for ${forWhat}:**\n\n1. **Go digital first** — a simple website + Google Business profile + WhatsApp ordering brings customers at almost zero cost.\n2. **Subscription / membership** — monthly plans turn one-time buyers into predictable income.\n3. **Bundle offers** — combine your best items into packages with a small discount to raise order value.\n4. **Local partnerships** — tie up with nearby businesses and refer customers to each other.\n5. **Content marketing** — short helpful videos/reels build trust faster than ads.\n\nWant a detailed plan for one of these? Tell me your budget and city.`;}
  if(has("birthday wish","wish birthday")){
    const who=topic(/(?:for|to)\s+(.+)/i);
    return `🎂 Happy Birthday${who?" "+who:""}! Wishing you a year full of health, success and happiness. May all your dreams come true. Enjoy your special day! 🎉`;}
  if(has("essay on","write an essay","paragraph on")){
    const forWhat=topic(/(?:essay|paragraph) on\s+(.+)/i)||"the topic";
    const title=forWhat.replace(/\b\w/g,c=>c.toUpperCase());
    return `**${title}**\n\n${title} is an important topic in our daily life. It affects people of all ages and backgrounds, and understanding it helps us make better decisions. With awareness, discipline and consistent effort, we can gain its benefits and avoid its problems.\n\nIn conclusion, ${forWhat} deserves our attention and positive action. Small steps taken today can create a big difference tomorrow.\n\nWant a longer essay (200/500 words) or one for school level? Tell me the length.`;}
  if(has("whatsapp message","message for","write a message")){
    const forWhat=topic(/(?:message (?:for|to|about))\s+(.+)/i)||"your customer";
    return `Here's a polite message for **${forWhat}**:\n\nHello! 👋 Hope you're doing well. This is regarding ${forWhat}. Please let me know a convenient time to discuss. Thank you!\n\nWant it in Hindi/Hinglish style or more formal? Just say so.`;}
  /* explain */
  const explainMatch=low.match(/(?:what is|what's|explain|meaning of|define)\s+(?:an?\s+|the\s+)?([a-z ]+?)(?:\?|$)/);
  if(explainMatch){const key=explainMatch[1].trim();
    for(const k in CHAT_EXPLAIN)if(key.includes(k)||k.includes(key))return CHAT_EXPLAIN[k];}
  /* maths last (plain expression) */
  const expr=text.replace(/^(what is|calculate|solve|compute|kitna hota hai)\s+/i,"").replace(/[=?]+$/,"").trim();
  if(/^[\d\s.+\-*/%()×÷^,]+$/.test(expr)&&/\d\s*[-+*/%×÷^]\s*\d/.test(expr)){
    const v=chatMath(expr);
    if(v!==null)return `**${expr} = ${chatNum(v)}**`;}
  /* fallback */
  return "I can help with that best if you give me a little more detail. 🙂\n\nYou can ask me to:\n• **Write** — \"Write an email for leave\"\n• **Calculate** — \"18% GST on 10000\" or \"EMI for 5 lakh at 10% for 5 years\"\n• **Explain** — \"What is SEO?\"\n• **Summarize / fix grammar** — paste your text after \"Summarize:\" or \"Fix grammar:\"\n\nOr tap **Load AI Model** above for open-ended AI chat that runs fully on your device.";
}
/*CHAT-BRAIN-END*/
let chatModel=null,chatModelLoading=false;
function chatFormat(t){
  return esc(t)
    .replace(/\[([^\]]+)\]\((#\/tool\/[\w-]+)\)/g,'<a href="$2">$1</a>')
    .replace(/\*\*([^*]+)\*\*/g,"<strong>$1</strong>")
    .replace(/`([^`]+)`/g,"<code>$1</code>")
    .replace(/\n/g,"<br>");
}

/* ---------- backlink generator ---------- */
RENDER.backlink=body=>{
  body.innerHTML=`
    <p style="color:var(--muted);line-height:1.65;margin-top:0">Enter your website URL and tap <b>✨ AI Auto Fill</b> — it fetches the public website details and fills the form. Then get <b>direct free submit links</b> (no Google search), a ready-to-paste listing for each site, HTML/Markdown/BBCode snippets, anchor text, guest-post pitches and outreach emails.</p>
    <div class="row">
      <div><label class="f" for="bl-url">Your website URL</label><div class="backlink-url-row"><input type="text" id="bl-url" placeholder="https://yourwebsite.com" autocomplete="url" inputmode="url" autocapitalize="none" autocorrect="off" spellcheck="false" enterkeyhint="go"><button type="button" class="btn gold backlink-ai-btn" id="bl-autofill">✨ AI Auto Fill</button></div><small class="backlink-ai-note">Paste the URL and tap AI Auto Fill. Brand, keyword, niche, location and description will be fetched from the public website.</small><div class="backlink-ai-status" id="bl-ai-status" aria-live="polite" hidden></div></div>
      <div><label class="f" for="bl-brand">Brand / website name</label><input type="text" id="bl-brand" placeholder="Your Brand"></div>
    </div>
    <div class="row">
      <div><label class="f" for="bl-keyword">Main keyword / service</label><input type="text" id="bl-keyword" placeholder="e.g. hotel management software"></div>
      <div><label class="f" for="bl-niche">Niche / category</label><input type="text" id="bl-niche" placeholder="e.g. hotels, software, Kashmir products"></div>
    </div>
    <div class="row">
      <div><label class="f" for="bl-location">Location (optional)</label><input type="text" id="bl-location" placeholder="e.g. India, Srinagar, worldwide"></div>
      <div><label class="f" for="bl-campaign">Campaign name (optional)</label><input type="text" id="bl-campaign" placeholder="e.g. launch-2026"></div>
    </div>
    <label class="f" for="bl-desc">Short website description</label>
    <textarea id="bl-desc" placeholder="What does your website offer, and who is it for?"></textarea>
    <div class="btnrow"><button class="btn gold" id="bl-generate">🔗 Generate Backlinks</button>
    <button class="btn ghost" id="bl-sample">Use Sample</button></div>
    <div class="result" id="bl-status" aria-live="polite">Paste your website URL and tap ✨ AI Auto Fill, or fill the details manually.</div>
    <div id="bl-output"></div>`;

  const q=s=>body.querySelector(s);
  const clean=s=>String(s||"").replace(/\s+/g," ").trim();
  const titleCase=s=>clean(s).replace(/\b\w/g,c=>c.toUpperCase());
  const csvCell=s=>'"'+String(s).replace(/"/g,'""')+'"';
  let generated=null;

  function normalizeURL(raw){
    let value=clean(raw);
    if(!value)throw new Error("Enter your website URL first.");
    if(!/^https?:\/\//i.test(value))value="https://"+value;
    const url=new URL(value);
    if(!/^(https?:)$/.test(url.protocol)||!url.hostname.includes("."))throw new Error("Enter a valid public website URL.");
    url.hash="";
    return url;
  }
  function copyBlock(title,text){
    return `<section class="backlink-card"><div class="backlink-card-head"><h3>${esc(title)}</h3>
      <button type="button" class="btn ghost backlink-copy" data-copy="${esc(text)}">Copy</button></div>
      <textarea readonly aria-label="${esc(title)}">${esc(text)}</textarea></section>`;
  }

  let autoFilling=false;
  async function autoFill(){
    if(autoFilling)return;
    const btn=q("#bl-autofill");
    const original=btn.innerHTML;
    const setStatus=(html,kind)=>{
      const box=q("#bl-ai-status");
      if(box){box.hidden=false;box.className="backlink-ai-status"+(kind?" "+kind:"");box.innerHTML=html;}
      q("#bl-status").innerHTML=html;
    };
    const fillFields=fields=>{
      const map={url:"#bl-url",brand:"#bl-brand",keyword:"#bl-keyword",niche:"#bl-niche",
        location:"#bl-location",campaign:"#bl-campaign",description:"#bl-desc"};
      let filled=0;
      Object.keys(map).forEach(key=>{
        const value=clean(fields[key]);
        if(!value)return;
        const el=q(map[key]);
        el.value=value;
        el.dispatchEvent(new Event("input",{bubbles:true}));
        el.dispatchEvent(new Event("change",{bubbles:true}));
        el.classList.remove("backlink-filled");
        void el.offsetWidth;
        el.classList.add("backlink-filled");
        setTimeout(()=>el.classList.remove("backlink-filled"),1700);
        filled++;
      });
      return filled;
    };
    let url=null;
    try{
      url=normalizeURL(q("#bl-url").value);
      autoFilling=true;
      btn.disabled=true;
      btn.innerHTML="✨ Fetching website…";
      if(document.activeElement&&document.activeElement.blur)document.activeElement.blur();
      setStatus("🤖 <b>AI is reading your website…</b> Fetching brand, keyword, niche and description.","");
      const attempt=async endpoint=>{
        const controller=typeof AbortController!=="undefined"?new AbortController():null;
        const timer=controller?setTimeout(()=>controller.abort(),20000):null;
        try{
          const response=await fetch(endpoint,{
            method:"POST",
            headers:{"Content-Type":"application/json","Accept":"application/json"},
            body:JSON.stringify({url:url.href}),
            cache:"no-store",
            credentials:"same-origin",
            signal:controller?controller.signal:undefined
          });
          const text=await response.text();
          let data={};
          try{data=JSON.parse(text);}catch(e){}
          if(!response.ok||!data.ok){
            const err=new Error(data.error||"AI could not fetch this website. Check the URL or fill the form manually.");
            err.status=response.status;
            throw err;
          }
          return data;
        }finally{if(timer)clearTimeout(timer);}
      };
      let data;
      try{
        data=await attempt("/tools/backlink-fetch");
      }catch(first){
        const retryable=!first.status||first.status>=500||first.status===404||first.status===405;
        if(!retryable)throw first;
        setStatus("🤖 <b>Still fetching…</b> Retrying once.","");
        await new Promise(r=>setTimeout(r,700));
        data=await attempt("/backlink-fetch");
      }
      const fields=data.fields||{};
      const filled=fillFields(fields);
      const host=new URL(fields.url||url.href).hostname.replace(/^www\./,"");
      setStatus(`✅ <b>AI Auto Fill complete.</b> ${filled} fields filled from <b>${esc(host)}</b>. Review the details below, then tap Generate Backlinks.`,"ok");
      toast("AI Auto Fill complete ✓");
    }catch(e){
      const message=e&&e.name==="AbortError"?"Website took too long to respond. Tap AI Auto Fill again or fill the form manually.":
        (e.message||"AI could not fetch this website. Fill the form manually.");
      if(url&&(!e.status||e.status>=500||e.status===429)){
        const host=url.hostname.replace(/^www\./,"");
        const brand=titleCase(host.split(".")[0].replace(/[-_]+/g," "));
        const filled=fillFields({url:url.href,brand:brand,
          campaign:host.split(".")[0].replace(/[^a-z0-9]+/gi,"-").toLowerCase()+"-backlinks",
          description:brand+" — visit the official website "+host+" to learn more."});
        setStatus(`⚠️ <b>Website details could not be fetched.</b> ${esc(message)} Basic details (${filled} fields) were filled from the domain — add keyword/niche below, or tap AI Auto Fill again.`,"warn");
        toast("Basic details filled — check below");
      }else{
        setStatus("❌ "+esc(message),"err");
        toast("AI Auto Fill failed — see message");
        if(!url)q("#bl-url").focus();
      }
    }finally{
      autoFilling=false;
      btn.disabled=false;
      btn.innerHTML=original;
    }
  }
  function generate(){
    try{
      const url=normalizeURL(q("#bl-url").value);
      const host=url.hostname.replace(/^www\./,"");
      const brand=clean(q("#bl-brand").value)||titleCase(host.split(".")[0].replace(/[-_]+/g," "));
      const keyword=clean(q("#bl-keyword").value)||brand;
      const niche=clean(q("#bl-niche").value)||keyword;
      const location=clean(q("#bl-location").value);
      const campaign=clean(q("#bl-campaign").value).toLowerCase().replace(/[^a-z0-9]+/g,"-").replace(/^-+|-+$/g,"");
      const desc=clean(q("#bl-desc").value)||`${brand} offers ${keyword}${location?" in "+location:""}. Visit the official website to learn more.`;
      const page=url.href;
      const tracked=new URL(page);
      if(campaign){
        tracked.searchParams.set("utm_source","backlink");
        tracked.searchParams.set("utm_medium","referral");
        tracked.searchParams.set("utm_campaign",campaign);
      }
      const anchors=[brand,keyword,`${brand} — ${keyword}`,`official ${brand} website`,`visit ${brand}`,host,page];
      const html=`<a href="${page}" title="${brand}">${keyword}</a>`;
      const markdown=`[${keyword}](${page})`;
      const bbcode=`[url=${page}]${keyword}[/url]`;
      const bio=`${brand} — ${desc} ${page}`;
      const directory=`Title: ${brand} | ${titleCase(keyword)}\nWebsite: ${page}\nCategory: ${titleCase(niche)}${location?"\nLocation: "+location:""}\nShort description: ${desc}\nKeywords: ${keyword}, ${niche}, ${brand}${location?", "+location:""}`;
      const guestPitch=`Subject: Guest article idea for your ${niche} readers\n\nHello,\n\nI follow your website and would like to contribute a useful, original article for your ${niche} audience. I can write a practical guide related to ${keyword}, with examples your readers can apply immediately.\n\nA possible topic is: “How to choose ${keyword}${location?" in "+location:""}: a practical checklist.”\n\nThe article will be original, well structured and written for your readers first. Where relevant, I would include one natural link to ${brand} (${page}).\n\nWould you like me to send an outline?\n\nBest regards,\n${brand} Team`;
      const outreach=`Subject: A useful ${niche} resource for your readers\n\nHello,\n\nI found your page while researching ${niche} resources. You may find ${brand} useful for your readers: ${desc}\n\nResource: ${page}\nSuggested anchor text: ${keyword}\n\nPlease add it only if it genuinely improves your page. I am also happy to provide a short description or answer questions.\n\nThank you for your time,\n${brand} Team`;
      const social=`Discover ${brand}: ${desc}\n\n${page}\n\n#${brand.replace(/[^a-z0-9]+/gi,"")} #${keyword.replace(/[^a-z0-9]+/gi,"")}`;
      const loc=location?" "+location:"";
      const opportunities=[
        ["Relevant business directories",`"${niche}" business directory${loc} "add your business"`,"Submit the directory listing. Use the exact brand name and one natural description."],
        ["Guest-post websites",`"${niche}" "write for us" guest post`,"Check recent articles and editorial rules before sending the guest pitch."],
        ["Resource pages",`"${niche}" "useful resources" links`,"Offer your page only when it adds missing value to the resource list."],
        ["Industry blogs",`"${niche}" blog "contact" editor`,"Pitch a specific article or expert quote, not a generic link request."],
        ["Local listings",`"${niche}"${loc} directory listing`,"Keep name, website, phone and location identical everywhere."],
        ["Partner / supplier pages",`"${niche}" partners suppliers companies`,"Ask genuine partners, suppliers and customers to link from their partner page."],
        ["Podcasts & interviews",`"${niche}" podcast guest interview`,"Offer a useful topic; show notes usually link to the guest website."],
        ["Communities & forums",`"${niche}" community forum discussion`,"Answer questions helpfully first. Add a link only when directly relevant and allowed."],
        ["Tool / startup directories",`submit ${niche} website directory`,"Use the directory copy and tracked campaign URL for measurable referrals."],
        ["Broken-link opportunities",`"${niche}" "resources" "page not found"`,"Find relevant broken resources and politely suggest your working replacement."],
        ["Unlinked brand mentions",`"${brand}" -site:${host}`,"Find pages mentioning your brand without linking and request a link to the official page."],
        ["Competitor backlink research",`"${keyword}" "resources" -site:${host}`,"Study which relevant sites link to similar resources, then earn a better placement."]
      ].map(([type,query,action])=>({type,query,action,
        search:"https://www.google.com/search?q="+encodeURIComponent(query)}));
      const tagline=(titleCase(keyword)+" by "+brand).slice(0,60);
      const listingFor=site=>`Name: ${brand}\nWebsite: ${page}\nTagline: ${tagline}\nCategory: ${titleCase(niche)}${location?"\nLocation: "+location:""}\nDescription: ${desc}\nKeywords: ${keyword}, ${niche}, ${brand}`;
      const directSites=[
        {id:"futuretools",name:"Future Tools",url:"https://www.futuretools.io/submit-a-tool",cost:"Free · No account",best:"AI tools directory",note:"AI tools only. Human review — approval is not guaranteed. Complete the captcha and submit."},
        {id:"saashub",name:"SaaSHub",url:"https://www.saashub.com/services/submit",cost:"Free · Account needed",best:"Software / SaaS directory",note:"Enter your website, add categories and competitors. Skip the paid featured upgrade."},
        {id:"launchingnext",name:"Launching Next",url:"https://www.launchingnext.com/submit/",cost:"Free · No account",best:"Startup directory",note:"Free queue can be long. After submitting, skip the paid upgrade page — your free entry is already in."},
        {id:"producthunt",name:"Product Hunt",url:"https://www.producthunt.com/posts/new",cost:"Free · Personal account",best:"Product launch",note:"Needs logo + at least one gallery image. Schedule a launch day and reply to comments."},
        {id:"alternativeto",name:"AlternativeTo",url:"https://alternativeto.net/manage-item",cost:"Free · Verified account",best:"Software alternatives",note:"Sign in, verify email, then Suggest new application. Simple single-purpose tools may be declined."},
        {id:"uneed",name:"Uneed",url:"https://www.uneed.best/submit-a-tool",cost:"Free queue · Account to save",best:"Tool / startup launch",note:"Enter name + website, then choose the free queue in your dashboard. Skip paid fast-track unless you choose it."},
        {id:"fazier",name:"Fazier",url:"https://fazier.com/submit",cost:"Free with badge · Account",best:"Product launch",note:"Choose Basic (free). It needs a Fazier badge/link on your homepage or footer."},
        {id:"startupbase",name:"StartupBase",url:"https://startupbase.io/launch",cost:"Free queue · Account",best:"Startup / tool launch",note:"Choose the free queue. Their badge on your site moves you faster (optional). Skip paid plans."},
        {id:"indiehackers",name:"Indie Hackers",url:"https://www.indiehackers.com/products/new",cost:"Free · Account",best:"Founder community product page",note:"Add product name, tagline, website and logo, then post an honest update."},
        {id:"peerlist",name:"Peerlist Launchpad",url:"https://peerlist.io/launchpad",cost:"Free · Verified profile",best:"Weekly launch",note:"Complete your project on your profile first. Launch window opens on Mondays (UTC)."},
        {id:"crunchbase",name:"Crunchbase",url:"https://www.crunchbase.com/add-new",cost:"Free · Account",best:"Company profile",note:"Search first so you do not create a duplicate. Social authentication may be required."},
        {id:"g2",name:"G2",url:"https://sell.g2.com/create-a-profile",cost:"Free · Business email / LinkedIn",best:"B2B software profile",note:"B2B software only — consumer tools may be rejected. Profile claim is free."}
      ].map(s=>({...s,listing:listingFor(s)}));
      const doneKey="qtools-backlink-done-"+host;
      let doneSet=new Set();
      try{doneSet=new Set(JSON.parse(localStorage.getItem(doneKey)||"[]"))}catch(e){}
      const directHTML=`
        <h2 class="backlink-heading">🚀 Direct Submit Links — Free</h2>
        <p style="color:var(--muted);line-height:1.65">No Google search needed. For each site: <b>1)</b> tap <b>Open Submit</b> (your listing copies automatically), <b>2)</b> paste your details there and submit, <b>3)</b> come back and tick <b>Done</b>. Login, captcha and review on each site are your own step — this tool never auto-submits or pays for you. If a site shows a paid plan, choose its free option or skip it.</p>
        <div class="backlink-direct-bar"><b id="bl-direct-progress">${doneSet.size}/${directSites.length} done</b>
        <button type="button" class="btn gold" id="bl-next-site">▶ Next Site</button>
        <button type="button" class="btn ghost" id="bl-reset-direct">Reset</button></div>
        <div class="backlink-opps">${directSites.map((s,i)=>`
          <article class="backlink-opp backlink-direct${doneSet.has(s.id)?" is-done":""}"><span>${i+1}</span><div>
          <h3>${esc(s.name)} <em class="backlink-cost">${esc(s.cost)}</em></h3>
          <p><b>${esc(s.best)}.</b> ${esc(s.note)}</p><code>${esc(s.url)}</code></div>
          <div class="backlink-direct-actions">
            <a class="btn gold" href="${esc(s.url)}" target="_blank" rel="noopener" data-direct-open="${i}">Open Submit ↗</a>
            <button type="button" class="btn ghost" data-copy="${esc(s.listing)}">Copy Listing</button>
            <label class="backlink-done"><input type="checkbox" data-direct-done="${esc(s.id)}"${doneSet.has(s.id)?" checked":""}> Done</label>
          </div></article>`).join("")}</div>`;
      generated={url:page,tracked:tracked.href,brand,keyword,niche,location,desc,anchors,
        directSites,snippets:{HTML:html,Markdown:markdown,BBCode:bbcode,"Profile Bio":bio,
          "Directory Listing":directory,"Guest Post Pitch":guestPitch,
          "Outreach Email":outreach,"Social Post":social},opportunities};
      const score=Math.min(100,45+(q("#bl-brand").value?10:0)+(q("#bl-keyword").value?15:0)+
        (q("#bl-niche").value?10:0)+(q("#bl-desc").value.length>=60?15:q("#bl-desc").value?8:0)+(location?5:0));
      q("#bl-status").innerHTML=`✅ <b>${directSites.length} direct free submit links</b>, <b>${opportunities.length} extra opportunities</b> and <b>${Object.keys(generated.snippets).length} ready-to-use assets</b> generated for <b>${esc(host)}</b>. Start with <b>Next Site</b> below. Campaign readiness: <b>${score}/100</b>.`;
      q("#bl-output").innerHTML=`
        <div class="kv">
          <div><b>${directSites.length}</b><span>Direct submit sites</span></div>
          <div><b>${opportunities.length}</b><span>Extra opportunities</span></div>
          <div><b>${score}/100</b><span>Readiness score</span></div>
        </div>
        <section class="backlink-card"><h3>Natural anchor text</h3>
          <p>Rotate these anchors. Do not use the exact keyword on every backlink.</p>
          <div class="backlink-anchors">${anchors.map(a=>`<button type="button" class="chip" data-copy="${esc(a)}">${esc(a)}</button>`).join("")}</div>
          <label class="f">Tracked campaign URL</label><input type="text" readonly value="${esc(tracked.href)}">
        </section>
        ${directHTML}
        <h2 class="backlink-heading">Ready-to-use backlink assets</h2>
        ${Object.entries(generated.snippets).map(([t,v])=>copyBlock(t,v)).join("")}
        <h2 class="backlink-heading">More link opportunities (Google search)</h2>
        <p style="color:var(--muted);line-height:1.65">Extra ideas beyond the direct submit list above. Open a search, choose relevant and trustworthy websites, then submit or pitch manually. This tool does not create spam links or auto-submit to other websites.</p>
        <div class="backlink-opps">${opportunities.map((o,i)=>`
          <article class="backlink-opp"><span>${i+1}</span><div><h3>${esc(o.type)}</h3>
          <p>${esc(o.action)}</p><code>${esc(o.query)}</code></div>
          <a class="btn ghost" href="${esc(o.search)}" target="_blank" rel="noopener">Find Sites ↗</a></article>`).join("")}</div>
        <div class="btnrow"><button class="btn" id="bl-copy-all">Copy Complete Pack</button>
        <button class="btn ghost" id="bl-download-csv">⬇ Download CSV Plan</button>
        <button class="btn ghost" id="bl-download-txt">⬇ Download TXT Pack</button></div>`;
      q("#bl-output").querySelectorAll("[data-copy]").forEach(b=>b.onclick=()=>copyText(b.dataset.copy,"Copied"));
      const saveDone=()=>{try{localStorage.setItem(doneKey,JSON.stringify([...doneSet]))}catch(e){}
        const p=q("#bl-direct-progress");if(p)p.textContent=doneSet.size+"/"+directSites.length+" done";};
      q("#bl-output").querySelectorAll("[data-direct-done]").forEach(cb=>cb.onchange=()=>{
        if(cb.checked)doneSet.add(cb.dataset.directDone);else doneSet.delete(cb.dataset.directDone);
        const card=cb.closest(".backlink-direct");if(card)card.classList.toggle("is-done",cb.checked);
        saveDone();toast(cb.checked?"Marked done ✓":"Removed from done");});
      q("#bl-output").querySelectorAll("[data-direct-open]").forEach(a=>a.addEventListener("click",()=>{
        const s=directSites[Number(a.dataset.directOpen)];
        if(s)copyText(s.listing,s.name+" listing copied — paste it there");}));
      const nextBtn=q("#bl-next-site");
      if(nextBtn)nextBtn.onclick=()=>{
        const s=directSites.find(x=>!doneSet.has(x.id));
        if(!s){toast("All direct sites done 🎉");return;}
        copyText(s.listing,s.name+" listing copied — paste it there");
        window.open(s.url,"_blank","noopener");};
      const resetBtn=q("#bl-reset-direct");
      if(resetBtn)resetBtn.onclick=()=>{doneSet.clear();saveDone();
        q("#bl-output").querySelectorAll("[data-direct-done]").forEach(cb=>{cb.checked=false;
          const card=cb.closest(".backlink-direct");if(card)card.classList.remove("is-done");});
        toast("Direct submit progress reset");};

      const pack=()=>`BACKLINK PACK — ${brand}\nWebsite: ${page}\nTracked URL: ${tracked.href}\nKeyword: ${keyword}\nNiche: ${niche}\n\nANCHORS\n${anchors.join("\n")}\n\n`+
        Object.entries(generated.snippets).map(([t,v])=>`${t.toUpperCase()}\n${v}`).join("\n\n")+
        `\n\nDIRECT SUBMIT LINKS (FREE)\n${directSites.map((s,i)=>`${i+1}. ${s.name} (${s.cost})\nSubmit: ${s.url}\nNote: ${s.note}`).join("\n\n")}`+
        `\n\nMORE OPPORTUNITIES (GOOGLE SEARCH)\n${opportunities.map((o,i)=>`${i+1}. ${o.type}\nSearch: ${o.search}\nAction: ${o.action}`).join("\n\n")}`;
      q("#bl-copy-all").onclick=()=>copyText(pack(),"Complete backlink pack copied");
      q("#bl-download-txt").onclick=()=>download(new Blob([pack()],{type:"text/plain"}),host+"-backlink-pack.txt");
      q("#bl-download-csv").onclick=()=>{
        const rows=[["Type","Site / Search Query","Direct Submit / Search URL","Cost / Action","Target URL","Anchor Text","Done"],
          ...directSites.map(s=>["Direct Submit",s.name,s.url,s.cost+" — "+s.note,page,keyword,doneSet.has(s.id)?"Yes":"No"]),
          ...opportunities.map(o=>[o.type,o.query,o.search,o.action,page,keyword,""])];
        download(new Blob([rows.map(r=>r.map(csvCell).join(",")).join("\n")],{type:"text/csv"}),host+"-backlink-plan.csv");
      };
      toast("Backlink pack generated ✓");
    }catch(e){
      q("#bl-status").innerHTML="❌ "+esc(e.message||"Check your website details and try again.");
      q("#bl-output").innerHTML="";
    }
  }
  q("#bl-autofill").onclick=autoFill;
  q("#bl-generate").onclick=generate;
  q("#bl-sample").onclick=()=>{
    q("#bl-url").value="https://1qtools.com";
    q("#bl-brand").value="1QTools";
    q("#bl-keyword").value="free online tools";
    q("#bl-niche").value="online tools and productivity";
    q("#bl-location").value="worldwide";
    q("#bl-campaign").value="backlink-launch";
    q("#bl-desc").value="1QTools offers fast, private browser-based tools for images, PDFs, AI, video, audio and everyday business work, with no sign-up.";
    generate();
  };
  body.querySelectorAll("input,textarea").forEach(el=>el.addEventListener("keydown",e=>{
    if(e.key==="Enter"&&el.tagName==="INPUT"){if(el.id==="bl-url")autoFill();else generate();}
  }));
};

RENDER.aichat=body=>{
  body.innerHTML=`
    <div class="chat-top">
      <div class="chat-status" id="chat-status">⚡ Instant assistant ready · private, on your device</div>
      <div class="chat-actions">
        <button class="btn gold chat-mini" id="chat-load">🧠 Load AI Model (~140 MB)</button>
        <button class="btn ghost chat-mini" id="chat-download">⬇ Chat</button>
        <button class="btn ghost chat-mini" id="chat-clear">🗑 Clear</button>
      </div>
    </div>
    <p class="chat-note">Instant mode answers immediately on your device. <strong>Load AI Model</strong> downloads a real AI language model (SmolLM2, ~140 MB — use Wi-Fi) that then chats fully on your device; it is cached for next time. A small model can make mistakes — verify important facts. Your chat is never sent to a server.</p>
    <div class="chat-box" id="chat-box" aria-live="polite"></div>
    <div class="chat-chips" id="chat-chips"></div>
    <div class="chat-inputrow">
      <textarea id="chat-input" rows="1" placeholder="Ask anything… e.g. Write an email for leave"></textarea>
      <button class="btn ghost chat-iconbtn" id="chat-mic" title="Voice input">🎙️</button>
      <button class="btn chat-iconbtn" id="chat-send" title="Send">➤</button>
    </div>`;
  const box=body.querySelector("#chat-box"),input=body.querySelector("#chat-input"),
    status=body.querySelector("#chat-status"),sendBtn=body.querySelector("#chat-send"),
    loadBtn=body.querySelector("#chat-load");
  let history=[];
  try{history=JSON.parse(localStorage.getItem("quanttools-chat")||"[]")}catch(e){history=[]}
  if(!Array.isArray(history))history=[];
  const save=()=>{try{localStorage.setItem("quanttools-chat",JSON.stringify(history.slice(-60)))}catch(e){}};
  function addMsg(role,text,store=true){
    const wrap=document.createElement("div");
    wrap.className="chat-msg "+role;
    wrap.innerHTML=`<div class="chat-avatar">${role==="user"?"🧑":"🤖"}</div>
      <div class="chat-bubble"><div class="chat-text">${chatFormat(text)}</div>
      ${role==="assistant"?`<button class="chat-copy" title="Copy reply">📋 Copy</button>`:""}</div>`;
    if(role==="assistant")wrap.querySelector(".chat-copy").onclick=()=>copyText(text,"Reply copied");
    box.appendChild(wrap);box.scrollTop=box.scrollHeight;
    if(store){history.push({role,content:text});save()}
    return wrap;
  }
  function showHistory(){
    box.innerHTML="";
    if(!history.length){
      addMsg("assistant","Hello! 👋 I'm your **1QTools AI assistant**. Ask me to write an email, calculate GST/EMI, summarize text, explain a topic or give business ideas.\n\nFor open-ended chat, tap **Load AI Model** above.",false);
    }else history.forEach(h=>addMsg(h.role,h.content,false));
  }
  showHistory();
  const suggestions=["Write an email for leave","18% GST on 10000","EMI for 5 lakh at 10% for 5 years",
    "Business ideas for a small hotel","Instagram caption for a hotel","What is SEO?","Tell me a joke"];
  const chips=body.querySelector("#chat-chips");
  chips.innerHTML=suggestions.map(s=>`<button class="chip chat-chip">${esc(s)}</button>`).join("");
  chips.querySelectorAll(".chat-chip").forEach(c=>c.onclick=()=>{input.value=c.textContent;send()});
  function setStatus(){
    if(chatModel){status.textContent="🧠 AI model active · chatting fully on your device";
      loadBtn.textContent="✅ AI Model Loaded";loadBtn.disabled=true}
    else if(chatModelLoading){loadBtn.disabled=true}
    else{status.textContent="⚡ Instant assistant ready · private, on your device";
      loadBtn.textContent="🧠 Load AI Model (~140 MB)";loadBtn.disabled=false}
  }
  setStatus();
  loadBtn.onclick=async()=>{
    if(chatModel||chatModelLoading)return;
    chatModelLoading=true;setStatus();
    status.textContent="⏳ Downloading AI model… keep this page open (Wi-Fi recommended)";
    try{
      const tf=await import("https://cdn.jsdelivr.net/npm/@huggingface/transformers@3.5.2");
      let lastPct=-1;
      chatModel=await tf.pipeline("text-generation","HuggingFaceTB/SmolLM2-135M-Instruct",{
        dtype:"q8",device:"wasm",
        progress_callback:p=>{
          if(p&&p.status==="progress"&&typeof p.progress==="number"){
            const pct=Math.round(p.progress);
            if(pct!==lastPct){lastPct=pct;
              status.textContent=`⏳ Downloading AI model… ${pct}% (first time only, then cached)`}
          }}});
      chatModel._tf=tf;
      status.textContent="🧠 AI model active · chatting fully on your device";
      addMsg("assistant","✅ **AI model loaded!** Now ask me anything — I reply fully on your device, nothing is sent to a server. I'm a small model, so keep questions short and verify important facts.");
    }catch(e){
      chatModel=null;
      status.textContent="⚡ Instant assistant ready · private, on your device";
      addMsg("assistant","❌ The AI model could not load on this device/browser (it needs ~140 MB download and WebAssembly). No problem — **Instant assistant** is still active. Try me: \"Write an email for leave\" or \"18% GST on 10000\".");
    }
    chatModelLoading=false;setStatus();
  };
  let busy=false;
  async function send(){
    const text=input.value.trim();
    if(!text||busy)return;
    input.value="";input.style.height="auto";
    addMsg("user",text);
    busy=true;sendBtn.disabled=true;
    const typing=addMsg("assistant","•••",false);
    typing.classList.add("typing");
    const finish=reply=>{
      typing.remove();addMsg("assistant",reply);
      busy=false;sendBtn.disabled=false;input.focus();
    };
    if(chatModel){
      try{
        const tf=chatModel._tf;
        const msgs=[{role:"system",content:"You are 1QTools AI, a helpful assistant by 1QUANT. Answer clearly and briefly in simple English. If unsure, say so."},
          ...history.slice(-8)];
        let streamed="";
        const bubbleText=typing.querySelector(".chat-text");
        const streamer=new tf.TextStreamer(chatModel.tokenizer,{
          skip_prompt:true,skip_special_tokens:true,
          callback_function:t=>{streamed+=t;bubbleText.innerHTML=chatFormat(streamed);
            box.scrollTop=box.scrollHeight}});
        const out=await chatModel(msgs,{max_new_tokens:220,do_sample:true,
          temperature:0.7,top_p:0.9,repetition_penalty:1.1,streamer});
        let reply=streamed.trim();
        if(!reply&&out&&out[0]&&Array.isArray(out[0].generated_text))
          reply=(out[0].generated_text.at(-1)||{}).content||"";
        finish(reply||chatReply(text));
      }catch(e){finish(chatReply(text)+"\n\n(Note: the AI model hit a problem, so Instant assistant answered.)")}
    }else{
      setTimeout(()=>finish(chatReply(text)),350);
    }
  }
  sendBtn.onclick=send;
  input.addEventListener("keydown",e=>{
    if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();send()}});
  input.addEventListener("input",()=>{
    input.style.height="auto";input.style.height=Math.min(140,input.scrollHeight)+"px"});
  const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
  const micBtn=body.querySelector("#chat-mic");
  if(!SR){micBtn.disabled=true;micBtn.title="Voice input needs Chrome"}
  else micBtn.onclick=()=>{
    const rec=new SR();rec.lang="en-IN";rec.interimResults=false;
    micBtn.textContent="🔴";toast("Listening… speak now");
    rec.onresult=e=>{input.value=e.results[0][0].transcript;send()};
    rec.onerror=()=>toast("Voice input failed — check microphone permission");
    rec.onend=()=>{micBtn.textContent="🎙️"};
    try{rec.start()}catch(e){micBtn.textContent="🎙️";toast("Voice input could not start")}};
  body.querySelector("#chat-clear").onclick=()=>{
    history=[];save();showHistory();toast("Chat cleared ✓")};
  body.querySelector("#chat-download").onclick=()=>{
    if(!history.length)return toast("Chat is empty");
    const txt=history.map(h=>(h.role==="user"?"You: ":"AI: ")+h.content).join("\n\n");
    download(new Blob([txt],{type:"text/plain"}),"quanttools-chat.txt");toast("Chat downloaded ✓")};
  input.focus();
};


/* Liquid Glass interactions: pointer-follow shine, gentle card tilt and tap ripple.
   Delegated once, so dynamically rendered tools get the same feel. Guarded so a
   visual-effect failure can never stop a tool from working. */
(function initLiquidGlass(){
  try{
    const reduceMotion=!!(window.matchMedia&&window.matchMedia("(prefers-reduced-motion: reduce)").matches);
    const finePointer=!!(window.matchMedia&&window.matchMedia("(hover: hover) and (pointer: fine)").matches);
    const surfaceSelector=".share-btn,.card,.why-card,.tool-body,.searchbox,.chip,.btn,.back,.topnav a,.drawer-nav a,.all-tools a,.seo-content .seo-tool-links a,.menu-btn,.drawer-close";
    const rippleSelector=".share-btn,.card,.chip,.btn,.back,.topnav a,.drawer-nav a,.all-tools a,.seo-content .seo-tool-links a,.menu-btn,.drawer-close";
    let frame=0,pending=null;
    function paint(){
      frame=0;
      if(!pending)return;
      const {el,x,y}=pending;pending=null;
      const r=el.getBoundingClientRect();if(!r.width||!r.height)return;
      const px=Math.max(0,Math.min(100,((x-r.left)/r.width)*100));
      const py=Math.max(0,Math.min(100,((y-r.top)/r.height)*100));
      el.style.setProperty("--mx",px+"%");
      el.style.setProperty("--my",py+"%");
      if(finePointer&&!reduceMotion&&el.classList.contains("card")){
        el.style.setProperty("--ry",(((px-50)/50)*3.2).toFixed(2)+"deg");
        el.style.setProperty("--rx",(((50-py)/50)*2.6).toFixed(2)+"deg");
      }
    }
    document.addEventListener("pointermove",e=>{
      if(reduceMotion||!e.target||!e.target.closest)return;
      const el=e.target.closest(surfaceSelector);if(!el)return;
      el.classList.add("liquid-surface");
      pending={el,x:e.clientX,y:e.clientY};
      if(!frame)frame=requestAnimationFrame(paint);
    },{passive:true});
    document.addEventListener("pointerout",e=>{
      const el=e.target&&e.target.closest?e.target.closest(".card"):null;
      if(el&&(!e.relatedTarget||!el.contains(e.relatedTarget))){
        el.style.setProperty("--rx","0deg");el.style.setProperty("--ry","0deg");
      }
    },{passive:true});
    document.addEventListener("pointerdown",e=>{
      if(reduceMotion||!e.target||!e.target.closest)return;
      const el=e.target.closest(rippleSelector);if(!el||el.disabled)return;
      el.classList.add("liquid-surface");
      const r=el.getBoundingClientRect();if(!r.width||!r.height)return;
      const size=Math.max(r.width,r.height)*2.15;
      const ripple=document.createElement("span");
      ripple.className="liquid-ripple";
      ripple.style.width=size+"px";ripple.style.height=size+"px";
      ripple.style.left=(e.clientX-r.left)+"px";ripple.style.top=(e.clientY-r.top)+"px";
      el.appendChild(ripple);
      setTimeout(()=>ripple.remove(),720);
    },{passive:true});
    document.body.classList.add("liquid-glass-ready");
  }catch(e){/* Tools remain fully usable without the visual layer. */}
})();

route();
