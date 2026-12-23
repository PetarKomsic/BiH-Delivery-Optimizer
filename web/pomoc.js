// Male funkcije koje koriste svi ostali fajlovi: traženje elemenata, brojevi, vrijeme i zahtjevi serveru.

export const $ = (selektor, gdje = document) => gdje.querySelector(selektor);
export const $$ = (selektor, gdje = document) => [...gdje.querySelectorAll(selektor)];
export const MIRNO = matchMedia('(prefers-reduced-motion: reduce)').matches; // korisnik ne želi animacije

const formati = {};
/** 12345.6 -> "12.345,60" (za dvije decimale) */
export function broj(x, decimala = 0) {
  formati[decimala] ??= new Intl.NumberFormat('de-DE', { minimumFractionDigits: decimala, maximumFractionDigits: decimala });
  return formati[decimala].format(x);
}

/** Sekunde od ponoći -> "09:36" */
export function sat(s) {
  const minuta = Math.floor(s / 60);
  return String(Math.floor(minuta / 60)).padStart(2, '0') + ':' + String(minuta % 60).padStart(2, '0');
}

const MNOZINA = { kombi: 'kombija', kamion: 'kamiona', vozilo: 'vozila' };
/** (1, "kamion") -> "1 kamion", (7, "kamion") -> "7 kamiona", (3, "B") -> "3 × B" */
export function koliko(n, tip) {
  if (!MNOZINA[tip]) return `${n} × ${tip}`;
  return `${n} ${n % 10 === 1 && n % 100 !== 11 ? tip : MNOZINA[tip]}`;
}

/** Tekst iz OSM-a ili iz greške ne smije se protumačiti kao HTML. */
export function cist(tekst) {
  return String(tekst).replace(/[&<>"]/g, z => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[z]));
}

/** Na računaru odgovara aplikacija.py. Na GitHub Pages nema servera, pa isti Python radi u pregledniku (python.js). */
export const LOKALNO = ['localhost', '127.0.0.1'].includes(location.hostname);

/** GET kad nema tijela, POST kad ga ima. Grešku sa servera pretvara u Error s njenom porukom. */
export async function server(putanja, tijelo) {
  if (!LOKALNO) return (await import('./python.js')).server(putanja, tijelo);
  const opcije = tijelo && { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(tijelo) };
  let odgovor;
  try {
    odgovor = await fetch(putanja, opcije);
  } catch {
    throw new Error('Server ne odgovara. Da li je aplikacija.py još pokrenuta?');
  }
  const podaci = await odgovor.json();
  if (!odgovor.ok) throw new Error(podaci.greska);
  return podaci;
}

export const cekaj = ms => new Promise(gotovo => setTimeout(gotovo, ms));
