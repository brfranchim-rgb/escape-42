/* =========================================================
   CASO 0317 · conteúdo (textos, documentos, e-mails, fichas, telefones)
   Corrente de pistas:
   1) secretária eletrônica (Ramos): a senha do computador é o número do caso (quadro: 0317)
   2) computador: e-mail do Corvo -> puxar a placa do Opala do quadro (BZK-4471) nas fichas e ligar 555 + 4471
   3) telefone 555-4471 (Corvo): provas no arquivo de aço; segredo = hora do encontro com "P." na agenda de Helena
   4) agenda (mesa): segunda 14/03, 23h40 -> 2340 abre o arquivo -> envelope com as provas -> fim
   ========================================================= */
const H = {
  pcPass: '0317', lock: '2340', corvo: '5554471',
  secretaria: [
    { who: 'Delegado Ramos', at: 'hoje, 8h12', text: 'Detetive, aqui é o Ramos. A corregedoria quer o caso da jornalista Helena Duarte, o zero três um sete, resolvido hoje. Reconfiguraram o seu computador: a senha agora é o número do caso, tá no topo do seu quadro. E chegou e-mail daquele seu informante, o Corvo. Me liga no ramal se precisar: cinco cinco cinco, zero um quatro dois.' }
  ],
  mails: [
    { id: 'corvo', from: 'corvo@bbs.sp.br', subj: 'O carro preto', date: '20/03/94 06:51', text: 'Detetive,\n\nO Opala preto da foto do seu quadro é a chave. Puxa a placa no sistema de FICHAS e vê de quem é.\n\nDepois me liga. Meu número muda toda semana: essa semana é 555 seguido dos 4 NÚMEROS DA PLACA.\n\nNão me procura em pessoa.\n-- C.' },
    { id: 'ramos', from: 'ramos@42dp.sp.gov', subj: 'Caso 0317 - prazo', date: '19/03/94 18:20', text: 'Detetive,\n\nA imprensa está em cima. O Diário Paulista publica amanhã que a polícia não fez nada. Quero relatório até o fim do dia.\n\nLembre: Helena esteve aqui no 42 no dia 13, à tarde, pediu para falar com você e eu disse que você estava na rua. Ela esperou no seu escritório uns vinte minutos e foi embora.\n\nRamos'},
    { id: 'jornal', from: 'redacao@diariopaulista.com.br', subj: 'Agenda da Helena', date: '17/03/94 11:02', text: 'Prezado detetive,\n\nNão encontramos a agenda vermelha da Helena na redação. Ela anotava tudo nela, inclusive os encontros com fontes, sempre com hora marcada. Se a polícia encontrar, por favor nos avise.\n\nMarta Lins\nEditora de Política' },
    { id: 'circ', from: 'informatica@42dp.sp.gov', subj: 'Circular: novo sistema SIP', date: '15/03/94 09:00', text: 'Senhores,\n\nO Sistema de Informações Policiais (SIP 2.0) está disponível em todos os terminais. Para consultar fichas, use o programa FICHAS e digite um nome ou uma placa de veículo (sem traço).\n\nSetor de Informática' }
  ],
  fichas: [
    { keys: ['BZK4471', 'BZK-4471', 'OPALA'], text: 'VEÍCULO  ·  PLACA BZK-4471\n\nMarca/modelo: GM Opala Diplomata 4.1\nAno: 1988      Cor: PRETA\nProprietário: CONSTRUTORA PRADO & FILHOS LTDA.\nSócio-diretor: OTÁVIO MENDES PRADO\n\nMultas: 3 (centro, 12/03 e 14/03/94)\nÚltima: 14/03/94 23:52, R. Líbero Badaró\n(estacionado em local proibido)' },
    { keys: ['PRADO', 'OTAVIO', 'OTAVIO PRADO', 'OTÁVIO', 'OTÁVIO PRADO', 'OTAVIO MENDES PRADO', 'OTÁVIO MENDES PRADO', 'CONSTRUTORA PRADO'], text: 'PESSOA  ·  OTÁVIO MENDES PRADO\n\nNascimento: 02/07/1941\nProfissão: vereador (3º mandato)\nPresidente da Comissão de Obras\nSócio oculto: Construtora Prado & Filhos\n\nAntecedentes: nada consta.\nObservação (Corregedoria): denúncia\nanônima de superfaturamento, arquivada.' },
    { keys: ['HELENA', 'HELENA DUARTE', 'DUARTE'], text: 'PESSOA  ·  HELENA DUARTE\n\nNascimento: 21/09/1962\nProfissão: jornalista (Diário Paulista)\n\nSITUAÇÃO: DESAPARECIDA desde 14/03/94\nBoletim: 0317/94 - 42º D.P.\nÚltimo contato: bipe enviado às 23:31\nde orelhão no Viaduto do Chá.' },
    { keys: ['JAIR', 'JAIR SOUZA'], text: 'PESSOA  ·  JAIR SOUZA\n\nPorteiro do Diário Paulista há 11 anos.\nTestemunha no caso 0317.\nAntecedentes: nada consta.' },
    { keys: ['RAMOS', 'DELEGADO RAMOS'], text: 'SERVIDOR  ·  DR. EDUARDO RAMOS\n\nDelegado titular do 42º D.P.\nRamal: 555-0142' },
    { keys: ['CORVO'], text: 'NENHUM REGISTRO.\n\n(apelido não cadastrado no sistema)' },
    { keys: ['MARTA', 'MARTA LINS'], text: 'PESSOA  ·  MARTA LINS\n\nEditora de Política do Diário Paulista.\nTelefone da redação: 555-0199' }
  ],
  notas: 'ANOTAÇÕES.TXT\n\n- Helena saiu da redação 22h50 (porteiro)\n- Bar Estrela 22h15? comprovante na bolsa\n- bipe 23h31 do Viaduto do Chá\n- quem é "P."??\n- Corvo só fala por e-mail\n- pedir à redação a agenda dela',
  lixo: 'FAX_13-03.TXT (recuperado)\n\n"Detetive, tenho as notas fiscais\noriginais. Não confio em ninguém da\ncâmara nem da polícia, menos em você.\nVou deixar uma cópia num lugar que só\nvocê sabe abrir.  -- H."',
  phones: {
    '5554471': { who: 'Corvo', rings: 3, text: 'Então você puxou a placa. O carro é da construtora do vereador Prado. A Helena tinha as notas fiscais originais do viaduto. Dia treze ela esteve aí no seu escritório e escondeu uma cópia no seu arquivo de aço, aquele do cadeado de segredo. O segredo ela tirou da agenda dela: a hora do encontro com o tal de P., hora e minuto, quatro números. A agenda ela esqueceu aí na sua mesa. Não me liga mais.', flag: 'corvo' },
    '5550142': { who: 'Delegado Ramos', rings: 2, text: 'Ramos. Já ouviu meu recado na secretária? A senha do computador é o número do caso. E o Corvo mandou e-mail pra você, leia antes de qualquer coisa.' },
    '5550199': { who: 'Diário Paulista, redação', rings: 2, text: 'Diário Paulista, Marta falando. Detetive? A Helena tinha uma agenda vermelha onde marcava tudo, com hora. Ela disse que ia passar no seu escritório dia treze. Se a agenda estiver aí, procure a segunda-feira, dia catorze.' },
    '5553090': { who: 'Bar Estrela', rings: 4, text: 'Bar Estrela, boa tarde. A moça da foto? Tomou um café aqui dia catorze, umas dez e quinze da noite. Ficou olhando o relógio, disse que tinha encontro no viaduto mais tarde. Mais nada, não.' },
    '5550100': { who: '42º D.P., recepção', rings: 1, text: 'Quarenta e dois, boa tarde. Detetive, o senhor está ligando do seu próprio ramal. Precisa de alguma coisa? O delegado está no ramal zero um quatro dois.' },
    '5551234': { who: 'Pizzaria Bella Napoli', rings: 2, text: 'Bella Napoli, pois não? Ah, é o detetive! A de sempre, meia muçarela, meia calabresa? Quarenta minutos.' },
    '5558294': { who: 'Táxi Paulistano', rings: 2, text: 'Táxi Paulistano, para onde o senhor vai?... Alô? O senhor desligou o rádio de novo, detetive.' },
    '190': { who: 'Polícia Militar', rings: 1, text: 'Polícia Militar, emergência. Detetive, o senhor é da Civil, use o rádio da delegacia. Desligando.' },
    '102': { who: 'Auxílio à lista', rings: 1, text: 'Auxílio à lista, boa tarde. Nosso sistema está fora do ar. Consulte a lista telefônica impressa.' }
  }
};

/* documentos em papel (páginas em HTML) */
const DOCS = {
  pasta: { title: 'Pasta do caso 0317', cls: '', pages: [
    '<div class="stamp">CONFIDENCIAL</div><h3 style="margin-top:16px">BOLETIM DE OCORRÊNCIA Nº 0317/94</h3><p>Natureza: DESAPARECIMENTO DE PESSOA<br>Data do registro: 15/03/1994, 09h40<br>Comunicante: Marta Lins (editora, Diário Paulista)</p><p>Desaparecida: <b>HELENA DUARTE</b>, 31 anos, jornalista. Vista pela última vez saindo da redação do jornal, na Rua Líbero Badaró, às 22h50 de segunda-feira, 14/03/1994, levando um envelope pardo.</p><p>Último contato: mensagem de bipe às 23h31, enviada de um orelhão no Viaduto do Chá: <i>"Ele chegou. Se eu sumir, olhe o arquivo."</i></p>',
    '<h3>RELATÓRIO PRELIMINAR</h3><p>1. Helena investigava o superfaturamento das obras do Viaduto do Chá (matéria de 02/03).</p><p>2. Um Opala preto foi visto rondando a redação no dia 12/03. O porteiro anotou a placa (foto no quadro).</p><p>3. Na bolsa dela, encontrada no viaduto, havia um comprovante do Bar Estrela, 14/03, 22h15.</p><p>4. A agenda pessoal dela (capa vermelha) <b>não</b> foi encontrada.</p><p class="hand">obs.: a redação diz que ela esteve aqui no 42 dia 13. Por quê?</p>',
    '<h3>DILIGÊNCIAS PENDENTES</h3><table><tr><td>Consultar placa do Opala no SIP</td><td>☐</td></tr><tr><td>Contato com o informante "Corvo"</td><td>☐</td></tr><tr><td>Localizar a agenda de H. Duarte</td><td>☐</td></tr><tr><td>Ouvir o barman do Bar Estrela</td><td>☐</td></tr><tr><td>Identificar "P."</td><td>☐</td></tr></table><p style="margin-top:30px" class="hand">Telefones úteis estão na lista telefônica da estante.</p>'
  ] },
  agenda: { title: 'Agenda de Helena Duarte', cls: 'agenda', pages: [
    '<p class="hand" style="font-size:40px;text-align:center;margin-top:120px">Agenda 1994</p><p class="hand" style="text-align:center">Helena Duarte<br>Se encontrar, devolver ao Diário Paulista</p>',
    '<div class="day">MARÇO · semana 7 a 13</div><p><b>Seg 07</b> <span class="hand">pauta: viaduto, 2ª parte</span></p><p><b>Qua 09</b> <span class="hand">10h00 · Câmara (comissão de obras)</span></p><p><b>Sex 11</b> <span class="hand">16h30 · Corvo (telefone)</span></p><p><b>Sáb 12</b> <span class="hand">Opala preto na porta de novo!!</span></p><p><b>Dom 13</b> <span class="hand">15h00 · 42º D.P. — deixar cópia c/ o detetive</span></p>',
    '<div class="day">MARÇO · semana 14 a 20</div><p><b>Seg 14</b> <span class="hand">22h00 · Bar Estrela (esperar)</span></p><p style="margin-left:66px"><span class="hand red" style="font-size:38px">23h40 · encontro com P.</span><br><span class="hand">Viaduto do Chá, lado do Mappin · levar envelope</span></p><p><b>Ter 15</b> <span class="hand">entregar matéria (3ª parte)</span></p><p><b>Qui 17</b> <span class="hand">aniversário da mãe</span></p>',
    '<div class="day">MARÇO · semana 21 a 27</div><p><b>Seg 21</b> <span class="hand">dentista 9h</span></p><p><b>Qua 23</b> <span class="hand">pagar aluguel</span></p><p style="margin-top:60px" class="hand">(o resto da agenda está em branco)</p>'
  ] },
  jornal: { title: 'Diário Paulista', cls: 'jornal', pages: [
    '<div class="mast">DIÁRIO PAULISTA</div><div style="font-size:15px;text-align:center">São Paulo, quarta-feira, 16 de março de 1994 · Cr$ 900,00</div><div class="hl">Repórter do Diário está desaparecida há dois dias</div><p>A jornalista Helena Duarte, 31, autora da série de reportagens sobre as obras do Viaduto do Chá, não é vista desde a noite de segunda-feira. A Polícia Civil abriu o inquérito 0317 no 42º Distrito Policial.</p><p>Colegas contam que Helena preparava a terceira parte da série, com documentos que, segundo ela, ligariam um vereador às notas fiscais superfaturadas. Procurado, o presidente da Comissão de Obras, vereador Otávio Prado, disse que "não comenta boatos".</p>'
  ] },
  lista: { title: 'Lista telefônica · São Paulo 1994', cls: 'lista', pages: [
    '<div class="pg"><h3>LISTA TELEFÔNICA · CENTRO</h3><p>Bares, jornais, órgãos públicos e serviços. Prefixo da região: 555.</p><table><tr><td>42º Distrito Policial (recepção)</td><td>555-0100</td></tr><tr><td>42º D.P. · Delegado titular</td><td>555-0142</td></tr><tr><td>Auxílio à lista</td><td>102</td></tr><tr><td>Bar Brahma</td><td>555-3011</td></tr><tr><td><b>Bar Estrela</b> (R. Líbero Badaró)</td><td>555-3090</td></tr><tr><td>Bella Napoli Pizzaria</td><td>555-1234</td></tr></table></div>',
    '<div class="pg"><h3>LISTA TELEFÔNICA · CENTRO</h3><table><tr><td>Câmara Municipal · gabinetes</td><td>555-6000</td></tr><tr><td>Construtora Prado &amp; Filhos</td><td>555-6611</td></tr><tr><td><b>Diário Paulista</b> · redação</td><td>555-0199</td></tr><tr><td>Mappin · Praça Ramos</td><td>555-2400</td></tr><tr><td>Polícia Militar</td><td>190</td></tr><tr><td>Táxi Paulistano</td><td>555-8294</td></tr></table><p class="hand" style="margin-top:20px">(anotado à caneta) Corvo: número muda toda semana</p></div>'
  ] },
  calendario: { title: 'Calendário', cls: '', pages: ['<h3>MARÇO 1994</h3><p>O calendário da parede tem os dias riscados até o dia 13. O dia <b>14</b>, segunda-feira, está circulado em vermelho.</p><p class="hand">Hoje é domingo, 20 de março.</p>'] },
  mapa: { title: 'Mapa de São Paulo', cls: '', pages: ['<h3>MAPA DE SÃO PAULO · 1994</h3><p>Um mapa antigo da cidade, emoldurado. Alguns alfinetes vermelhos marcam casos antigos do distrito: Brás, Sé, Bom Retiro, Barra Funda.</p><p class="hand">Nada sobre o caso 0317 aqui.</p>'] },
  envelope: { title: 'Envelope pardo de Helena', cls: '', pages: [
    '<p class="hand" style="font-size:34px">Detetive,</p><p class="hand">se você abriu esta gaveta, eu não voltei. Dentro estão as cópias das notas fiscais da Construtora Prado &amp; Filhos aprovadas pela Comissão de Obras: o viaduto custou o triplo e a diferença foi para a conta do vereador Otávio Prado.</p><p class="hand">Hoje à noite vou encontrar "P." no viaduto. Ele acha que vou vender o silêncio. Vou gravar tudo.</p><p class="hand" style="text-align:right">Helena — 13/03/94</p>',
    '<div class="stamp">PROVAS</div><h3 style="margin-top:16px">CONTEÚDO DO ENVELOPE</h3><table><tr><td>Notas fiscais nº 4471 a 4520 (cópias)</td><td>50 fls.</td></tr><tr><td>Fotos: Prado recebendo pasta (12/03)</td><td>6</td></tr><tr><td>Fita cassete "14/03 23h40"</td><td>1</td></tr></table><p>Com isso o caso 0317 tem nome, motivo e prova. O mandado contra Otávio Mendes Prado pode ser pedido hoje.</p>'
  ] }
};

/* rótulos e textos curtos de cada ponto de interação */
const SPOTS = {
  computador: 'Usar o computador', telefone: 'Usar o telefone', secretaria: 'Ouvir a secretária eletrônica', pasta: 'Ler a pasta do caso',
  agenda: 'Ler a agenda vermelha', quadro: 'Examinar o quadro', arquivo: 'Arquivo de aço · segredo', lista: 'Pegar a lista telefônica',
  jornal: 'Ler o jornal', porta: 'Porta', calendario: 'Ver o calendário', mapa: 'Ver o mapa', janela: 'Olhar pela janela'
};
