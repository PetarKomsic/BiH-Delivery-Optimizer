// Nova instanca: korisnik klikom postavlja centar i markete ili zada broj i područje, a server uradi ostalo.

import { $, $$, cekaj, server } from './pomoc.js';
import { postavljanje, prikaziMarkere } from './maketa.js';

const PODRUCJA = ['Sarajevo', 'Banja Luka', 'Mostar', 'Tuzla', 'Zenica', 'Bihać', 'Trebinje', 'Livno'];
const PODRUCJE_KM = 40;
const forma = $('#nova'), poljaMarketa = $('#jedan-market'), poruka = $('#nova-poruka');

let centar, marketi = [], izabran = null, gradovi = [], granica = [], gotovo;
let pravi = false; // dok server pravi instancu, marketi na mapi se ne mijenjaju

/** gotova(ime) se poziva kad server napravi instancu, a zatvorena() kad korisnik odustane. */
export async function pripremiNovu({ vozila, pocetniCentar, gotova, zatvorena }) {
  centar = pocetniCentar;
  gotovo = gotova;
  ({ gradovi, granica } = await (await fetch('podloga.json')).json());
  forma.podrucje.innerHTML = '<option value="">Cijela BiH</option>' + PODRUCJA.map(g => `<option value="${g}">${g}, ${PODRUCJE_KM} km</option>`).join('');
  $('.flota tbody').innerHTML = Object.entries(vozila).map(([tip, v]) => {
    const polje = (ime, obicno, naziv) => `<td><input type="number" min="0" step="${ime === 'broj' || ime === 'kapacitet_kg' ? 1 : 'any'}" data-tip="${tip}" data-polje="${ime}" placeholder="${obicno}" aria-label="${tip}: ${naziv}"></td>`;
    return `<tr><th scope="row">${tip}</th>${polje('broj', 'auto', 'broj vozila')}${polje('kapacitet_kg', v.kapacitet_kg, 'nosivost u kg')}${polje('fiksni_trosak_bam', v.fiksni_trosak_bam, 'fiksni trošak')}${polje('trosak_po_km', String(v.trosak_po_km).replace('.', ','), 'trošak po km')}</tr>`;
  }).join('');
  $('#odustani').onclick = () => { zatvori(); zatvorena(); };
}

export function otvori() {
  forma.hidden = false;
  document.body.classList.add('nova');
  osvjezi(); // prvo podaci o centru i marketima, pa tek onda crtanje karte
  postavljanje(true);
  $('h2', forma).focus({ preventScroll: true });
}

function zatvori() {
  forma.hidden = true;
  document.body.classList.remove('nova');
  postavljanje(false);
}

function osvjezi(tekst = '') {
  prikaziMarkere({ marketi, centar, izabran });
  $('#izracunaj').disabled = !marketi.length;
  poruka.textContent = tekst || (marketi.length ? `Postavljeno marketa: ${marketi.length}. Klik na market otvara njegove podatke.` : '');
  const m = marketi[izabran];
  poljaMarketa.hidden = poljaMarketa.disabled = !m; // isključena polja preglednik ne provjerava pri slanju
  if (!m) return;
  $('legend', poljaMarketa).textContent = `Market ${izabran + 1}`;
  for (const ime of ['kolicina_kg', 'istovar_min', 'termin_od', 'termin_do', 'pristup']) forma[ime].value = m[ime] ?? '';
}

/** Klik na mapu. tacka je null kad je klik van BiH. */
export function klikNaMapu(tacka) {
  if (pravi) return;
  if (!tacka) return osvjezi('To mjesto nije u BiH.');
  if (forma.klik.value === 'centar') centar = tacka;
  else marketi.push({ ll: tacka });
  izabran = null;
  osvjezi();
}

export function klikNaMarker(i) {
  if (pravi) return;
  izabran = izabran === i ? null : i;
  osvjezi();
}

for (const dogadjaj of ['input', 'change']) poljaMarketa.addEventListener(dogadjaj, e => { marketi[izabran][e.target.name] = e.target.value; });
$('#ukloni').onclick = () => { marketi.splice(izabran, 1); izabran = null; osvjezi(); };
$('#ocisti').onclick = () => { marketi = []; izabran = null; osvjezi(); };

$('#razmjesti').onclick = async () => {
  const grad = gradovi.find(g => g.ime === forma.podrucje.value);
  const kmOdGrada = g => Math.hypot((g.tacka[0] - grad.tacka[0]) * 111, (g.tacka[1] - grad.tacka[1]) * 80);
  const mjesta = gradovi.filter(g => !grad || kmOdGrada(g) <= PODRUCJE_KM).map(g => g.tacka);
  try {
    const tacke = await server('api/razmjesti', { broj: +forma.broj.value, mjesta, granica });
    marketi = tacke.map(ll => ({ ll }));
    izabran = null;
    osvjezi();
  } catch (e) {
    osvjezi(e.message);
  }
};

// Enter u formi inače klikne "Izračunaj rute", a uz ovo polje se očekuje "Razmjesti".
forma.broj.addEventListener('keydown', e => {
  if (e.key !== 'Enter') return;
  e.preventDefault();
  $('#razmjesti').click();
});

// ---------- slanje serveru ----------

const uSekunde = vrijeme => { const [h, m] = vrijeme.split(':').map(Number); return h * 3600 + m * 60; };

/** Šalje samo ono što je upisano; prazna polja server popunjava po pravilima. */
function zahtjev() {
  const flota = {};
  for (const polje of $$('.flota input')) {
    flota[polje.dataset.tip] ??= {};
    if (polje.value !== '') flota[polje.dataset.tip][polje.dataset.polje] = +polje.value;
  }
  return {
    centar, flota,
    marketi: marketi.map(m => {
      const izlaz = { ll: m.ll };
      if (m.kolicina_kg) izlaz.kolicina_kg = +m.kolicina_kg;
      if (m.istovar_min) izlaz.istovar_s = +m.istovar_min * 60;
      if (m.termin_od) izlaz.termin_od_s = uSekunde(m.termin_od);
      if (m.termin_do) izlaz.termin_do_s = uSekunde(m.termin_do);
      if (m.pristup) izlaz.samo_kombi = m.pristup === 'kombi';
      return izlaz;
    }),
  };
}

forma.addEventListener('submit', async e => {
  e.preventDefault();
  const dugmad = $$('button', forma);
  dugmad.forEach(d => { d.disabled = true; });
  pravi = true;
  try {
    await server('api/nova', zahtjev());
    let stanje;
    do {
      await cekaj(400);
      stanje = await server('api/nova');
      poruka.textContent = stanje.poruka + '…';
    } while (!stanje.ime && !stanje.neuspjeh);
    if (stanje.neuspjeh) throw new Error(stanje.neuspjeh);
    zatvori();
    marketi = [];
    izabran = null;
    gotovo(stanje.ime);
  } catch (greska) {
    poruka.textContent = greska.message;
  } finally {
    pravi = false;
    dugmad.forEach(d => { d.disabled = false; });
    $('#izracunaj').disabled = !marketi.length;
  }
});
