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
})({"cacheName":"coping-tools-es-v49","cachePattern":"^coping-tools-es-v[0-9]+$","core":["/assets/history-months.css","/assets/history-months.js","/assets/fonts/atkinson-next-v7-italic-latin-ext.woff2","/assets/fonts/atkinson-next-v7-italic-latin.woff2","/assets/fonts/atkinson-next-v7-normal-latin-ext.woff2","/assets/fonts/atkinson-next-v7-normal-latin.woff2","/assets/fonts/literata-v40-normal-cyrillic-ext.woff2","/assets/fonts/literata-v40-normal-cyrillic.woff2","/assets/fonts/literata-v40-normal-greek-ext.woff2","/assets/fonts/literata-v40-normal-greek.woff2","/assets/fonts/literata-v40-normal-latin-ext.woff2","/assets/fonts/literata-v40-normal-latin.woff2","/assets/fonts/literata-v40-normal-vietnamese.woff2","/assets/guide-actions.js?v=20261214-copyright","/assets/preview-language-switch.js?v=20261212-redesign","/assets/share-print.css?v=20261212-redesign","/es/","/es/about/","/es/assets/app-install.js?v=20261212-redesign","/es/assets/care-additions.css?v=20261214-copyright","/es/assets/care-print.js?v=20261212-redesign","/es/assets/evidence-expand.js?v=20261218-summary","/es/assets/guide-actions.css?v=20261212-redesign","/es/assets/pebble-icon-180-20261006.png","/es/assets/pebble-icon-192-20261006.png","/assets/pebble-icon-512-20261006.png","/es/assets/pebble-icon-96-20261006.png","/es/assets/qr/all-five-guides.svg","/es/assets/qr/body-wont-settle.svg","/es/assets/qr/feel-low-or-shut-down.svg","/es/assets/qr/mind-wont-stop.svg","/es/assets/qr/practical-support.svg","/es/assets/qr/print/all-five-guides.png","/es/assets/qr/print/all-five-guides.svg","/es/assets/qr/print/body-wont-settle.png","/es/assets/qr/print/body-wont-settle.svg","/es/assets/qr/print/feel-low-or-shut-down.png","/es/assets/qr/print/feel-low-or-shut-down.svg","/es/assets/qr/print/mind-wont-stop.png","/es/assets/qr/print/mind-wont-stop.svg","/es/assets/qr/print/practical-support.png","/es/assets/qr/print/practical-support.svg","/es/assets/qr/print/something-has-happened.png","/es/assets/qr/print/something-has-happened.svg","/es/assets/qr/print/too-much-at-once.png","/es/assets/qr/print/too-much-at-once.svg","/es/assets/qr/something-has-happened.svg","/es/assets/qr/too-much-at-once.svg","/es/assets/resource-copy.js?v=20261212-redesign","/es/assets/share-links.js?v=20261212-redesign","/es/assets/styles.css?v=20261212-redesign","/es/assets/tool-feedback.js?v=20261212-redesign","/es/body-wont-settle/","/es/feel-low-or-shut-down/","/es/for-organisations/","/es/how-tools-are-chosen/","/es/manifest.webmanifest","/es/mind-wont-stop/","/es/not-sure/","/es/offline","/es/pdf/es-practical-support-all-five.pdf","/es/pdf/es-practical-support-section-1.pdf","/es/pdf/es-practical-support-section-2.pdf","/es/pdf/es-practical-support-section-3.pdf","/es/pdf/es-practical-support-section-4.pdf","/es/pdf/es-practical-support-section-5.pdf","/es/practical-support/","/es/copyright/","/es/privacy/","/es/share/","/es/something-has-happened/","/es/too-much-at-once/","/es/update-history/","/preview-layout.css?v=20261213-home-navigation","/preview-layout.css?v=20261212-redesign"],"pages":["/es/","/es/about/","/es/how-tools-are-chosen/","/es/not-sure/","/es/copyright/","/es/privacy/","/es/share/","/es/update-history/","/es/body-wont-settle/","/es/feel-low-or-shut-down/","/es/mind-wont-stop/","/es/something-has-happened/","/es/too-much-at-once/","/es/for-organisations/","/es/practical-support/"],"offline":"/es/offline","language":"es"});
