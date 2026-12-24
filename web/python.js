// Zamjena za server na GitHub Pages: iste adrese (api/...), a odgovara Python koji radi u pregledniku.
// Jedan radnik odgovara na obične zahtjeve, a svako pokretanje algoritma ima svog, da stranica ne čeka.

import { $ } from './pomoc.js';

const PREFIKS = 'bih-dostava/'; // localStorage je zajednički za sve stranice na istoj adresi
const FOLDER = 'data/nove_instance/';
const poljeKljuca = $('#nova [name=kljuc]');

// Nova instanca ovdje traži ključ na stranici, jer nema fajla ors_kljuc.txt. Ključ se nigdje ne sprema.
$('#ors').hidden = false;
poljeKljuca.required = true;
localStorage.removeItem(PREFIKS + 'kljuc'); // ranija verzija ga je spremala

const fajlovi = {}; // nove instance: putanja -> sadržaj
for (const [kljuc, tekst] of Object.entries(localStorage)) {
  if (kljuc.startsWith(PREFIKS + FOLDER)) fajlovi[kljuc.slice(PREFIKS.length)] = tekst;
}

function napraviRadnika() {
  const radnik = new Worker(new URL('python_radnik.js', import.meta.url), { type: 'module' });
  const cekaju = {}; // id -> šta uraditi s porukama za taj poziv
  let zadnji = 0;
  radnik.onmessage = ({ data }) => {
    const { uspjeh, pad, naPoruku } = cekaju[data.id];
    if (data.poruka) return naPoruku(data.poruka);
    delete cekaju[data.id];
    if (data.greska) pad(new Error(data.greska));
    else uspjeh(data);
  };
  // Greška prije prve poruke znači da se Pyodide nije ni preuzeo.
  radnik.onerror = () => Object.values(cekaju).forEach(c => c.pad(new Error('Python se nije učitao. Provjeri internet i osvježi stranicu.')));
  return {
    pozovi: (funkcija, argumenti, dodatni = {}, naPoruku) => new Promise((uspjeh, pad) => {
      cekaju[++zadnji] = { uspjeh, pad, naPoruku };
      radnik.postMessage({ id: zadnji, funkcija, argumenti, fajlovi: dodatni });
    }),
    ugasi: () => radnik.terminate(),
  };
}

const glavni = napraviRadnika();
const pokretanja = {}; // broj -> {radnik, stanje}
let brojac = 0, stanjeNove, prviPut = fajlovi;

function pokreni(tijelo) {
  const radnik = napraviRadnika();
  const stanje = { ocjena: 0, budzet: tijelo.parametri.budzet, trosak: null, rute: [] };
  pokretanja[++brojac] = { radnik, stanje };
  radnik.pozovi('pokreni', [JSON.stringify(tijelo)], fajlovi, poruka => Object.assign(stanje, poruka))
    .catch(e => { stanje.neuspjeh = e.message; })
    .finally(radnik.ugasi);
  return { broj: brojac };
}

function napraviNovu(tijelo) {
  const kljuc = poljeKljuca.value.trim();
  stanjeNove = { poruka: 'Provjeravam podatke' };
  let zadnje = stanjeNove;
  glavni.pozovi('nova', [JSON.stringify(tijelo)], { 'ors_kljuc.txt': kljuc }, poruka => {
    zadnje = poruka;
    if (!poruka.ime) stanjeNove = poruka; // ime se javlja tek kad stigne i fajl, jer ga algoritmi trebaju
  }).then(({ fajl }) => {
    if (fajl) {
      const putanja = `${FOLDER}${zadnje.ime}.json`;
      fajlovi[putanja] = fajl;
      try {
        localStorage[PREFIKS + putanja] = fajl;
      } catch {
        console.warn('Nema mjesta u pregledniku, pa instanca postoji samo dok je stranica otvorena.');
      }
    }
    stanjeNove = zadnje;
  }).catch(e => { stanjeNove = { neuspjeh: e.message }; });
  return {};
}

export async function server(putanja, tijelo) {
  if (putanja === 'api/pokreni') return pokreni(tijelo);
  if (putanja.startsWith('api/stanje')) return pokretanja[putanja.split('=')[1]].stanje;
  if (putanja === 'api/stani') {
    for (const broj of tijelo.brojevi) {
      pokretanja[broj]?.radnik.ugasi();
      delete pokretanja[broj];
    }
    return {};
  }
  if (putanja === 'api/nova') return tijelo ? napraviNovu(tijelo) : stanjeNove;
  const sacuvani = prviPut;
  prviPut = {}; // sačuvane instance se glavnom radniku šalju samo jednom
  const { rezultat } = await glavni.pozovi('odgovori', [putanja, tijelo && JSON.stringify(tijelo)], sacuvani);
  const [kod, podaci] = JSON.parse(rezultat);
  if (kod !== 200) throw new Error(podaci.greska);
  return podaci;
}
