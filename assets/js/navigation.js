/* RXO: original numeric navigation, with aliases for padded numbers and #post1000. */
window.RXO = window.RXO || {};
(() => {
  "use strict";
  const RXO = window.RXO;
  const heads = () => Array.from(document.querySelectorAll("h2.h1"));
  function indexarPosts() {
    heads().forEach(h => {
      const match = (h.textContent || "").trim().match(/^(\d+)\s*#/);
      if (match) {
        h.dataset.postNum = match[1];
        if (!h.id) h.id = "post" + match[1];
      }
    });
  }
  function marcarMaisNovo() {
    const pub = document.querySelector("#publicacoes");
    if (!pub) return;
    let maxNum = -Infinity, latest = null;
    for (const h of pub.querySelectorAll("h2.h1")) {
      const m = h.textContent.trim().match(/^(\d+)\s*#/);
      if (m && Number(m[1]) > maxNum) { maxNum = Number(m[1]); latest = h; }
    }
    if (latest) latest.id = "latest";
  }
  function alvoPost(numero) {
    const s = String(numero || "").trim();
    if (!/^\d+$/.test(s)) return null;
    const canon = String(Number(s)).padStart(3, "0");
    return document.getElementById("post" + s)
      || document.querySelector('h2.h1[data-post-num="' + s + '"]')
      || document.getElementById("post" + canon)
      || document.querySelector('h2.h1[data-post-num="' + canon + '"]');
  }
  let scrollGeneration=0;
  function scrollToTarget(alvo, forceInstant=false) {
    const token=++scrollGeneration;
    const far=Math.abs(alvo.getBoundingClientRect().top)>3*window.innerHeight;
    const instant=forceInstant||far;
    alvo.scrollIntoView({behavior:instant?"instant":"smooth",block:"start"});
    // Historical images have no explicit dimensions. Re-align a deep link while their
    // intrinsic sizes settle; cancel immediately if the reader starts navigating.
    const delays=instant?[80,200,400,750,1200,1800,2600]:[500,1000,1800];
    delays.forEach(ms=>setTimeout(()=>{
      if(token===scrollGeneration && Math.abs(alvo.getBoundingClientRect().top)>2)
        alvo.scrollIntoView({behavior:"instant",block:"start"});
    },ms));
  }
  for(const event of ["wheel","touchstart","pointerdown","keydown"])
    window.addEventListener(event,()=>{scrollGeneration++;},{passive:true});
  function irParaPost(numeroStr) {
    const numero = String(numeroStr || "").trim();
    if (!numero) return;
    const alvo = alvoPost(numero);
    if (alvo) {
      const canon = alvo.dataset.postNum || String(Number(numero)).padStart(3, "0");
      history.pushState(null, "", "#post" + canon);
      scrollToTarget(alvo);
    } else alert("Post " + numero + " não encontrado.");
  }
  function resolverHash(forceInstant=false) {
    if (!location.hash) return;
    const hash = location.hash.slice(1);
    const m = hash.match(/^post(\d+)$/);
    const alvo = m ? alvoPost(m[1]) : document.getElementById(hash);
    if (alvo) scrollToTarget(alvo,forceInstant===true);
  }
  RXO.initNavigation = () => {
    marcarMaisNovo();
    indexarPosts();
    const input = document.getElementById("postSearch"), botao = document.getElementById("postSearchBtn");
    botao.addEventListener("click", () => irParaPost(input.value));
    input.addEventListener("keydown", e => { if (e.key === "Enter") irParaPost(e.target.value); });
    // Some older anchors point to the highest article's number rather than #latest.
    document.addEventListener("click", e => {
      const a = e.target.closest("a[href^='#']");
      if (!a || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey || e.button !== 0) return;
      const h = a.getAttribute("href").slice(1), m = h.match(/^post(\d+)$/);
      const alvo=m?alvoPost(m[1]):document.getElementById(h);
      if(alvo) {
        e.preventDefault(); history.pushState(null,"","#"+h);scrollToTarget(alvo);
      }
    });
    window.addEventListener("hashchange", resolverHash);
    window.addEventListener("popstate", resolverHash);
    if (location.hash) requestAnimationFrame(()=>resolverHash(true));
  };
  const refresh = () => {
    const a=document.getElementById("rxoReload");
    if(a) a.addEventListener("click", e => {e.preventDefault(); window.location.reload();});
  };
  if(document.readyState==="loading") document.addEventListener("DOMContentLoaded",refresh,{once:true});
  else refresh();
})();
