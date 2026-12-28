# RXO — modularização do acervo de 1.000 artigos

Data: 28/12/2026. Branch de desenvolvimento: `refactor/rxo1000-modular`.
Backup: `backup/pre-modularizacao-2026-12-28`, commit original `470e792165826419f1e5b59b1a0c3f1fc242a07e`.

## Estrutura
- `index.html`: estrutura da página, cabeçalho, navegação, rodapé e seções que não são artigos.
- `artigos/001.html` a `artigos/1000.html`: fragmentos HTML originais, fonte de verdade editorial. Preservam inclusive particularidades do código histórico.
- `catalogo/catalogo.json`: número, título, cabeçalho, data (null quando ausente no original), categorias, caminhos, hashes e referências de mídia.
- `catalogo/manifesto.json` e `catalogo/lotes/`: manifesto e 20 lotes gerados, de 50 artigos cada, para reduzir a quantidade de requisições.
- `styles.css`: folha de estilos original, sem alterações; estilos inline históricos preservados.
- `assets/js/article-loader.js`: carregamento e validação dos lotes, recuperação pelos fragmentos individuais.
- `assets/js/navigation.js`: busca, navegação, atualização e links diretos.
- `assets/js/suggestions.js`: sugestões aleatórias.
- `arquivo-estatico.html`: cópia estática gerada, funcional sem JavaScript; na migração inicial é idêntica, byte por byte, ao index anterior.

## Rotina editorial
1. Edite unicamente o fragmento correspondente em `artigos/` (mantenha número, âncora e markup).
2. Atualize os recursos de mídia pertinentes, se necessário.
3. Execute `python3 tools/build_catalog.py` na raiz do clone. Os lotes, catálogos e fallback estático são regenerados a partir da fonte editorial. Não edite esses arquivos gerados manualmente.
4. Execute os testes e revise o diff antes do commit.
5. O acervo deve manter exatamente 1.000 artigos. A ferramenta de geração valida a sequência e uma imagem por artigo, como na base inicial.

## Validação
- Os 1.000 arquivos concatenados equivalem exatamente à região de publicações original (4.302.404 bytes).
- Index: de 4.327.929 para 22.302 bytes; redução de 99,48% no arquivo inicial, não no total transferido.
- 1.000 imagens referenciadas, 10 elementos de áudio, 10 fontes de áudio, 10 iframes de vídeo; 982 datas explícitas, 18 ausentes; duas categorias históricas.
- 57/57 verificações em Chromium headless, com comparação do DOM completo, destinos dos links, busca, navegação, sugestões, atualização, acesso direto e recuperação de falhas. 16 pares de capturas desktop e celular: 14 pares idênticos e 2 diferiram em 4 pixels cada, abaixo da tolerância de 0,002%.
- Resultados detalhados em `docs/resultados-testes.json`. Para repetir: `pip install playwright pillow`, `python -m playwright install chromium`, `python tools/test_browser.py` (opcional `--browser /caminho/chromium`). Teste local em servidor HTTP, com amostras reais de imagens e placeholders idênticos nas demais, fontes remotas bloqueadas e sem reprodução de mídia remota.

## Limites e implantação
O fluxo normal ainda carrega o acervo inteiro, para manter busca e navegação originais; não é virtualização nem paginação. A estrutura principal passou a depender de JavaScript para renderizar os artigos, com fallback estático no caso de falha ou ausência de JS. Eventuais efeitos de indexação por buscadores, cache em produção, serviços externos e reprodução efetiva de áudio/vídeo devem ser avaliados em homologação pública. O site em produção e a branch main não foram alterados por esta migração.

## Correção posterior de navegação — 28/12/2026
Relato: busca pelo 550 posicionava a leitura em artigo anterior. Reprodução controlada: após a busca, nove imagens anteriores aumentaram de altura com atraso superior a quatro segundos. A versão anterior deslocou a âncora em 7.200,22 px; a atualização manteve o título a 0,22 px do topo. O teste desabilitou a ancoragem nativa para simular uma condição adversa de carregamento.
A navegação identifica unicamente os títulos numerados, alinha imediatamente e mantém a posição durante alterações tardias de layout, até interação explícita do leitor. A busca manual, Enter, links diretos e a rolagem livre após interação foram conferidos. O botão antigo de Ideias & Opiniões foi substituído por Livro A Quebra, apontando ao PDF original já vinculado no perfil. O destino retornou HTTP 200. O fallback estático também recebeu essas duas alterações intencionais e, portanto, deixa de ser idêntico ao index anterior fora da seção de artigos. O backup original continua intacto; os 1.000 fragmentos, catálogo e lotes continuam sem alterações. Evidências dos 36 testes em `docs/resultados-busca-2026-12-28.json`. Os resultados anteriores de equivalência são um registro histórico da primeira migração.
A bateria de equivalência atualizada (58/58) usa o fallback estático do mesmo commit como referência visual. Execute `python tools/test_browser.py` e, para regressões de navegação, `python tools/test_search.py`. Os resultados atualizados estão em `docs/resultados-regressao-2026-12-28.json`.
