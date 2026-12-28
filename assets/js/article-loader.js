/* RXO: the editable articles are independent; 20 deterministic packs avoid 1,000 requests.
   Render all fragments as a single parse, preserving the historical DOM and section #post839. */
window.RXO = window.RXO || {};
(() => {
  "use strict";
  const RXO = window.RXO, section = document.getElementById("publicacoes");
  async function response(path) {
    const url=new URL(path,document.baseURI);
    if(url.origin!==location.origin || !url.pathname.startsWith(new URL(".",document.baseURI).pathname)) throw Error("Caminho fora do acervo");
    const r=await fetch(url,{credentials:"same-origin"});
    if(!r.ok) throw Error(path+": HTTP "+r.status);
    return r;
  }
  async function checkedText(entry) {
    const r=await response(entry.arquivo), data=await r.arrayBuffer();
    if(data.byteLength!==entry.bytes) throw Error("Tamanho inválido: "+entry.arquivo);
    if(window.crypto && crypto.subtle) {
      const digest=await crypto.subtle.digest("SHA-256",data);
      const hex=Array.from(new Uint8Array(digest),b=>b.toString(16).padStart(2,"0")).join("");
      if(hex!==entry.sha256) throw Error("Integridade inválida: "+entry.arquivo);
    }
    return new TextDecoder("utf-8",{fatal:true}).decode(data);
  }
  async function lote(entry) {
    try{return await checkedText(entry);}
    catch(e){
      console.warn("Lote indisponível; lendo artigos independentes.",entry.arquivo,e);
      // Limit concurrency within a degraded pack.
      let result=[];
      for(let i=0;i<entry.artigos.length;i+=8) result.push(...await Promise.all(entry.artigos.slice(i,i+8).map(checkedText)));
      return result.join("");
    }
  }
  async function load() {
    const manifest=await (await response("catalogo/manifesto.json")).json();
    if(manifest.versao!==1||manifest.total!==1000||manifest.lotes.length!==20) throw Error("Manifesto inválido.");
    const fragments=await Promise.all(manifest.lotes.map(lote));
    section.innerHTML=fragments.join("");
    const ns=Array.from(section.querySelectorAll("h2.h1")).map(h=>h.textContent.trim().match(/^(\d+)\s*#/)).filter(Boolean).map(m=>Number(m[1]));
    if(ns.length!==1000||ns.some((n,i)=>n!==i+1)) throw Error("Acervo incompleto ou fora de ordem.");
    section.removeAttribute("aria-busy");
    RXO.initNavigation();
    RXO.initSuggestions();
    document.documentElement.dataset.rxoReady="true";
    document.dispatchEvent(new CustomEvent("rxo:ready"));
    return true;
  }
  RXO.ready=load().catch(error=>{
    console.error("Não foi possível carregar o acervo modular:",error);
    section.replaceChildren();
    section.removeAttribute("aria-busy");
    const p=document.createElement("p"),a=document.createElement("a");
    p.className="muted";p.textContent="Não foi possível carregar o acervo. ";
    a.href="arquivo-estatico.html"+(location.hash||"#publicacoes");a.textContent="Abrir a versão estática completa.";
    p.append(a);section.append(p);
    document.documentElement.dataset.rxoReady="error";
    return false;
  });
})();
