// Crta maketu BiH: nagnutu 3D ploču dok se gleda cijela mapa, a ravnu kartu kad se izabere vozilo.
//
// Svaka tačka ima mjesto u "svijetu" (ravan ploče, 1 jedinica je oko 1,1 km). Kamera kaže kako se svijet
// preslikava na ekran: centar pogleda, uvećanje s, ugao okretanja, nagib (1 = gledamo odozgo) i
// visina (1 = stubići i debljina ploče se vide, 0 = sve je ravno). Prelaz iz 3D u 2D je samo
// postepena promjena tih brojeva.
//
// Da radi glatko i na slabijem uređaju, ploča, sjena i ceste su u posebnim slojevima koji se ponovo
// crtaju samo kad se pomjeri kamera. Dok teče dan mijenja se samo sloj #zivo.

import { $, $$, MIRNO, broj, cist, sat } from './pomoc.js';

const MODEL = { ugao: 0, nagib: 0.56, visina: 1 };
const RAVNO = { ugao: 0, nagib: 1, visina: 0 };
const DEBLJINA = 26;          // debljina ploče u pikselima
const NAJVECE_UVECANJE = 260;
const KARTON = 392;           // širina kartona s rasporedom, zajedno s razmakom
const RUB = 0.3;              // podloga je sa svake strane za ovoliki dio veća od scene (isto piše u stil.css)
const VELIKI_GRADOVI = ['Sarajevo', 'Banja Luka', 'Mostar', 'Tuzla', 'Zenica', 'Bihać', 'Trebinje', 'Livno'];
export const uzak = matchMedia('(max-width:860px)');

const scena = $('#scena');
const zivo = $('#zivo');
const uzivo = {};             // funkcije koje poziva stranica: naIzbor, naMapu, naMarker, naVrijeme

let podloga;                  // granica, rijeke, ceste i gradovi iz podloga.json
let mreza = [];               // svi putevi, za uvećanu ravnu kartu
let detaljno = false;         // da li su na podlozi nacrtani i sporedni putevi
let nacrtana;                 // matrica kamere s kojom je podloga zadnji put nacrtana
let inst;                     // instanca koja se prikazuje
let obris = [];               // rub ploče u svijetu
let rute = [];
let stubici = [];
let kamera = { cx: 0, cy: 0, ex: 0, ey: 0, s: 1, ...MODEL };
let sirina = 0, visina = 0;   // veličina scene u pikselima
let nacin = 'model';          // 'model' (3D), 'ruta' (2D, jedno vozilo) ili 'nova' (2D, postavljanje marketa)
let izabrana = null;
let samo = null;             // ruta koja se jedina crta: izabrana, i još dok se kamera vraća s nje
let sada = 0;

// ---------- svijet i ekran ----------

const uSvijet = ([sir, duz]) => [(duz - 17.72) * 72, (43.93 - sir) * 100];
const izSvijeta = ([x, y]) => [43.93 - y / 100, 17.72 + x / 72];
const uRavni = ([x, y]) => [(x - 50) * 1.6, (50 - y) * 1.6];   // benchmark tačke su od 0 do 100
const mjesto = tacka => (inst.ravan ? uRavni(tacka) : uSvijet(tacka));

/** Tačka svijeta -> piksel na ekranu. z je visina iznad ploče u pikselima. */
function naEkran([x, y], z = 0) {
  const c = Math.cos(kamera.ugao), s = Math.sin(kamera.ugao), a = x - kamera.cx, b = y - kamera.cy;
  return [kamera.ex + (a * c - b * s) * kamera.s, kamera.ey + (a * s + b * c) * kamera.s * kamera.nagib - z];
}

/** Obrnuto od naEkran, samo za ravnu kartu (bez okretanja i nagiba). */
const saEkrana = ([px, py]) => [kamera.cx + (px - kamera.ex) / kamera.s, kamera.cy + (py - kamera.ey) / kamera.s];

/** Isto preslikavanje kao naEkran, ali zapisano kao SVG matrica, da pregledač sam pomjeri cijeli crtež. */
function matrica(dolje = 0) {
  const c = Math.cos(kamera.ugao), s = Math.sin(kamera.ugao), [x0, y0] = naEkran([0, 0]);
  return `matrix(${[kamera.s * c, kamera.s * kamera.nagib * s, -kamera.s * s, kamera.s * kamera.nagib * c, x0, y0 + dolje]})`;
}

const zapis = ([x, y], decimala = 1) => `${x.toFixed(decimala)} ${y.toFixed(decimala)}`;
const linija = (tacke, decimala = 1) => 'M' + tacke.map(t => zapis(t, decimala)).join('L');

/** Izbacuje tačke koje su bliže od razmak prethodnoj. Prva i zadnja uvijek ostaju. */
function prorijedi(tacke, razmak) {
  const ostaju = [tacke[0]];
  for (const t of tacke.slice(1, -1)) {
    const p = ostaju.at(-1);
    if (Math.hypot(t[0] - p[0], t[1] - p[1]) >= razmak) ostaju.push(t);
  }
  ostaju.push(tacke.at(-1));
  return ostaju;
}

/** Pravougaonik oko tačaka: [najmanje x, najmanje y, najveće x, najveće y]. */
function okvir(tacke) {
  const o = [Infinity, Infinity, -Infinity, -Infinity];
  for (const [x, y] of tacke) {
    if (x < o[0]) o[0] = x;
    if (y < o[1]) o[1] = y;
    if (x > o[2]) o[2] = x;
    if (y > o[3]) o[3] = y;
  }
  return o;
}

// ---------- kamera ----------

function kameraModela() {
  const r = Math.max(...obris.map(t => Math.hypot(...t)));
  const s = Math.min(sirina * 0.5 / r, visina * 0.425 / r / MODEL.nagib);
  return { cx: 0, cy: 0, ex: sirina / 2, ey: visina * 0.56, s, ...MODEL };
}

/** Ravna kamera u kojoj se vide sve date tačke. Desno ostaje mjesta za karton, dolje za dugmad. */
function kameraZa(tacke, najvise = NAJVECE_UVECANJE) {
  const [x1, y1, x2, y2] = okvir(tacke);
  const rub = uzak.matches ? 34 : 56, desno = uzak.matches ? rub : KARTON + rub, dolje = 84;
  const w = sirina - rub - desno, h = visina - rub - dolje;
  const s = Math.min(w / (x2 - x1 || 0.01), h / (y2 - y1 || 0.01), najvise);
  return { cx: (x1 + x2) / 2, cy: (y1 + y2) / 2, ex: rub + w / 2, ey: rub + h / 2, s, ...RAVNO };
}

function ciljKamere() {
  if (nacin === 'nova') return kameraZa(obris);
  if (nacin === 'ruta') return kameraZa(rute[izabrana].dionice.flatMap(d => d.tacke), 90);
  return kameraModela();
}

let animacija = 0;
function idi(cilj, trajanje = 700, naKraju = () => {}) {
  cancelAnimationFrame(animacija);
  const od = { ...kamera }, pocetak = performance.now();
  const korak = sad => {
    const q = MIRNO || !trajanje ? 1 : Math.min(1, (sad - pocetak) / trajanje);
    const e = q < 0.5 ? 4 * q ** 3 : 1 - (2 - 2 * q) ** 3 / 2; // sporo krene, ubrza, pa sporo stane
    for (const k of ['ex', 'ey', 'ugao', 'nagib', 'visina']) kamera[k] = od[k] + (cilj[k] - od[k]) * e;
    // Uvećanje se množi, a ne sabira, inače bi zum na početku jurio. Centar pogleda prati uvećanje.
    kamera.s = od.s * (cilj.s / od.s) ** e;
    const p = Math.abs(cilj.s / od.s - 1) < 0.01 ? e : (1 / od.s - 1 / kamera.s) / (1 / od.s - 1 / cilj.s);
    kamera.cx = od.cx + (cilj.cx - od.cx) * p;
    kamera.cy = od.cy + (cilj.cy - od.cy) * p;
    crtajKameru();
    if (q < 1) animacija = requestAnimationFrame(korak); else naKraju();
  };
  korak(pocetak);
}

// ---------- podloga: miruje dok se kamera ne pomjeri ----------

function napraviPodlogu() {
  if (inst.ravan && nacin !== 'nova') obris = [[-88, -88], [88, -88], [88, 88], [-88, 88]];
  else obris = podloga.granica.map(uSvijet);
  const rub = linija(obris, 2) + 'Z';
  const sve = lista => lista.map(l => linija(l.map(uSvijet), 2)).join('');

  $('#sjena').innerHTML = `<defs><filter id="meko" x="-20%" y="-20%" width="140%" height="150%"><feGaussianBlur stdDeviation="16"/></filter></defs>
    <g filter="url(#meko)"><path d="${rub}" fill="#041a1f"/></g>`;
  for (const id of ['#ploca-vece', '#ploca-dan']) $(id).innerHTML = `<path class="bok"/><path class="lice" d="${rub}"/>`;

  let crtez;
  if (inst.ravan && nacin !== 'nova') {
    const podjela = Array.from({ length: 11 }, (_, i) => -80 + i * 16);
    crtez = `<path class="magistrala" d="${podjela.map(p => `M${p} -80V80M-80 ${p}H80`).join('')}"/>`;
  } else {
    crtez = `<path class="rijeka" d="${sve(podloga.rijeke)}"/><g class="grubo"><path class="magistrala" d="${sve(podloga.magistrale)}"/><path class="autoput" d="${sve(podloga.autoputevi)}"/></g>
      <g class="detaljno"><path class="lokalni"/><path class="regionalni"/><path class="magistrala"/><path class="autoput"/></g>`;
  }
  $('#podloga').innerHTML = `<g class="ravan">${crtez}</g><g class="ravan" id="planovi"></g>`;
  detaljno = false;
}

/** Bok ploče: od svake ivice ruba četverougao nadolje. Svi idu u istom smjeru, da se u SVG-u ne ponište. */
function bokPloce() {
  const h = DEBLJINA * kamera.visina;
  if (h < 0.5) return '';
  const t = obris.map(p => naEkran(p));
  let d = '';
  for (let i = 0; i < t.length; i++) {
    let a = t[i], b = t[(i + 1) % t.length];
    if (a[0] > b[0]) [a, b] = [b, a];
    d += `M${zapis(a)}L${zapis(b)}l0 ${h.toFixed(1)}L${zapis([a[0], a[1] + h])}Z`;
  }
  return d;
}

/** Natpisi gradova: veliki uvijek, ostali na uvećanoj karti, i to samo ako se ne preklapaju. */
function gradovi() {
  if (inst.ravan && nacin !== 'nova') return '';
  // Natpis ne smije preko centra ni preko krugova s brojevima.
  const krugovi = nacin === 'ruta' ? [naEkran(mjesto(inst.centar.tacka)), ...krugoviStanica]
    : nacin === 'nova' ? [postavljeni.centar, ...postavljeni.marketi.map(m => m.ll)].map(t => naEkran(uSvijet(t))) : [];
  const zauzeto = krugovi.map(([x, y]) => ({ x, y: y + 4, w: 13 }));
  const svi = [...podloga.gradovi].sort((a, b) => VELIKI_GRADOVI.includes(b.ime) - VELIKI_GRADOVI.includes(a.ime));
  return svi.map(({ ime, tacka }) => {
    if (!VELIKI_GRADOVI.includes(ime) && (nacin === 'model' || kamera.s < 5)) return '';
    const [x, sredina] = naEkran(uSvijet(tacka)), w = ime.length * 4 + 6;
    if (x < -w || sredina < 0 || x > sirina + w || sredina > visina + 20) return '';
    const slobodno = y => !zauzeto.some(z => Math.abs(z.x - x) < z.w + w && Math.abs(z.y - y) < 17);
    const y = [sredina + 17, sredina - 12].find(slobodno); // ispod grada, a ako je zauzeto onda iznad
    if (y === undefined) return '';
    zauzeto.push({ x, y, w });
    return `<text x="${x.toFixed(1)}" y="${y.toFixed(1)}">${ime}</text>`;
  }).join('');
}

/** Regionalni i lokalni putevi za uvećanu kartu, samo oni u vidnom polju i malo oko njega. */
function crtajDetalje() {
  const [x1, y1] = saEkrana([-RUB * sirina, -RUB * visina]), [x2, y2] = saEkrana([(1 + RUB) * sirina, (1 + RUB) * visina]);
  const klase = ['', '', '', '']; // autoput, magistralni, regionalni, lokalni
  detaljno = nacin !== 'model' && kamera.s > 7 && mreza.length > 0 && !(inst.ravan && nacin !== 'nova');
  if (detaljno) {
    for (const { klasa, okvir: o, d, grubo } of mreza) {
      if (klasa === 3 && kamera.s < 14) continue;
      if (o[0] < x2 && o[2] > x1 && o[1] < y2 && o[3] > y1) klase[klasa] += kamera.s < 25 ? grubo : d;
    }
  }
  $$('.detaljno path').forEach((el, i) => el.setAttribute('d', klase[3 - i]));
  if ($('.grubo')) $('.grubo').style.display = detaljno ? 'none' : '';
}

let cekaDetalje = 0;
function detaljiKasnije() {
  clearTimeout(cekaDetalje);
  cekaDetalje = setTimeout(() => { crtajDetalje(); nacrtajPodlogu(); }, 120);
}

function nacrtajPodlogu() {
  const m = matrica();
  nacrtana = new DOMMatrix(m);
  $$('#podloga .ravan').forEach(g => g.setAttribute('transform', m));
  $('#podloga').style.transform = '';
}

/** Sa sporednim putevima na podlozi ima i pola megabajta linija, pa bi crtanje na svakom pomaku štekalo.
 *  Zato se dok se karta vuče ili zumira samo pomjera već nacrtana slika, a oštro se nacrta kad stane. */
function pomjeriPodlogu() {
  if (!detaljno) return nacrtajPodlogu();
  const m = new DOMMatrix(matrica()).multiply(nacrtana.inverse());
  const a = m.transformPoint({ x: -RUB * sirina, y: -RUB * visina });
  const b = m.transformPoint({ x: (1 + RUB) * sirina, y: (1 + RUB) * visina });
  const pokriva = a.x <= 0 && a.y <= 0 && b.x >= sirina && b.y >= visina;
  if (pokriva && m.a < 2.5) { $('#podloga').style.transform = m; return; }
  crtajDetalje(); // slika je premala ili previše uvećana
  nacrtajPodlogu();
}

async function ucitajMrezu() {
  const { cvorovi, dionice } = await (await fetch('putevi_bih.json')).json();
  mreza = dionice.map(([a, b, klasa, , tacke]) => {
    const t = [cvorovi[a], ...tacke, cvorovi[b]].map(uSvijet);
    return { klasa, okvir: okvir(t), d: linija(t, 3), grubo: linija(prorijedi(t, 0.15), 2) };
  });
  if (inst) detaljiKasnije();
}

function crtajSjenu() {
  const prava = kamera;
  kamera = kameraModela(); // sjena postoji samo u 3D, pa je uvijek nacrtana za taj pogled
  $('#sjena g path').setAttribute('transform', matrica(DEBLJINA + 22));
  kamera = prava;
}

/** Sve što zavisi od kamere. */
function crtajKameru() {
  const m = matrica(), bok = bokPloce();
  for (const id of ['#ploca-vece', '#ploca-dan']) {
    $('.lice', $(id)).setAttribute('transform', m);
    $('.bok', $(id)).setAttribute('d', bok);
  }
  pomjeriPodlogu();
  $('#predjeno')?.setAttribute('transform', m);
  detaljiKasnije();
  if (nacin === 'nova') crtajMarkere(); else crtajStanice();
  if ($('#gradovi')) $('#gradovi').innerHTML = gradovi();
  if (nacin === 'nova') return;
  crtajStubice();
  crtajLuk();
  crtajVrijeme(sada);
}

// ---------- rute ----------

const PALETA = ['#c43a22', '#177a88', '#9c6200', '#2d5da8', '#54771a', '#b23a6f', '#6a4ea1', '#0a7a53', '#8a5a2e', '#4a5a60'];
/** Do deset vozila boje su ručno birane, a za više se ravnomjerno uzimaju s kruga boja. */
export function bojeRuta(n) {
  if (n <= PALETA.length) return PALETA.slice(0, n);
  return Array.from({ length: n }, (_, i) => `oklch(${i % 2 ? 0.53 : 0.45} 0.13 ${(25 + i * 360 / n) % 360})`);
}

/** Jedna vožnja od mjesta do mjesta: tačke puta, pređena dužina do svake tačke i gotov SVG zapis.
 *  kraj[k] je broj znakova zapisa do tačke k, pa se pređeni dio puta dobije običnim sječenjem teksta. */
function dionica(put, od, kraj, razmak) {
  const tacke = prorijedi(put.map(mjesto), razmak);
  const duzine = [0], kraj_zapisa = [];
  let d = '';
  tacke.forEach((t, k) => {
    if (k) duzine.push(duzine[k - 1] + Math.hypot(t[0] - tacke[k - 1][0], t[1] - tacke[k - 1][1]));
    d += (k ? 'L' : 'M') + zapis(t, 3);
    kraj_zapisa.push(d.length);
  });
  return { tacke, duzine, d, kraj: kraj_zapisa, od, do: kraj };
}

/** Pripremi rutu za crtanje. putevi: "od>do" -> tačke; razmak: gušće tačke trebaju samo na ravnoj karti. */
function pripremi(ruta, putevi, razmak) {
  const dionice = [];
  let odakle = 'DEPOT', polazak = inst.centar.od;
  for (const [id, dolazak, pocetak] of ruta.stanice) {
    dionice.push(dionica(putevi[`${odakle}>${id}`], polazak, dolazak, razmak));
    odakle = id;
    polazak = pocetak + inst.marketi[id].istovar;
  }
  dionice.push(dionica(putevi[`${odakle}>DEPOT`], polazak, ruta.povratak, razmak));
  return dionice;
}

/** Gdje je vozilo u trenutku t: i = redni broj dionice, k = zadnja pređena tačka na njoj. */
function polozaj(dionice, t) {
  let i = dionice.findIndex(d => t < d.do);
  if (i < 0) i = dionice.length - 1;
  const d = dionice[i];
  const dio = Math.max(0, Math.min(1, (t - d.od) / (d.do - d.od || 1))); // prije polaska stoji na početku
  const predjeno = dio * d.duzine.at(-1);
  let k = 0, desno = d.duzine.length - 1; // binarna pretraga po pređenoj dužini
  while (desno - k > 1) {
    const s = (k + desno) >> 1;
    if (d.duzine[s] <= predjeno) k = s; else desno = s;
  }
  const a = d.tacke[k], b = d.tacke[desno], q = (predjeno - d.duzine[k]) / (d.duzine[desno] - d.duzine[k] || 1);
  return { i, k, tacka: [a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q] };
}

function crtajPlanove() {
  // Prozirna široka linija ispod vidljive služi samo da se ruta lakše pogodi mišem ili prstom.
  $('#planovi').innerHTML = rute.map((r, i) => {
    const d = r.dionice.map(x => x.d).join('');
    return `<g data-ruta="${i}" style="--c:${r.boja}"><path class="meta" d="${d}"/><path class="plan" d="${d}"/></g>`;
  }).join('');
}

const STRANE = [1, 2, 3, 4].map(i => `<path class="strana${i}"/>`).join('');

function napraviZivo() {
  if (nacin === 'nova') {
    zivo.innerHTML = '<g id="gradovi"></g><g id="markeri"></g>';
    return;
  }
  const marketi = Object.values(inst.marketi), najvise = Math.max(...marketi.map(m => m.kg));
  const velicina = uzak.matches ? 0.6 : 1, r = marketi.length > 40 ? 4.5 : 6.5;
  const stubic = (id, i, k, boja) => {
    const m = inst.marketi[id], h = (12 + 46 * m.kg / najvise) * velicina;
    return `<g class="stubic" data-ruta="${i}" data-id="${id}" data-k="${k}" data-h="${h}" style="--c:${boja}">
      <title>${cist(m.ime)}${m.ulica ? ', ' + cist(m.ulica) : ''}: ${broj(m.kg)}${inst.ravan ? '' : ' kg'}</title><line/><circle r="${r}"/></g>`;
  };
  // Kad još nema ruta (npr. neuspjeh), marketi se ipak vide, samo bez boje vozila.
  const lista = rute.length
    ? rute.flatMap((ruta, i) => ruta.stanice.map(([id], k) => stubic(id, i, k, ruta.boja)))
    : Object.keys(inst.marketi).map(id => stubic(id, '', Infinity, '#fff'));

  zivo.innerHTML = `<g class="ravan" id="predjeno">${rute.map((ruta, i) => `<path data-ruta="${i}" style="--c:${ruta.boja}"/>`).join('')}</g>
    <g id="gradovi">${gradovi()}</g><path id="sjene"/><g id="stubici">${lista.join('')}</g><g id="zgrada" style="--c:#36525a"></g>
    <g id="auta">${rute.map((ruta, i) => `<g class="auto" data-ruta="${i}" style="--c:${ruta.boja}"><path class="tockovi"/>${STRANE.repeat(dijelovi(ruta).length)}<text>${i + 1}</text></g>`).join('')}</g>
    <g id="stanice"></g><g id="luk"></g>`;
  $('#predjeno').setAttribute('transform', matrica());
  stubici = $$('.stubic').map(el => ({
    el, linija: $('line', el), krug: $('circle', el), h: +el.dataset.h, k: +el.dataset.k,
    ruta: el.dataset.ruta === '' ? null : +el.dataset.ruta, svijet: mjesto(inst.marketi[el.dataset.id].tacka),
  }));
  // Bliži stubić (niže na ekranu) crta se preko daljeg. Maketa se ne okreće, pa je dovoljno poredati ih jednom.
  const dubina = ([x, y]) => x * Math.sin(MODEL.ugao) + y * Math.cos(MODEL.ugao);
  stubici.sort((a, b) => dubina(a.svijet) - dubina(b.svijet));
  $('#stubici').append(...stubici.map(p => p.el));
  rute.forEach((ruta, i) => Object.assign(ruta, { auto: $$('.auto')[i], trag: $$('#predjeno path')[i], spojeno: { i: -1 }, zadnje: '' }));
  crtajStubice();
  crtajStanice();
  crtajLuk();
}

function crtajStubice() {
  for (const p of stubici) {
    if (samo !== null && p.ruta !== samo) continue;
    p.ekran = naEkran(p.svijet);
    const h = p.h * kamera.visina;
    p.el.setAttribute('transform', `translate(${zapis(p.ekran)})`);
    p.linija.setAttribute('y2', -h);
    p.krug.setAttribute('cy', -h);
  }
}

const znakCentra = tacka => `<g class="centar" transform="translate(${zapis(tacka)})"><circle r="15"/><path transform="translate(-9 -10) scale(.75)" d="M3 21V9l9-6 9 6v12h-5v-8H8v8z"/></g>`;

/** Tijelo koje cijelom širinom ima isti profil gledan sa strane: sanduk, kabina, zgrada.
 *  profil: tačke [naprijed, gore] u pikselima, od zadnjeg donjeg ugla prema naprijed. Prednje staklo je ivica
 *  s rednim brojem staklo. Vraća SVG zapise vidljivih strana: [bokovi, prednja i zadnja, krov, staklo]. */
function tijelo([x, y], smjer, { profil, pola, staklo }, k) {
  const c = Math.cos(smjer), s = Math.sin(smjer), strane = ['', '', '', ''];
  const ekran = v => profil.map(([u, h]) => naEkran([x + (u * c - v * s) * k / kamera.s, y + (u * s + v * c) * k / kamera.s], h * k * kamera.visina));
  const lijevo = ekran(-pola), desno = ekran(pola);
  const dodaj = (t, vrsta) => {
    // Površina s predznakom: strana okrenuta od nas ima tačke u obrnutom smjeru, pa se ne crta.
    const povrsina = t.reduce((zbir, [x1, y1], i) => { const [x2, y2] = t[(i + 1) % t.length]; return zbir + x1 * y2 - x2 * y1; }, 0);
    if (povrsina < -1) strane[vrsta] += linija(t) + 'Z';
  };
  dodaj(desno, 0);
  dodaj([...lijevo].reverse(), 0);
  profil.forEach(([u], i) => {
    const j = (i + 1) % profil.length;
    dodaj([desno[j], desno[i], lijevo[i], lijevo[j]], i === staklo ? 3 : profil[j][0] < u ? 2 : 1);
  });
  return strane;
}

const ZGRADA = { profil: [[-14, 0], [14, 0], [14, 13], [0, 20], [-14, 13]], pola: 11 };
const KAMION = [
  { profil: [[-16, 3], [5, 3], [5, 17], [-16, 17]], pola: 6.5 },                               // sanduk
  { profil: [[7, 3], [16, 3], [16, 8], [13.5, 14], [7, 14]], pola: 6, staklo: 2 },             // kabina
];
const KOMBI = [{ profil: [[-12, 3], [12, 3], [12, 7], [6, 13], [-12, 13]], pola: 5.5, staklo: 2 }];
const tockovi = duzina => ({ profil: [[-duzina, 0], [duzina, 0], [duzina, 3], [-duzina, 3]], pola: 5 });
const dijelovi = r => (r.tip === 'kombi' ? KOMBI : KAMION);

/** SVG zapisi svih strana vozila, redom kojim se crtaju: točkovi, pa dalji dio, pa bliži. */
function vozilo(r, tacka, k) {
  const nizeNaEkranu = d => Math.sin(r.smjer + kamera.ugao) * d.profil[0][0];
  const redom = [...dijelovi(r)].sort((a, b) => nizeNaEkranu(a) - nizeNaEkranu(b));
  return [tijelo(tacka, r.smjer, tockovi(r.tip === 'kombi' ? 10.5 : 14.5), k).join(''), ...redom.flatMap(d => tijelo(tacka, r.smjer, d, k))];
}

// ---------- vrijeme: jedino ovo se crta na svakoj slici dok teče dan ----------

function crtajVrijeme(t) {
  sada = t;
  if (!inst || nacin === 'nova' || !$('#zgrada')) return;
  const { od, do: kraj } = inst.centar, dio = (t - od) / (kraj - od);
  const svjetlo = nacin === 'model' ? 0.15 + 0.85 * Math.sin(Math.PI * dio) : 1;
  $$('.dan').forEach(sloj => { sloj.style.opacity = svjetlo.toFixed(3); });
  crtajSunce(t, dio);

  if (samo === null) {
    const duz = Math.cos(Math.PI * dio) * 1.5; // ujutro i navečer su sjene duge, u podne kratke
    $('#sjene').setAttribute('d', stubici.map(p => {
      const h = p.h * kamera.visina;
      return `M${zapis(p.ekran)}l${zapis([h * duz, h * 0.28])}`;
    }).join(''));
  }
  const mala = uzak.matches ? 0.75 : 1;
  if (nacin === 'ruta') $('#zgrada').innerHTML = znakCentra(naEkran(mjesto(inst.centar.tacka)));
  else $('#zgrada').innerHTML = tijelo(mjesto(inst.centar.tacka), 0, ZGRADA, mala).map((d, i) => `<path class="strana${i + 1}" d="${d}"/>`).join('');

  rute.forEach((r, i) => {
    if (samo !== null && i !== samo) return;
    const vozi = t > od && t < r.povratak;
    r.auto.style.display = vozi ? '' : 'none';
    const p = polozaj(r.dionice, t), polje = `${p.i} ${p.tacka} ${kamera.s} ${kamera.nagib} ${kamera.cx} ${kamera.cy} ${kamera.ex}`;
    if (polje === r.zadnje) return; // vozilo stoji i kamera miruje
    r.zadnje = polje;

    // Pređeni put = završene dionice + dio trenutne.
    if (r.spojeno.i !== p.i) r.spojeno = { i: p.i, d: r.dionice.slice(0, p.i).map(d => d.d).join('') };
    const d = r.dionice[p.i];
    r.trag.setAttribute('d', t > od ? `${r.spojeno.d}${d.d.slice(0, d.kraj[p.k])}L${zapis(p.tacka, 3)}` : '');
    if (!vozi) return;

    const ispred = polozaj(r.dionice, t + (kraj - od) / 180).tacka; // kuda gleda prednji kraj vozila
    const dx = ispred[0] - p.tacka[0], dy = ispred[1] - p.tacka[1];
    if (Math.hypot(dx, dy) > 0.02) r.smjer = Math.atan2(dy, dx);
    r.smjer ??= 0;
    vozilo(r, p.tacka, mala * (1.5 - 0.5 * kamera.visina)).forEach((s, j) => r.auto.children[j].setAttribute('d', s));
    const [x, y] = naEkran(p.tacka), natpis = r.auto.lastChild;
    natpis.setAttribute('x', x.toFixed(1));
    natpis.setAttribute('y', (y - 17 - 7 * kamera.visina).toFixed(1));
  });
  const obavljeno = rute.map(r => r.stanice.filter(([, , pocetak]) => pocetak <= t).length);
  for (const p of stubici) if (p.ruta !== null) p.el.classList.toggle('gotov', p.k < obavljeno[p.ruta]);
  if (nacin === 'ruta') $$('.stanica').forEach((el, k) => el.classList.toggle('gotov', k < obavljeno[izabrana]));
}

// ---------- sunce ----------

function luk() {
  const rx = Math.min(sirina * (uzak.matches ? 0.41 : 0.455), visina * 0.98), dno = visina * 0.7, ry = dno - 46;
  return { rx, ry, dno, tacka: f => [sirina / 2 - Math.cos(Math.PI * f) * rx, dno - Math.sin(Math.PI * f) * ry] };
}

const vrijemeTekst = t => (inst.ravan ? broj(t) : sat(t));

function crtajLuk() {
  if (nacin !== 'model' || !rute.length) { $('#luk')?.replaceChildren(); return; }
  if ($('#sunce')) return;
  const { tacka } = luk(), { od, do: kraj } = inst.centar;
  const natpis = (f, t) => { const [x, y] = tacka(f); return `<text class="kraj" x="${x}" y="${y + 24}">${vrijemeTekst(t)}</text>`; };
  $('#luk').innerHTML = `<path d="${linija(Array.from({ length: 61 }, (_, i) => tacka(i / 60)))}"/>${natpis(0, od)}${natpis(1, kraj)}
    <g id="sunce"><circle r="30"/><circle r="${uzak.matches ? 13 : 17}"/><text></text></g>`;
}

function crtajSunce(t, dio) {
  const sunce = $('#sunce');
  if (!sunce) return;
  sunce.setAttribute('transform', `translate(${zapis(luk().tacka(dio))})`);
  const tekst = $('text', sunce), lijevo = dio > 0.5;
  tekst.textContent = vrijemeTekst(t);
  tekst.setAttribute('x', lijevo ? -28 : 28);
  tekst.setAttribute('y', 7);
  tekst.style.textAnchor = lijevo ? 'end' : 'start';
  $$('.kraj').forEach((e, i) => { e.style.visibility = Math.abs(dio - i) < 0.06 ? 'hidden' : ''; });
}

// ---------- ravna karta: numerisane stanice ----------

/** Marketi u istom gradu bi se preklopili, pa se krugovi razmaknu, a crta pokazuje pravo mjesto. */
function razmakni(tacke, razmak) {
  const t = tacke.map(([x, y], i) => [x + i * 0.01, y]); // i * 0.01 razdvoji dvije potpuno iste tačke
  for (let krug = 0; krug < 60; krug++) {
    for (let i = 0; i < t.length; i++) {
      for (let j = i + 1; j < t.length; j++) {
        const dx = t[j][0] - t[i][0], dy = t[j][1] - t[i][1], d = Math.hypot(dx, dy);
        if (d >= razmak) continue;
        const guraj = (razmak - d) / 2 / d;
        t[i] = [t[i][0] - dx * guraj, t[i][1] - dy * guraj];
        t[j] = [t[j][0] + dx * guraj, t[j][1] + dy * guraj];
      }
    }
  }
  return t;
}

let krugoviStanica = []; // gdje su krugovi na ekranu, da natpisi gradova ne idu preko njih
function crtajStanice() {
  const sloj = $('#stanice');
  if (!sloj) return;
  if (nacin !== 'ruta') { sloj.replaceChildren(); return; }
  const r = rute[izabrana], prave = r.stanice.map(([id]) => naEkran(mjesto(inst.marketi[id].tacka)));
  krugoviStanica = razmakni(prave, 27);
  if (sloj.children.length !== prave.length) {
    sloj.innerHTML = r.stanice.map(([id], k) => `<g class="stanica" data-stanica="${k}" style="--c:${r.boja}"><title>${cist(inst.marketi[id].ime)}</title>
      <line/><circle class="tacka" r="3.5"/><g><circle r="12"/><text y="4.5">${k + 1}</text></g></g>`).join('');
  }
  $$('.stanica').forEach((el, k) => {
    const [x, y] = prave[k], [kx, ky] = krugoviStanica[k], [crta, tacka, znak] = el.querySelectorAll('line, .tacka, g');
    Object.entries({ x1: x, y1: y, x2: kx, y2: ky }).forEach(([ime, v]) => crta.setAttribute(ime, v.toFixed(1)));
    tacka.setAttribute('cx', x);
    tacka.setAttribute('cy', y);
    znak.setAttribute('transform', `translate(${zapis([kx, ky])})`);
  });
}

// ---------- nova instanca: markeri koje postavlja korisnik ----------

let postavljeni = { marketi: [], centar: null, izabran: null };
function crtajMarkere() {
  const { marketi, centar, izabran } = postavljeni;
  const znak = marketi.map((m, i) => `<g class="marker${i === izabran ? ' izabran' : ''}" data-marker="${i}" transform="translate(${zapis(naEkran(uSvijet(m.ll)))})"><circle r="12"/><text y="4.5">${i + 1}</text></g>`);
  $('#markeri').innerHTML = znakCentra(naEkran(uSvijet(centar))) + znak.join('');
}

/** Da li je tačka u BiH: broji se koliko puta vodoravna linija udesno siječe granicu (neparno = unutra). */
function uBiH([x, y]) {
  let unutra = false;
  for (let i = 0, j = obris.length - 1; i < obris.length; j = i++) {
    const [xi, yi] = obris[i], [xj, yj] = obris[j];
    if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) unutra = !unutra;
  }
  return unutra;
}

// ---------- miš, prsti i točkić ----------

const prsti = new Map(); // pointerId -> [x, y]; dva prsta istovremeno znače zumiranje
let pomjereno = false, vuceSunce = false;
const naSceni = e => { const o = scena.getBoundingClientRect(); return [e.clientX - o.left, e.clientY - o.top]; };

function ogranici() {
  const [x1, y1, x2, y2] = okvir(obris);
  kamera.cx = Math.max(x1, Math.min(x2, kamera.cx));
  kamera.cy = Math.max(y1, Math.min(y2, kamera.cy));
}

/** Uvećaj ravnu kartu tako da tačka pod mišem ostane na istom mjestu. */
function zumiraj(puta, [x, y]) {
  cancelAnimationFrame(animacija);
  const [sx, sy] = saEkrana([x, y]);
  kamera.s = Math.max(1.2, Math.min(NAJVECE_UVECANJE, kamera.s * puta));
  kamera.cx = sx - (x - kamera.ex) / kamera.s;
  kamera.cy = sy - (y - kamera.ey) / kamera.s;
  ogranici();
  crtajKameru();
}

function povuciSunce([x, y]) {
  const l = luk(), { od, do: kraj } = inst.centar;
  const f = 1 - Math.atan2(Math.max(0, (l.dno - y) / l.ry), (x - sirina / 2) / l.rx) / Math.PI;
  uzivo.naVrijeme(od + Math.max(0, Math.min(1, f)) * (kraj - od));
}

scena.addEventListener('pointerdown', e => {
  if (e.target.closest('#komande')) return;
  prsti.set(e.pointerId, naSceni(e));
  if (prsti.size === 1) pomjereno = false;
  vuceSunce = !!e.target.closest('#sunce');
});
addEventListener('pointermove', e => {
  const prije = prsti.get(e.pointerId);
  if (!prije) return;
  const poslije = naSceni(e);
  if (!pomjereno && Math.hypot(poslije[0] - prije[0], poslije[1] - prije[1]) < 5 && !vuceSunce) return;
  pomjereno = true;
  if (vuceSunce) return povuciSunce(poslije);
  if (nacin === 'model') return; // maketa je fiksna
  const drugi = [...prsti].find(([id]) => id !== e.pointerId)?.[1];
  prsti.set(e.pointerId, poslije);
  if (drugi) {
    const razmak = p => Math.hypot(p[0] - drugi[0], p[1] - drugi[1]);
    return zumiraj(razmak(poslije) / (razmak(prije) || 1), [(poslije[0] + drugi[0]) / 2, (poslije[1] + drugi[1]) / 2]);
  }
  cancelAnimationFrame(animacija);
  kamera.cx -= (poslije[0] - prije[0]) / kamera.s;
  kamera.cy -= (poslije[1] - prije[1]) / kamera.s;
  ogranici();
  crtajKameru();
});
for (const kraj of ['pointerup', 'pointercancel']) addEventListener(kraj, e => { prsti.delete(e.pointerId); if (!prsti.size) vuceSunce = false; });

scena.addEventListener('wheel', e => {
  if (nacin === 'model') return;
  e.preventDefault();
  zumiraj(Math.exp(-e.deltaY * (e.deltaMode ? 0.05 : 0.0016)), naSceni(e));
}, { passive: false });

$('#zum').addEventListener('click', e => {
  const puta = +e.target.closest('button')?.dataset.zum;
  if (!puta) return;
  const s = Math.max(1.2, Math.min(NAJVECE_UVECANJE, kamera.s * puta));
  idi({ ...kamera, s }, 260);
});

scena.addEventListener('click', e => {
  if (pomjereno || e.target.closest('#komande')) return; // kraj povlačenja nije klik
  if (nacin === 'nova') {
    const marker = e.target.closest('[data-marker]');
    if (marker) return uzivo.naMarker(+marker.dataset.marker);
    const tacka = saEkrana(naSceni(e));
    return uzivo.naMapu(uBiH(tacka) ? izSvijeta(tacka) : null);
  }
  const stanica = e.target.closest('[data-stanica]');
  if (stanica) return prikaziStanicu(+stanica.dataset.stanica);
  const ruta = e.target.closest('[data-ruta]')?.dataset.ruta;
  if (ruta && nacin === 'model') uzivo.naIzbor(+ruta);
});

// ---------- ono što poziva stranica ----------

export async function pokreniMaketu(funkcije) {
  Object.assign(uzivo, funkcije);
  podloga = await (await fetch('podloga.json')).json();
  new ResizeObserver(() => { if (inst) promijeniVelicinu(); }).observe(scena);
  setTimeout(ucitajMrezu, 600); // treba tek na uvećanoj karti, pa ne usporava otvaranje
}

function izmjeri() {
  sirina = scena.clientWidth;
  visina = scena.clientHeight;
  $$('svg.sloj').forEach(svg => svg.setAttribute('viewBox', `0 0 ${sirina} ${visina}`));
  $('#podloga').setAttribute('viewBox', `${-RUB * sirina} ${-RUB * visina} ${(1 + 2 * RUB) * sirina} ${(1 + 2 * RUB) * visina}`);
}

function promijeniVelicinu() {
  izmjeri();
  crtajSjenu();
  $('#luk')?.replaceChildren();
  idi(ciljKamere(), 0);
}

function postaviNacin(novi) {
  nacin = novi;
  scena.dataset.nacin = novi;
  if (inst && detaljno) crtajDetalje(); // na maketi nema sporednih puteva, pa i povratak u 3D ide glatko
}

export function prikaziInstancu(nova) {
  inst = nova;
  rute = [];
  izabrana = samo = null;
  scena.classList.remove('vraca');
  postaviNacin('model');
  izmjeri();
  napraviPodlogu();
  napraviZivo();
  crtajSjenu();
  idi(kameraModela(), 0);
}

/** lista: rute sa servera, putevi: "od>do" -> tačke. */
export function prikaziRute(lista, putevi) {
  const boje = bojeRuta(lista.length), iz2D = nacin === 'ruta';
  scena.classList.remove('vraca', 'vraceno');
  izabrana = samo = null;
  if (iz2D) postaviNacin('model');
  rute = lista.map((r, i) => ({ ...r, boja: boje[i], putevi, dionice: pripremi(r, putevi, 1.1 / kameraModela().s) }));
  crtajPlanove();
  napraviZivo();
  crtajVrijeme(sada);
  if (iz2D) idi(kameraModela()); // tek kad su nova vozila nacrtana, jer ih kamera odmah pomjera
}

export const prikaziVrijeme = crtajVrijeme;

export function izaberiRutu(i) {
  izabrana = i;
  const oznaci = () => {
    scena.classList.remove('vraca');
    samo = izabrana;
    $$('[data-ruta]', scena).forEach(e => e.classList.toggle('izabrana', e.dataset.ruta === String(izabrana)));
  };
  if (i === null) {
    scena.classList.add('vraca'); // dok se kamera vraća crta se samo stara ruta, a ostale se pojave na kraju
  } else {
    oznaci();
    const r = rute[i];
    r.dionice = pripremi(r, r.putevi, 0); // na ravnoj karti se vidi svaka krivina
    r.spojeno = { i: -1 };
    $(`#planovi [data-ruta="${i}"]`).querySelectorAll('path').forEach(p => p.setAttribute('d', r.dionice.map(d => d.d).join('')));
  }
  rute.forEach(r => { r.zadnje = ''; });
  postaviNacin(i === null ? 'model' : 'ruta');
  $('#stanice').replaceChildren();
  idi(ciljKamere(), 700, () => {
    if (i !== null) return;
    oznaci();
    scena.classList.add('vraceno'); // ostale rute se pojave postepeno, umjesto da iskoče
    crtajKameru(); // sad i sve ostale rute
  });
}

export function prikaziStanicu(k) {
  const tacka = mjesto(inst.marketi[rute[izabrana].stanice[k][0]].tacka);
  idi(kameraZa([tacka], Math.max(60, kamera.s)), 600);
  uzivo.naStanicu(k);
}

export function postavljanje(da) {
  postaviNacin(da ? 'nova' : 'model');
  scena.classList.remove('vraca', 'vraceno');
  if (da) { rute = []; stubici = []; izabrana = samo = null; }
  napraviPodlogu();
  napraviZivo();
  $$('.dan').forEach(sloj => { sloj.style.opacity = 1; });
  idi(ciljKamere());
}

export function prikaziMarkere(podaci) {
  postavljeni = podaci;
  if (nacin === 'nova') crtajKameru();
}
