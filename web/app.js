// Stranica: učitava instancu, pokreće algoritme na serveru i prikazuje rezultate. Mapu crta maketa.js.

import { $, $$, LOKALNO, broj, cekaj, cist, koliko, sat, server } from './pomoc.js';
import * as maketa from './maketa.js';
import * as nova from './nova.js';
import { nacrtajGraf } from './graf.js';

const IMENA = { SA: 'Simulirano kaljenje', tabu: 'Tabu pretraga' };
const NAZIV_PARAMETRA = {
  budzet: 'Najviše ocjena', seed: 'Seed', p0: 'Početna vjerovatnoća p₀', T_kraj: 'Temperatura na kraju',
  broj_kandidata: 'Kandidata po koraku', trajanje_tabu: 'Trajanje zabrane',
};
const DAN_TRAJE = 40; // sekundi, cijeli radni dan centra

let inst;                    // instanca sa servera
let parametri;               // algoritam -> parametri iz postavki
let algoritam = 'SA';        // čije se rješenje gleda na mapi
let rezultati = {};          // algoritam -> rezultat, ili {neuspjeh: "razlog"}
let napredak = {};           // algoritam -> stanje pokretanja koje je u toku
let izbor = null;            // redni broj izabranog vozila
let grafOtvoren = false;     // da li je desno graf napretka umjesto dugmadi vozila
let nacrtano = false;        // da li su na mapi rute koje se vide na dugmadima vozila
let putevi = {};             // "od>do" -> tačke puta; prava linija dok ne stigne pravi put
let zahtjevi = {};           // "od>do" -> zahtjev kojim je put tražen, da se isti put ne traži dvaput
let ucitavanje = 0;          // raste sa svakom novom instancom, da zakašnjeli odgovori ne prepišu novi prikaz

// ---------- mali pomoćnici za tekst ----------

const vrijeme = t => (inst.ravan ? broj(t) : sat(t));
const novac = x => broj(x, 2) + (inst.ravan ? '' : ' KM');
const daljina = x => (inst.ravan ? `udaljenost ${broj(x, 2)}` : `${broj(x)}\u00a0km`); // razmak koji se ne prelama
const nazivMarketa = id => { const m = inst.marketi[id]; return m.ime + (m.ulica ? `, ${m.ulica}` : ''); };
/** U porukama provjere stoji ID marketa; korisniku više znači naziv. */
const citljivo = poruka => cist(poruka.replace(/([Mm]arket) (\w+)/g, (sve, rijec, id) => (inst.marketi[id] ? `${rijec} ${id} (${nazivMarketa(id)})` : sve)));
const rute = () => rezultati[algoritam]?.rute ?? [];
const uspjeh = r => r && !r.neuspjeh && !r.greske.length;

// ---------- dan ----------

const dan = { t: 0, tece: false, slika: 0 };

function postaviVrijeme(t) {
  dan.t = t;
  $('#dan').value = t;
  $('#dan').style.setProperty('--dio', (t - inst.centar.od) / (inst.centar.do - inst.centar.od));
  $('#dan').setAttribute('aria-valuetext', vrijeme(t));
  $('#sat-ravno').textContent = vrijeme(t);
  maketa.prikaziVrijeme(t);
}

function pustiDan(da) {
  dan.tece = da;
  cancelAnimationFrame(dan.slika); // da ne ostanu dvije petlje, jer bi dan tekao duplo brže
  $('#pusti').classList.toggle('tece', da);
  $('#pusti span').textContent = da ? 'Zaustavi' : 'Pusti dan';
  if (!da) return;
  if (dan.t >= inst.centar.do) dan.t = inst.centar.od;
  let prije = performance.now();
  const korak = sad => {
    const t = dan.t + (sad - prije) / 1000 * (inst.centar.do - inst.centar.od) / DAN_TRAJE;
    prije = sad;
    postaviVrijeme(Math.min(t, inst.centar.do));
    if (t >= inst.centar.do) return pustiDan(false);
    dan.slika = requestAnimationFrame(korak);
  };
  dan.slika = requestAnimationFrame(korak);
}

$('#pusti').onclick = () => pustiDan(!dan.tece);
$('#dan').oninput = e => { pustiDan(false); postaviVrijeme(+e.target.value); };

// ---------- instanca ----------

async function osvjeziListu() {
  const { instance } = await server('api/pocetak');
  $('#instanca').innerHTML = instance.map(([ime, naziv]) => `<option value="${cist(ime)}">${cist(naziv)}</option>`).join('');
}

async function ucitaj(ime) {
  const moje = ++ucitavanje;
  $('#pokreni').disabled = true; // dok nova instanca ne stigne, pokrenula bi se stara
  pustiDan(false);
  let nova_instanca;
  try {
    await zaustavi();
    nova_instanca = await server(`api/instanca?ime=${encodeURIComponent(ime)}`);
  } catch (e) {
    if (moje !== ucitavanje) return;
    if (inst) $('#instanca').value = inst.ime; // na mapi ostaje stara instanca
    $('#pokreni').disabled = !inst;
    return javi(e.message);
  }
  if (moje !== ucitavanje) return;
  $('#pokreni').disabled = $('#nova-otvori').disabled = false;
  inst = nova_instanca;
  rezultati = inst.rezultati;
  putevi = {};
  zahtjevi = {};
  izbor = null;
  grafOtvoren = false;
  $('#instanca').value = ime;
  Object.assign($('#dan'), { min: inst.centar.od, max: inst.centar.do, step: inst.ravan ? 1 : 60 });
  maketa.prikaziInstancu(inst);
  postaviVrijeme(inst.centar.od);
  await prikazi();
  if (!rezultati.SA && !rezultati.tabu && moje === ucitavanje) pokreni(['SA', 'tabu']); // nova instanca još nema rješenja
}

/** Traži od servera puteve koji još nisu traženi i čeka da svi putevi iz liste stignu. */
async function dopuniPuteve(lista) {
  const svi = [], novi = {}; // novi: "od>do" -> [od, do]
  for (const r of lista) {
    const mjesta = ['DEPOT', ...r.stanice.map(s => s[0]), 'DEPOT'];
    for (let i = 1; i < mjesta.length; i++) {
      const par = [mjesta[i - 1], mjesta[i]], kljuc = par.join('>');
      svi.push(kljuc);
      if (zahtjevi[kljuc]) continue;
      novi[kljuc] = par;
      putevi[kljuc] = par.map(id => (id === 'DEPOT' ? inst.centar.tacka : inst.marketi[id].tacka)); // prava linija
    }
  }
  if (inst.ravan) return;
  const kljucevi = Object.keys(novi), moji = putevi, mojiZahtjevi = zahtjevi;
  if (kljucevi.length) {
    const zahtjev = server('api/putevi', { ime: inst.ime, parovi: Object.values(novi) })
      .then(oblici => kljucevi.forEach((kljuc, i) => { moji[kljuc] = oblici[i]; }));
    kljucevi.forEach(kljuc => { mojiZahtjevi[kljuc] = zahtjev; });
    // Neuspjeli zahtjev se zaboravi, pa se isti putevi sljedeći put traže ponovo.
    zahtjev.catch(() => kljucevi.forEach(kljuc => { delete mojiZahtjevi[kljuc]; }));
  }
  await Promise.all(svi.map(kljuc => mojiZahtjevi[kljuc]));
}

/** Prikaži rezultat izabranog algoritma: rute na mapi, kartice i vozila. */
async function prikazi() {
  const moje = ucitavanje, moja = inst, zaKoga = algoritam;
  izbor = null;
  nacrtano = false;
  crtajKartice();
  crtajVozila();
  crtajKarton();
  crtajParametre();
  // Rješenje koje krši ograničenja je neuspjeh, pa se ne crta kao da je rješenje.
  const lista = uspjeh(rezultati[algoritam]) ? rute() : [];
  try {
    await dopuniPuteve(lista);
  } catch (e) {
    javi(e.message);
  }
  if (moje === ucitavanje && moja === inst && zaKoga === algoritam && !napredak[algoritam]) {
    maketa.prikaziRute(lista, putevi);
    nacrtano = true;
    if (izbor !== null) maketa.izaberiRutu(izbor); // vozilo je kliknuto dok su se putevi još tražili
  }
}

// ---------- kartice algoritama ----------

function poredjenje(a) {
  const moj = rezultati[a], drugi = rezultati[a === 'SA' ? 'tabu' : 'SA'];
  if (!uspjeh(drugi)) return '';
  if (moj.parametri.budzet !== drugi.parametri.budzet || moj.parametri.seed !== drugi.parametri.seed) {
    return 'drugi algoritam ima drugi seed ili broj ocjena'; // poređenje ne bi bilo pošteno
  }
  const razlika = moj.trosak - drugi.trosak;
  if (Math.abs(razlika) < 0.005) return 'isti trošak kao drugi algoritam';
  return `${razlika < 0 ? 'jeftinije' : 'skuplje'} za ${novac(Math.abs(razlika))}`;
}

/** Koliko je rješenje daleko od najboljeg objavljenog. Kod Solomona se prvo gleda broj vozila. */
function odstupanje(r) {
  const o = inst.objavljeno;
  if (!o) return '';
  const posto = (nase, njihovo) => `${broj(Math.max(0, (nase / njihovo - 1) * 100), 1)} % iznad objavljenog ${broj(njihovo, 2)}`;
  if (!o.vozila) return posto(r.trosak, o.trosak);
  if (r.rute.length === o.vozila) return posto(r.km, o.udaljenost);
  return `${r.rute.length} vozila, a objavljeno je ${o.vozila}`;
}

const cijena = x => `<span class="cijena">${broj(x, 2)}${inst.ravan ? '' : '<small> KM</small>'}</span>`;

function sadrzajKartice(a) {
  const r = rezultati[a], n = napredak[a];
  const ime = `<span class="ime">${IMENA[a]}</span>`;
  if (n) {
    const dio = n.ocjena / n.budzet;
    return `${ime}${n.trosak ? cijena(n.trosak) : '<span class="cijena">…</span>'}
      <span class="traka"><i style="transform:scaleX(${dio})"></i></span><span>${broj(n.ocjena)} od ${broj(n.budzet)} ocjena</span>`;
  }
  if (!r) return `${ime}<span class="cijena">–</span><span>Još nije pokrenuto</span>`;
  if (!uspjeh(r)) {
    const razlozi = r.neuspjeh ? [r.neuspjeh] : r.greske;
    return `${ime}<span class="cijena lose">Neuspjeh</span><span class="razlozi">${razlozi.map(citljivo).join('<br>')}</span>`;
  }
  const vozila = Object.entries(r.vozila).filter(([, k]) => k).map(([tip, k]) => koliko(k, tip)).join(', ');
  const redovi = [`${vozila}, ${daljina(r.km)}`, inst.objavljeno ? odstupanje(r) : poredjenje(a), 'Sva ograničenja zadovoljena', `seed ${r.parametri.seed}, ${broj(r.parametri.budzet)} ocjena`];
  return `${ime}${cijena(r.trosak)}${redovi.filter(Boolean).map(t => `<span>${t}</span>`).join('')}`;
}

$('#algoritmi').innerHTML = Object.keys(IMENA).map(a => `<button data-algoritam="${a}"></button>`).join('');

/** Dugmad ostaju ista, a mijenja se samo sadržaj, da se klik ne izgubi dok se napredak osvježava. */
function crtajKartice() {
  for (const dugme of $$('#algoritmi button')) {
    dugme.setAttribute('aria-pressed', dugme.dataset.algoritam === algoritam);
    dugme.innerHTML = sadrzajKartice(dugme.dataset.algoritam);
  }
  $('#pokreni').textContent = Object.keys(napredak).length ? 'Prekini' : 'Pokreni';
  crtajDesno();
}

/** Desno su dugmad vozila ili graf napretka. */
function crtajDesno() {
  const linije = [];
  for (const [a, ime] of Object.entries(IMENA)) {
    const n = napredak[a], r = rezultati[a];
    if (n) linije.push({ algoritam: a, ime, budzet: n.budzet, doSada: n.ocjena, tacke: n.tacke });
    else if (uspjeh(r)) linije.push({ algoritam: a, ime, budzet: r.parametri.budzet, doSada: r.parametri.budzet, tacke: r.tacke });
  }
  const imaVozila = !napredak[algoritam] && uspjeh(rezultati[algoritam]);
  const graf = linije.length > 0 && (grafOtvoren || !imaVozila);
  $('#vozila').hidden = !imaVozila && !graf;
  $('#kocke').hidden = graf;
  $('#graf').hidden = !graf;
  $('#vozila h2').textContent = graf ? `Najbolji nađeni trošak${inst.ravan ? '' : ', KM'}` : 'Izaberi vozilo za njegov raspored';
  $('#graf-dugme').hidden = !imaVozila || !linije.length;
  $('#graf-dugme').textContent = graf ? 'Vozila' : 'Graf';
  if (graf) nacrtajGraf(linije);
}

$('#graf-dugme').onclick = () => { grafOtvoren = !grafOtvoren; crtajDesno(); };
new ResizeObserver(() => { if (inst) crtajDesno(); }).observe($('#graf'));

$('#algoritmi').onclick = e => {
  const a = e.target.closest('button')?.dataset.algoritam;
  if (!a || a === algoritam) return;
  algoritam = a;
  prikazi();
};

// ---------- vozila i raspored ----------

function crtajVozila() {
  const lista = uspjeh(rezultati[algoritam]) ? rute() : [], boje = maketa.bojeRuta(lista.length);
  $('#kocke').className = lista.length > 16 ? 'puno' : '';
  $('#kocke').innerHTML = lista.map((r, i) => {
    const mjesta = [...new Set(r.stanice.map(([id]) => inst.marketi[id].ime))];
    const opis = inst.ravan ? `kupaca: ${r.stanice.length}` : cist(mjesta.join(', '));
    return `<button data-vozilo="${i}" aria-pressed="false" aria-label="Vozilo ${i + 1}, ${r.tip}: ${opis}" title="${opis}" style="--c:${boje[i]}">${i + 1}</button>`;
  }).join('');
}

function crtajKarton() {
  const k = $('#karton');
  k.hidden = izbor === null;
  if (izbor === null) return;
  const r = rute()[izbor], jedinica = inst.ravan ? '' : ' kg';
  const redovi = r.stanice.map(([id, dolazak, pocetak], i) => {
    const m = inst.marketi[id];
    return `<tr data-red="${i}"><td><i>${i + 1}</i></td><td><button>${cist(m.ime)}${m.ulica ? `<small>${cist(m.ulica)}</small>` : ''}</button></td>
      <td><b>${vrijeme(dolazak)}</b>${pocetak > dolazak ? `<small>čeka do ${vrijeme(pocetak)}</small>` : ''}</td><td>${vrijeme(m.od)}–${vrijeme(m.do)}</td></tr>`;
  });
  k.setAttribute('aria-label', `Raspored vozila ${izbor + 1}`);
  k.style.setProperty('--c', maketa.bojeRuta(rute().length)[izbor]);
  k.innerHTML = `<h2>Vozilo ${izbor + 1}${r.tip === 'vozilo' ? '' : `, ${inst.ravan ? 'tip ' : ''}${r.tip}`}</h2>
    <button class="zatvori" aria-label="Zatvori raspored i vrati maketu"><svg width="16" height="16" viewBox="0 0 16 16" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M2 2l12 12M14 2 2 14"/></svg></button>
    <p>${daljina(r.km)}, teret ${broj(r.kg)} od ${broj(inst.flota[r.tip].kapacitet_kg)}${jedinica}, trošak ${novac(r.trosak)}</p>
    <table><thead><tr><th><span class="vh">Redni broj</span></th><th scope="col">${inst.ravan ? 'Kupac' : 'Market'}</th><th scope="col">Dolazak</th><th scope="col">Prozor</th></tr></thead>
    <tbody>${redovi.join('')}<tr><td></td><td>Povratak u centar</td><td><b>${vrijeme(r.povratak)}</b></td><td>do ${vrijeme(inst.centar.do)}</td></tr></tbody></table>`;
  k.scrollTop = 0;
}

/** Izaberi vozilo (mapa se spušta u 2D i zumira na rutu) ili null za povratak na maketu. */
function izaberi(i) {
  if (i !== null && napredak[algoritam]) return; // dok algoritam radi, raspored još ne postoji
  izbor = i;
  crtajKarton();
  $('#kocke').classList.toggle('ima', i !== null);
  $$('#kocke button').forEach((b, k) => b.setAttribute('aria-pressed', k === i));
  if (nacrtano) maketa.izaberiRutu(i);
}

$('#kocke').onclick = e => {
  const i = e.target.closest('button')?.dataset.vozilo;
  if (i !== undefined) izaberi(+i === izbor ? null : +i);
};
$('#karton').onclick = e => {
  if (e.target.closest('.zatvori')) {
    const staro = izbor;
    izaberi(null);
    $(`[data-vozilo="${staro}"]`).focus();
  } else if (e.target.closest('[data-red]')) {
    maketa.prikaziStanicu(+e.target.closest('[data-red]').dataset.red);
  }
};
addEventListener('keydown', e => { if (e.key === 'Escape' && izbor !== null) izaberi(null); });

// ---------- parametri i pokretanje ----------

function crtajParametre() {
  $('#parametri').innerHTML = `<h2>${IMENA[algoritam]}</h2><div class="polja">${Object.entries(parametri[algoritam]).map(([ime, v]) =>
    `<label>${NAZIV_PARAMETRA[ime]}<input type="number" step="any" name="${ime}" value="${v}"></label>`).join('')}</div>
    <p>Broj ocjena i seed važe za oba algoritma, da poređenje bude pošteno.</p>`;
}

$('#parametri').oninput = e => {
  const { name: ime, value } = e.target, vrijednost = value === '' ? null : +value;
  const zaKoga = ime === 'budzet' || ime === 'seed' ? Object.keys(parametri) : [algoritam];
  zaKoga.forEach(a => { parametri[a][ime] = vrijednost; });
};
$('#parametri').onsubmit = e => { e.preventDefault(); $('#pokreni').click(); };

const brojevi = () => Object.values(napredak).map(n => n.broj).filter(Boolean);

async function zaustavi() {
  const moji = brojevi();
  napredak = {};
  if (moji.length) await server('api/stani', { brojevi: moji });
}
// Kad se tab zatvori ili osvježi, zaustavi i algoritme koje je pokrenuo.
addEventListener('pagehide', () => {
  if (LOKALNO && brojevi().length) fetch('api/stani', { method: 'POST', keepalive: true, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ brojevi: brojevi() }) });
});

$('#pokreni').onclick = async () => {
  $('#postavke').open = false;
  if (Object.keys(napredak).length) {
    await zaustavi();
    return prikazi();
  }
  pokreni([algoritam]);
};

async function pokreni(koji) {
  pustiDan(false);
  if (izbor !== null) izaberi(null);
  javi('');
  grafOtvoren = true;
  // Oba algoritma rade istovremeno, svaki u svom procesu na serveru.
  await Promise.all(koji.map(a => prati(a, ucitavanje)));
}

/** Pokreni jedan algoritam i prikazuj njegov napredak dok ne završi. */
async function prati(a, moje) {
  const ovo = napredak[a] = { ocjena: 0, budzet: parametri[a].budzet, tacke: [] };
  const vazi = () => moje === ucitavanje && napredak[a] === ovo; // false kad je prekinuto ili je otvorena druga instanca
  crtajKartice();
  try {
    const { broj: mojBroj } = await server('api/pokreni', { ime: inst.ime, algoritam: a, parametri: parametri[a] });
    if (!vazi()) return server('api/stani', { brojevi: [mojBroj] }); // prekinuto prije nego što je server odgovorio
    ovo.broj = mojBroj;
    let zadnji = null;
    while (vazi()) {
      await cekaj(250);
      if (!vazi()) return;
      const s = await server(`api/stanje?broj=${mojBroj}`);
      if (!vazi()) return;
      Object.assign(ovo, s);
      crtajKartice();
      if (s.rezultat || s.neuspjeh) break;
      if (a !== algoritam) zadnji = null; // kad se korisnik vrati na ovaj algoritam, rute se crtaju ponovo
      else if (s.rute.length && s.trosak !== zadnji) {
        zadnji = s.trosak;
        await prikaziNapredak(s.rute, () => vazi() && a === algoritam);
      }
    }
    if (!vazi()) return;
    delete napredak[a];
    rezultati[a] = ovo.rezultat ?? { neuspjeh: ovo.neuspjeh };
  } catch (e) {
    if (!vazi()) return;
    delete napredak[a];
    javi(e.message);
    return prikazi();
  }
  if (a !== algoritam) return crtajKartice();
  await prikazi();
  // Dok su se čekali putevi, korisnik je mogao pokrenuti novo računanje ili otvoriti nešto drugo.
  if (napredak[a] || a !== algoritam || !uspjeh(rezultati[a]) || moje !== ucitavanje) return;
  postaviVrijeme(inst.centar.od);
  pustiDan(true);
}

/** Najbolje rute do sada, dok algoritam još radi. Vremena još nisu poznata, pa se crtaju cijele, bez vozila. */
async function prikaziNapredak(lista, vazi) {
  const { od, do: kraj } = inst.centar;
  const bezVremena = lista.map(r => ({ stanice: r.marketi.map(id => [id, od, od]), povratak: od }));
  await dopuniPuteve(bezVremena);
  if (!vazi()) return;
  dan.t = (od + kraj) / 2;
  maketa.prikaziRute(bezVremena, putevi);
  postaviVrijeme(dan.t);
}

function javi(tekst, greska = true) {
  $('#poruka').classList.toggle('obicna', !greska);
  $('#poruka').textContent = tekst;
  $('#poruka').hidden = !tekst;
}

// ---------- početak ----------

$('#instanca').onchange = e => ucitaj(e.target.value);
$('#nova-otvori').onclick = async () => {
  ucitavanje++; // rute koje se još učitavaju ne smiju se nacrtati preko karte za novu instancu
  await zaustavi();
  pustiDan(false);
  izbor = null;
  crtajKarton();
  javi('');
  $('#postavke').open = false;
  nova.otvori();
};

async function pocetak() {
  if (!LOKALNO) javi('Učitavam Python u preglednik. Prvi put to traje nekoliko sekundi.', false);
  const podaci = await server('api/pocetak');
  javi('');
  parametri = podaci.parametri;
  await maketa.pokreniMaketu({
    naIzbor: izaberi,
    naMapu: nova.klikNaMapu,
    naMarker: nova.klikNaMarker,
    naVrijeme: t => { pustiDan(false); postaviVrijeme(t); },
    naStanicu: k => $$('#karton [data-red]').forEach((red, i) => red.classList.toggle('izabran', i === k)),
  });
  await nova.pripremiNovu({
    vozila: podaci.vozila,
    pocetniCentar: podaci.centar,
    gotova: async ime => { await osvjeziListu(); ucitaj(ime); },
    zatvorena: () => ucitaj($('#instanca').value),
  });
  await osvjeziListu(); // tek sad korisnik može birati instancu, jer su mapa i forma spremne
  await ucitaj('logistika_30.json');
}

pocetak().catch(e => javi(e.message));
