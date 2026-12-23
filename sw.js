(function pwaWorker(settings) {
  const {cacheName,cachePattern,core,pages,offline,language}=settings;
  const production=self.location.origin==="https://coping.tools";
  const allowed=new Set(core), pageSet=new Set(pages);
  const fallback=()=>new Response(language==="es"?"Sin conexión. Vuelve a conectarte para abrir esta página. Si hay peligro inmediato, llama a los servicios de emergencia de tu zona.":"Offline. Reconnect to open this page. In immediate danger, call local emergency services.",{status:503,headers:{"Content-Type":"text/plain; charset=utf-8","Cache-Control":"no-store"}});
  function keyFor(request){
    if(request.method!=="GET")return null;
    const u=new URL(request.url);
    if(u.origin!==self.location.origin)return null;
    const key=u.pathname+u.search;
    if(allowed.has(key))return key;
    // Only map public navigation fallbacks. Online requests keep the original URL.
    if(request.mode!=="navigate"||!pageSet.has(u.pathname))return null;
    for(const name of u.searchParams.keys()){
      if(!/^(?:utm_(?:source|medium|campaign|term|content|id|source_platform|creative_format|marketing_tactic)|gclid|fbclid|msclkid|mc_cid|mc_eid)$/i.test(name)
          && !(name==="lang"&&language==="en"&&u.searchParams.getAll(name).length===1&&u.searchParams.get(name)==="en"))return null;
    }
    return u.pathname;
  }
  function cacheable(response,request){
    return production&&response.status===200&&response.type==="basic"&&!response.redirected&&response.url===new URL(request.url,self.location.origin).href&&!/\b(?:no-store|private)\b/i.test(response.headers.get("Cache-Control")||"")&&!/\bnoindex\b/i.test(response.headers.get("X-Robots-Tag")||"");
  }
  self.addEventListener("install",event=>event.waitUntil((async()=>{
    if(production){
      const cache=await caches.open(cacheName);
      const pending=[...core];
      await Promise.all(Array.from({length:5},async()=>{
        while(pending.length){
          const path=pending.shift();
          try{const request=new Request(new URL(path,self.location.origin),{cache:"reload",credentials:"same-origin"});const response=await fetch(request);if(cacheable(response,request))await cache.put(path,response);}catch{}
        }
      }));
    }
    await self.skipWaiting();
  })()));
  self.addEventListener("activate",event=>event.waitUntil((async()=>{
    if(production){const keys=await caches.keys();await Promise.all(keys.filter(key=>new RegExp(cachePattern).test(key)&&key!==cacheName).map(key=>caches.delete(key)));}
    await self.clients.claim();
  })()));
  self.addEventListener("fetch",event=>{
    const request=event.request,key=keyFor(request);
    if(!key)return;
    if(!production){
      // A protected staging origin must never persist its private content in Cache Storage.
      if(request.mode==="navigate")event.respondWith(fetch(request).catch(fallback));
      return;
    }
    event.respondWith((async()=>{
      try{
        const response=await fetch(request,{cache:"no-cache"});
        if(cacheable(response,request)&&new URL(request.url).pathname+new URL(request.url).search===key){
          const copy=response.clone();
          event.waitUntil(caches.open(cacheName).then(cache=>cache.put(key,copy)).catch(()=>{}));
        }
        return response;
      }catch{
        const cache=await caches.open(cacheName),hit=await cache.match(key);
        if(hit)return hit;
        if(request.mode==="navigate"){
          const cached=await cache.match(offline);
          if(cached)return new Response(cached.body,{status:503,headers:{"Content-Type":"text/html; charset=utf-8","Cache-Control":"no-store"}});
          return fallback();
        }
        return Response.error();
      }
    })());
  });
})({"cacheName":"coping-tools-v102","cachePattern":"^coping-tools-v[0-9]+$","core":["/assets/history-months.css","/assets/history-months.js","/","/about/","/assets/app-install.js?v=20261212-redesign","/assets/care-additions.css?v=20261214-copyright","/assets/care-print.js?v=20261212-redesign","/assets/evidence-expand.js?v=20261218-summary","/assets/fonts/atkinson-next-v7-italic-latin-ext.woff2","/assets/fonts/atkinson-next-v7-italic-latin.woff2","/assets/fonts/atkinson-next-v7-normal-latin-ext.woff2","/assets/fonts/atkinson-next-v7-normal-latin.woff2","/assets/fonts/literata-v40-normal-cyrillic-ext.woff2","/assets/fonts/literata-v40-normal-cyrillic.woff2","/assets/fonts/literata-v40-normal-greek-ext.woff2","/assets/fonts/literata-v40-normal-greek.woff2","/assets/fonts/literata-v40-normal-latin-ext.woff2","/assets/fonts/literata-v40-normal-latin.woff2","/assets/fonts/literata-v40-normal-vietnamese.woff2","/assets/guide-actions.css?v=20261212-redesign","/assets/guide-actions.js?v=20261214-copyright","/assets/pebble-icon-180-20261006.png","/assets/pebble-icon-192-20261006.png","/assets/pebble-icon-512-20261006.png","/assets/pebble-icon-96-20261006.png","/assets/preview-language-switch.js?v=20261212-redesign","/assets/qr/all-five-guides.svg","/assets/qr/body-wont-settle.svg","/assets/qr/feel-low-or-shut-down.svg","/assets/qr/mind-wont-stop.svg","/assets/qr/practical-support.svg","/assets/qr/print/all-five-guides.png","/assets/qr/print/all-five-guides.svg","/assets/qr/print/body-wont-settle.png","/assets/qr/print/body-wont-settle.svg","/assets/qr/print/feel-low-or-shut-down.png","/assets/qr/print/feel-low-or-shut-down.svg","/assets/qr/print/mind-wont-stop.png","/assets/qr/print/mind-wont-stop.svg","/assets/qr/print/practical-support.png","/assets/qr/print/practical-support.svg","/assets/qr/print/something-has-happened.png","/assets/qr/print/something-has-happened.svg","/assets/qr/print/too-much-at-once.png","/assets/qr/print/too-much-at-once.svg","/assets/qr/something-has-happened.svg","/assets/qr/too-much-at-once.svg","/assets/resource-copy.js?v=20261212-redesign","/assets/resource-stats.js?v=20261212-redesign","/assets/share-links.js?v=20261212-redesign","/assets/share-print.css?v=20261212-redesign","/assets/styles.css?v=20261212-redesign","/assets/tool-feedback.js?v=20261212-redesign","/body-wont-settle/","/feel-low-or-shut-down/","/for-organisations/","/how-tools-are-chosen/","/manifest.webmanifest","/mind-wont-stop/","/not-sure/","/offline","/pdf/practical-support-all-five.pdf","/pdf/practical-support-section-1.pdf","/pdf/practical-support-section-2.pdf","/pdf/practical-support-section-3.pdf","/pdf/practical-support-section-4.pdf","/pdf/practical-support-section-5.pdf","/practical-support/","/preview-layout.css?v=20261213-home-navigation","/preview-layout.css?v=20261212-redesign","/copyright/","/privacy/","/share/","/something-has-happened/","/too-much-at-once/","/update-history/"],"pages":["/","/about/","/how-tools-are-chosen/","/not-sure/","/copyright/","/privacy/","/share/","/update-history/","/body-wont-settle/","/feel-low-or-shut-down/","/mind-wont-stop/","/something-has-happened/","/too-much-at-once/","/for-organisations/","/practical-support/"],"offline":"/offline","language":"en"});
