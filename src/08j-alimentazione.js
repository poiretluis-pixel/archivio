/* ===== Alimentazione: diario dei pasti, calorie e macronutrienti del giorno =====
   Ogni alimento mangiato è una voce salute/pasto. L'obiettivo di calorie è quello del piano alimentare in uso. */
const MACRO = [['proteine', 'Proteine', 4], ['carboidrati', 'Carboidrati', 4], ['grassi', 'Grassi', 9]];
const MACRO_BREVI = { proteine: 'Prot. (g)', carboidrati: 'Carb. (g)', grassi: 'Grassi (g)' };
const _fg = new Intl.DateTimeFormat('it-IT', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' });
const fmtGiorno = iso => _fg.format(new Date(tempo(iso)));
const giornoDopo = (iso, n) => { const d = new Date(tempo(iso) + n * MS_G); return isoData(d.getUTCFullYear(), d.getUTCMonth() + 1, d.getUTCDate()); };

function obiettivoKcal() {
  const piani = voci('salute', 'alimentazione').filter(v => v.stato === 'in uso' && v.calorie).sort(perData);
  return piani.length ? piani[piani.length - 1].calorie : null;
}
function totaliPasti(l) {
  const t = { kcal: somma(l.map(v => v.kcal)) };
  for (const [k] of MACRO) t[k] = somma(l.map(v => v[k]));
  return t;
}
/* Pasto proposto quando si aggiunge un alimento: quello dell'ora del giorno. */
function pastoDellOra() {
  const o = new Date().getHours();
  return o < 10 ? 'Colazione' : o < 12 ? 'Spuntino' : o < 15 ? 'Pranzo' : o < 18 ? 'Merenda' : o < 22 ? 'Cena' : 'Dopocena';
}
const ordinePasto = v => { const i = PASTI.indexOf(v.pasto); return i < 0 ? PASTI.length : i; };

function aliDiario(giornoRotta) {
  const giorno = /^\d{4}-\d{2}-\d{2}$/.test(giornoRotta || '') ? giornoRotta : oggi();
  const tutti = voci('salute', 'pasto');
  const delGiorno = tutti.filter(v => v.data === giorno).sort((a, b) => ordinePasto(a) - ordinePasto(b) || (a.creato || '').localeCompare(b.creato || ''));
  const obiettivo = obiettivoKcal(), tot = totaliPasti(delGiorno);
  const aggiungi = () => apriModulo('salute', 'pasto', null, { data: giorno, pasto: giorno === oggi() ? pastoDellOra() : 'Pranzo' });
  const n0 = x => fmtNum(Math.round(x || 0), 0);
  const kcalMacro = somma(MACRO.map(([k, , f]) => tot[k] * f));
  const quota = k => (kcalMacro ? Math.round(tot[k] * MACRO.find(m => m[0] === k)[2] / kcalMacro * 100) : 0);

  const datoKcal = () => {
    if (!obiettivo) return dato('Calorie', n0(tot.kcal) + ' kcal', 'nessun obiettivo: aggiungilo nel piano alimentare in uso');
    const diff = Math.round(tot.kcal - obiettivo);
    const el = dato('Calorie', `${n0(tot.kcal)} su ${n0(obiettivo)} kcal`, diff < 0 ? `mancano ${n0(-diff)} kcal` : diff > 0 ? `${n0(diff)} kcal sopra l'obiettivo` : 'obiettivo raggiunto');
    el.append(h('div', { class: 'barra-kcal', role: 'img', 'aria-label': `${Math.round(tot.kcal / obiettivo * 100)}% dell'obiettivo` }, h('span', { style: `width:${Math.min(100, tot.kcal / obiettivo * 100).toFixed(1)}%` })));
    return el;
  };
  const rigaAlimento = v => h('tr', { class: 'cliccabile', tabindex: 0, title: 'Modifica', onclick: () => apriModulo('salute', 'pasto', v), onkeydown: e => { if (e.key === 'Enter') apriModulo('salute', 'pasto', v); } },
    h('td', {}, v.alimento, v.nota ? h('div', { class: 'attenuato piccolo' }, v.nota) : null),
    h('td', { class: 'num' }, v.grammi != null ? n0(v.grammi) + ' g' : ''),
    h('td', { class: 'num' }, v.kcal != null ? n0(v.kcal) : ''),
    MACRO.map(([k]) => h('td', { class: 'num' }, v[k] != null ? n0(v[k]) : '')));
  const rigaSomma = (testo, l, classe) => { const t = totaliPasti(l); return h('tr', { class: classe }, h('td', {}, testo), h('td', {}), h('td', { class: 'num' }, n0(t.kcal)), MACRO.map(([k]) => h('td', { class: 'num' }, n0(t[k])))); };
  const gruppi = raggruppa(delGiorno, v => v.pasto || 'Altro');

  /* Ultimi 7 giorni con almeno un alimento, fino al giorno mostrato. */
  const giorni = [...new Set(tutti.map(v => v.data))].filter(d => d <= giorno).sort().reverse().slice(0, 7);
  const settimana = giorni.map(d => ({ d, t: totaliPasti(tutti.filter(v => v.data === d)) }));

  return h('div', {},
    h('nav', { class: 'mese-nav azioni', 'aria-label': 'Giorno' },
      h('a', { class: 'btn piccolo', href: '#/alimentazione/' + giornoDopo(giorno, -1), 'aria-label': 'Giorno precedente' }, '‹'),
      h('strong', { class: 'mese-pt' }, fmtGiorno(giorno)),
      h('a', { class: 'btn piccolo', href: '#/alimentazione/' + giornoDopo(giorno, 1), 'aria-label': 'Giorno successivo' }, '›'),
      giorno !== oggi() ? h('a', { class: 'btn piccolo', href: '#/alimentazione' }, 'Oggi') : null,
      btn('Aggiungi alimento', aggiungi, 'primario piccolo')),
    delGiorno.length ? h('div', { class: 'dati' },
      datoKcal(),
      MACRO.map(([k, nome]) => dato(nome, n0(tot[k]) + ' g', `${quota(k)}% delle calorie`))) : null,
    pannello('Pasti del giorno', delGiorno.length ? [
      h('div', { class: 'scorri' }, h('table', { class: 'tabella-pasti' },
        h('thead', {}, h('tr', {}, ['Alimento', 'Quantità', 'kcal', ...MACRO.map(m => MACRO_BREVI[m[0]])].map((x, i) => h('th', { class: i ? 'destra' : '' }, x)))),
        h('tbody', {}, [...gruppi.entries()].map(([p, l]) => [rigaSomma(p, l, 'riga-pasto'), l.map(rigaAlimento)]), rigaSomma('Totale del giorno', delGiorno, 'riga-totale')))),
      delGiorno.some(v => v.stimato) ? h('p', { class: 'attenuato piccolo' }, 'Valori stimati da tabelle nutrizionali medie: l\'ordine di grandezza è affidabile, il singolo grammo no.') : null,
    ] : vuoto(giorno === oggi() ? 'Oggi non hai ancora registrato niente.' : 'Nessun alimento registrato in questo giorno.', btn('Aggiungi alimento', aggiungi, 'primario'))),
    settimana.length > 1 ? pannello('Ultimi giorni registrati', h('div', { class: 'scorri' }, h('table', { class: 'tabella-pasti cliccabile' },
      h('thead', {}, h('tr', {}, ['Giorno', 'kcal', obiettivo ? 'Rispetto all\'obiettivo' : null, ...MACRO.map(m => MACRO_BREVI[m[0]])].filter(Boolean).map((x, i) => h('th', { class: i ? 'destra' : '' }, x)))),
      h('tbody', {}, settimana.map(({ d, t }) => h('tr', { class: d === giorno ? 'attiva' : '', tabindex: 0, onclick: () => { location.hash = '#/alimentazione/' + d; }, onkeydown: e => { if (e.key === 'Enter') location.hash = '#/alimentazione/' + d; } },
        h('td', { class: 'nonspezza' }, fmtData(d)), h('td', { class: 'num' }, n0(t.kcal)),
        obiettivo ? h('td', { class: 'num' }, (t.kcal >= obiettivo ? '+' : '−') + n0(Math.abs(t.kcal - obiettivo))) : null,
        MACRO.map(([k]) => h('td', { class: 'num' }, n0(t[k]))))))))) : null);
}

/* Pagina Alimentazione: linguette Diario, Piano e consigli, Menù settimanale. #/alimentazione/<giorno> apre il diario di quel giorno. */
function vistaAlimentazione(arg) {
  const sez = Object.prototype.hasOwnProperty.call(SEZIONI_ALIMENTAZIONE, arg || '') ? arg || '' : '';
  const corpo = sez === 'piano' ? aliPiano() : sez === 'menu' ? aliMenu() : aliDiario(arg);
  return h('div', {},
    h('div', { class: 'testa' },
      h('div', {}, h('h1', {}, 'Alimentazione'), h('p', { class: 'sotto largo-testo' }, 'Il diario di quello che mangi, con calorie e macronutrienti, il piano alimentare con i consigli e il menù della settimana.'))),
    h('nav', { class: 'schede', 'aria-label': 'Sezioni di Alimentazione' }, Object.entries(SEZIONI_ALIMENTAZIONE).map(([c, nome]) =>
      h('a', { href: '#/alimentazione' + (c ? '/' + c : ''), class: c === sez ? 'attiva' : '', 'aria-current': c === sez ? 'page' : null }, nome))),
    corpo);
}

/* Piano e consigli: i piani in uso, cosa ridurre, cosa va bene, le abitudini e la reintroduzione. */
function aliPiano() {
  const piani = voci('salute', 'alimentazione').filter(v => v.stato === 'in uso').sort(perData).reverse();
  const regole = voci('salute', 'regola').sort((a, b) => (a.ordine ?? 999) - (b.ordine ?? 999) || (a.titolo || '').localeCompare(b.titolo || ''));
  const perGruppo = g => regole.filter(r => r.gruppo === g);
  const nuova = gruppo => apriModulo('salute', 'regola', null, { gruppo });
  const elenco = l => h('ul', { class: 'regole' }, l.map(r => h('li', { tabindex: 0, title: 'Modifica', onclick: () => apriModulo('salute', 'regola', r), onkeydown: e => { if (e.key === 'Enter') apriModulo('salute', 'regola', r); } },
    r.categoria ? h('div', { class: 'categoria' }, r.categoria) : null, h('strong', {}, r.titolo), r.dettaglio ? h('div', { class: 'elenco-nota testo-lungo' }, r.dettaglio) : null)));
  const sezione = (titolo, g, vuotoTesto) => pannello(titolo, perGruppo(g).length ? elenco(perGruppo(g)) : h('p', { class: 'attenuato' }, vuotoTesto), h('div', { class: 'azioni' }, btn('Aggiungi', () => nuova(g), 'piccolo')));
  const prove = voci('salute', 'reintroduzione').sort((a, b) => (a.ordine ?? 999) - (b.ordine ?? 999));
  const esito = e => e === 'ok' ? stato('ok', 'tollerato') : e === 'lieve' ? stato('ritardo', 'sintomi lievi') : e === 'no' ? stato('fuori', 'da evitare') : stato('vuota', 'da provare');
  return [
    pannello('Piano in uso', piani.length ? h('ul', { class: 'elenco' }, piani.map(p => h('li', { class: 'cliccabile', tabindex: 0, onclick: () => apriModulo('salute', 'alimentazione', p) },
      h('div', { class: 'tra' }, h('strong', {}, p.titolo), h('span', { class: 'attenuato' }, [p.calorie ? fmtNum(p.calorie, 0) + ' kcal al giorno' : '', 'dal ' + fmtData(p.data)].filter(Boolean).join(', '))),
      p.sintesi ? h('div', { class: 'elenco-nota testo-lungo' }, p.sintesi) : null))) : h('p', { class: 'attenuato' }, 'Nessun piano alimentare in uso.'),
      h('div', { class: 'azioni' }, btn('Aggiungi piano', () => apriModulo('salute', 'alimentazione', null, { data: oggi(), stato: 'in uso' }), 'piccolo'))),
    h('div', { class: 'colonne-regole' },
      sezione('Cosa ridurre', 'Da ridurre', 'Nessun alimento da ridurre.'),
      sezione('Cosa va bene', 'Va bene', 'Nessun alimento indicato.')),
    sezione('Abitudini', 'Abitudine', 'Nessuna abitudine indicata.'),
    pannello('Reintroduzione', prove.length ? [h('div', { class: 'scorri' }, h('table', { class: 'cliccabile' },
      h('thead', {}, h('tr', {}, ['Gruppo', 'Alimento di prova', 'Iniziata', 'Esito', 'Nota'].map(x => h('th', {}, x)))),
      h('tbody', {}, prove.map(r => h('tr', { tabindex: 0, onclick: () => apriModulo('salute', 'reintroduzione', r) },
        h('td', {}, h('strong', {}, r.gruppo)), h('td', {}, r.alimento || ''), h('td', { class: 'nonspezza' }, r.data ? fmtData(r.data) : ''), h('td', {}, esito(r.esito)), h('td', { class: 'piccolo' }, r.nota || '')))))),
      h('p', { class: 'attenuato piccolo' }, 'Un gruppo alla volta, con porzioni crescenti per tre giorni e due o tre giorni di pausa prima del successivo.')] : h('p', { class: 'attenuato' }, 'Nessuna prova di reintroduzione.'),
      h('div', { class: 'azioni' }, btn('Aggiungi prova', () => apriModulo('salute', 'reintroduzione'), 'piccolo'))),
  ];
}

/* Menù settimanale: un giorno per riga, oggi evidenziato. */
function aliMenu() {
  const l = voci('salute', 'menu').sort((a, b) => GIORNI_MENU.indexOf(a.giorno) - GIORNI_MENU.indexOf(b.giorno));
  const oggiNome = GIORNI_MENU[(new Date().getDay() + 6) % 7];
  const spuntini = l.some(v => v.spuntini);
  const note = [...new Set(l.map(v => v.nota).filter(Boolean))];
  if (!l.length) return pannello('', vuoto('Nessun menù. Aggiungi un giorno alla volta, oppure chiedi a Claude di caricarlo.', btn('Aggiungi un giorno', () => apriModulo('salute', 'menu'), 'primario')));
  return pannello('Menù della settimana' + (l[0].piano ? ', ' + l[0].piano.charAt(0).toLowerCase() + l[0].piano.slice(1) : ''),
    h('div', { class: 'scorri' }, h('table', { class: 'tabella-menu cliccabile' },
      h('thead', {}, h('tr', {}, ['Giorno', 'Colazione', spuntini ? 'Spuntini' : null, 'Pranzo', 'Cena'].filter(Boolean).map(x => h('th', {}, x)))),
      h('tbody', {}, l.map(v => h('tr', { class: v.giorno === oggiNome ? 'oggi' : '', tabindex: 0, title: 'Modifica', onclick: () => apriModulo('salute', 'menu', v), onkeydown: e => { if (e.key === 'Enter') apriModulo('salute', 'menu', v); } },
        h('td', {}, h('strong', {}, v.giorno), v.giorno === oggiNome ? h('div', { class: 'attenuato piccolo' }, 'oggi') : null),
        h('td', { 'data-et': 'Colazione' }, v.colazione || ''), spuntini ? h('td', { 'data-et': 'Spuntini' }, v.spuntini || '') : null, h('td', { 'data-et': 'Pranzo' }, v.pranzo || ''), h('td', { 'data-et': 'Cena' }, v.cena || '')))))),
    note.map(n => h('p', { class: 'attenuato piccolo' }, n)),
    h('div', { class: 'azioni' }, btn('Aggiungi un giorno', () => apriModulo('salute', 'menu'), 'piccolo')));
}

/* Riquadro nella pagina Salute: calorie di oggi e collegamento al diario. */
function pannelloAlimentazioneOggi() {
  const l = voci('salute', 'pasto'); if (!l.length) return null;
  const t = totaliPasti(l.filter(v => v.data === oggi())), ob = obiettivoKcal();
  return pannello('Alimentazione di oggi', h('div', { class: 'dati' },
    dato('Calorie', fmtNum(Math.round(t.kcal), 0) + (ob ? ` su ${fmtNum(ob, 0)}` : '') + ' kcal', t.kcal ? null : 'niente registrato oggi'),
    MACRO.map(([k, nome]) => dato(nome, fmtNum(Math.round(t[k]), 0) + ' g'))),
    h('div', { class: 'azioni' }, h('a', { class: 'btn piccolo', href: '#/alimentazione' }, 'Apri il diario alimentare')));
}
