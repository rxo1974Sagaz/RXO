/* RXO: same collection, Fisher-Yates shuffle and link labels as the original. */
window.RXO = window.RXO || {};
(() => {
  "use strict";
  function coletarPosts() {
    const lista = [];
    Array.from(document.querySelectorAll("h2.h1")).forEach(h => {
      const m = h.textContent.trim().match(/^(\d+)\s*#\s*(.+)$/);
      if (m) lista.push({id:m[1],titulo:m[2]});
    });
    return lista;
  }
  function embaralhar(arr) {
    for (let i=arr.length-1;i>0;i--) {
      const j=Math.floor(Math.random()*(i+1));
      [arr[i],arr[j]]=[arr[j],arr[i]];
    }
    return arr;
  }
  window.RXO.initSuggestions = () => {
    const sorteados=embaralhar(coletarPosts()).slice(0,3);
    sorteados.forEach((post,i) => {
      const a=document.createElement("a");
      a.href="#post"+post.id;
      a.textContent=post.id+"# "+post.titulo;
      document.getElementById("sug"+(i+1)).replaceChildren(a);
    });
  };
})();
