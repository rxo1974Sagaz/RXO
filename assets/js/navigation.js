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
    // The historical markup contains a duplicate id in article 839. Search
    // only numbered headings, never a div or an unrelated duplicate anchor.
    return document.querySelector('#publicacoes h2.h1[data-post-num="' + canon + '"]')
      || document.querySelector('#publicacoes h2.h1[data-post-num="' + s + '"]');
  }
  // Keep an explicit navigation destination aligned while earlier images and
  // fonts alter document height. A fixed timeout does not work on slow networks.
  // Manual scrolling or a new navigation releases this guard immediately.
  let activeTarget=null, alignmentFrame=0, alignmentTimer=0, layoutObserver=null;
  function visualTop(alvo) {
    return alvo.getBoundingClientRect().top - (window.visualViewport?.offsetTop || 0);
  }
  function alignTarget() {
    alignmentFrame=0;
    if (!activeTarget || !activeTarget.isConnected) return;
    if (Math.abs(visualTop(activeTarget))>2)
      activeTarget.scrollIntoView({behavior:"instant",block:"start"});
  }
  function queueAlignment() {
    if (activeTarget && !alignmentFrame) alignmentFrame=requestAnimationFrame(alignTarget);
  }
  function releaseTarget() {
    activeTarget=null;
    if (alignmentFrame) cancelAnimationFrame(alignmentFrame);
    alignmentFrame=0;
    if (alignmentTimer) clearInterval(alignmentTimer);
    alignmentTimer=0;
    if (layoutObserver) layoutObserver.disconnect();
    layoutObserver=null;
  }
  function scrollToTarget(alvo) {
    releaseTarget();
    activeTarget=alvo;
    alvo.scrollIntoView({behavior:"instant",block:"start"});
    // ResizeObserver detects layout changes from lazy/eager media above the
    // selected text. Image load/error and a lightweight interval cover shifts
    // that do not change the total section height.
    if (typeof ResizeObserver!=="undefined") {
      layoutObserver=new ResizeObserver(queueAlignment);
      layoutObserver.observe(document.body);
      const section=document.getElementById("publicacoes");
      if(section) layoutObserver.observe(section);
    }
    alignmentTimer=setInterval(queueAlignment,200);
    queueAlignment();
  }
  for(const event of ["wheel","touchstart","pointerdown","keydown"])
    window.addEventListener(event,releaseTarget,{passive:true,capture:true});
  document.addEventListener("load",queueAlignment,true);
  document.addEventListener("error",queueAlignment,true);
  window.addEventListener("resize",queueAlignment,{passive:true});
  window.visualViewport?.addEventListener("resize",queueAlignment,{passive:true});
  document.fonts?.ready.then(queueAlignment);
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
    if (RXO.navigationReady) return;
    RXO.navigationReady=true;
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
