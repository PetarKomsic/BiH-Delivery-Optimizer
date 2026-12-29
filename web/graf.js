// Graf napretka: kako najbolji nađeni trošak pada dok algoritam troši ocjene. Oba algoritma su na istom grafu.

import { $, broj } from './pomoc.js';

const VISINA = 112, GORE = 8, DOLJE = 20; // px; ispod grafa je mjesto za broj ocjena

/** Okrugle vrijednosti između od i kraj, npr. 4.800, 5.000, 5.200. */
function oznake(od, kraj) {
  const najmanje = (kraj - od) / 4;
  const red = 10 ** Math.floor(Math.log10(najmanje));
  const korak = [1, 2, 2.5, 5, 10].map(k => k * red).find(k => k >= najmanje);
  const lista = [];
  for (let i = Math.ceil(od / korak); i * korak <= kraj; i++) lista.push(i * korak);
  return lista.map(v => [v, broj(v, Number.isInteger(korak) ? 0 : 2)]);
}

/** linije: [{algoritam, ime, budzet, doSada: potrošeno ocjena, tacke: [[broj ocjena, trošak], ...] za svako poboljšanje}] */
export function nacrtajGraf(linije) {
  $('#graf p').innerHTML = linije.map(l => `<span class="linija-${l.algoritam}">${l.ime}</span>`).join('');
  const svg = $('#graf svg'), sirina = svg.clientWidth;
  if (!sirina) return; // graf se trenutno ne vidi
  const troskovi = linije.flatMap(l => l.tacke.map(t => t[1]));
  const najviseOcjena = Math.max(1, ...linije.map(l => l.budzet));
  let min = Math.min(...troskovi), max = Math.max(...troskovi);
  const rub = (max - min) * 0.06 || max * 0.01; // kad se trošak nije mijenjao, linija je u sredini
  min -= rub;
  max += rub;
  const redovi = troskovi.length ? oznake(min, max) : [];
  const lijevo = Math.max(0, ...redovi.map(([, tekst]) => tekst.length)) * 7 + 8, dno = VISINA - DOLJE;
  const x = ocjena => lijevo + ocjena / najviseOcjena * (sirina - lijevo - 4);
  const y = trosak => GORE + (max - trosak) / (max - min) * (dno - GORE);
  svg.innerHTML = redovi.map(([v, tekst]) => `<path class="mreza" d="M${lijevo} ${y(v)}H${sirina}"/><text x="${lijevo - 8}" y="${y(v) + 4}" text-anchor="end">${tekst}</text>`).join('')
    + `<path class="osa" d="M${lijevo} ${dno}H${sirina}"/><text x="${lijevo}" y="${VISINA - 4}">0</text><text x="${sirina}" y="${VISINA - 4}" text-anchor="end">${broj(najviseOcjena)} ocjena</text>`
    + linije.filter(l => l.tacke.length).map(({ algoritam, doSada, tacke }) => {
      // Između dva poboljšanja najbolji trošak se ne mijenja, pa je linija stepenasta.
      const stepenice = tacke.map(([o, t], i) => (i ? `H${x(o).toFixed(1)}V${y(t).toFixed(1)}` : `M${x(o).toFixed(1)} ${y(t).toFixed(1)}`)).join('');
      return `<path class="linija-${algoritam}" d="${stepenice}H${x(doSada).toFixed(1)}"/><circle class="linija-${algoritam}" cx="${x(doSada)}" cy="${y(tacke.at(-1)[1])}" r="3.5"/>`;
    }).join('');
}
