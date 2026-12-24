// Crta puteve i rijeke ispod ruta. Radi kao web worker, dakle odvojeno od stranice.
//
// Na uvećanoj karti ima nekoliko hiljada puteva i njihovo crtanje traje duže od jedne slike. Zato maketa.js
// za to vrijeme pomjera zadnju sliku koju ima, a kad ovdje bude gotova nova, samo ih zamijeni.

import { okvir, uSvijet } from './svijet.js';

const MORE = '#2a6c74', KOPNO = '#fbfcf8';                                               // --dan i .lice iz stil.css
const RIJEKA = ['#8fc7d8', 2];                                                          // [boja, debljina]
const AUTOPUT = ['#a9b8b1', 2.4], MAGISTRALA = ['#c9d3cd', 1.3];                        // cijela BiH
const KLASE = [['#a9b8b1', 3.6], ['#c9d3cd', 2.8], ['#d3dcd7', 1.8], ['#e0e7e2', 1.2]]; // uvećano: autoput, magistralni, regionalni, lokalni

const preuzmi = async ime => (await fetch(ime)).json();
const pripremi = linije => linije.map(l => { const tacke = l.map(uSvijet); return { tacke, okvir: okvir(tacke) }; });

const podloga = preuzmi('podloga.json').then(({ rijeke, magistrale, autoputevi }) =>
  ({ rijeke: pripremi(rijeke), magistrale: pripremi(magistrale), autoputevi: pripremi(autoputevi) }));

let mreza = null; // svi putevi po klasama; treba tek na uvećanoj karti, pa stranica ne čeka da se učita
podloga.then(() => preuzmi('putevi_bih.json')).then(({ cvorovi, dionice }) => {
  mreza = KLASE.map((_, k) => pripremi(dionice.filter(d => d[2] === k).map(([a, b, , , tacke]) => [cvorovi[a], ...tacke, cvorovi[b]])));
  postMessage({ stiglaMreza: true });
});

/** m je kamera kao matrica, rub koliko je slika veća od scene, a ploca linije benchmark ploče (ili null).
 *  kopno je rub ploče na telefonu, inače null. Neki telefoni prozirnu sliku prikažu na crnoj podlozi, pa se
 *  tamo crtaju i pozadina i kopno, i slika nema prozirnih dijelova. */
onmessage = async ({ data }) => {
  const { m, rub, sirina, visina, gustoca, uvecano, ploca, kopno } = data;
  const osnovno = await podloga;
  const platno = new OffscreenCanvas(Math.round((1 + 2 * rub) * sirina * gustoca), Math.round((1 + 2 * rub) * visina * gustoca));
  const c = platno.getContext('2d', { willReadFrequently: true, alpha: !kopno }); // crta procesor, da grafička ostane slobodna za mapu
  const kamera = new DOMMatrix([gustoca, 0, 0, gustoca, rub * sirina * gustoca, rub * visina * gustoca]).multiply(new DOMMatrix(m));
  const nazad = kamera.inverse(), uvecanje = Math.hypot(kamera.a, kamera.b);
  const uglovi = [[0, 0], [platno.width, 0], [0, platno.height], [platno.width, platno.height]];
  const [x1, y1, x2, y2] = okvir(uglovi.map(([x, y]) => { const t = nazad.transformPoint({ x, y }); return [t.x, t.y]; }));

  const crtaj = (linije, [boja, debljina]) => {
    c.setTransform(kamera);
    c.beginPath();
    for (const { tacke, okvir: o } of linije) {
      if (o[0] > x2 || o[2] < x1 || o[1] > y2 || o[3] < y1) continue; // nije na slici
      let [x, y] = tacke[0];
      c.moveTo(x, y);
      for (let i = 1; i < tacke.length; i++) {
        const [a, b] = tacke[i];
        if (i < tacke.length - 1 && Math.abs(a - x) + Math.abs(b - y) < 1.5 / uvecanje) continue; // bliže od 1,5 piksela
        c.lineTo(x = a, y = b);
      }
    }
    c.resetTransform(); // debljina linije je u pikselima, bez obzira na uvećanje
    c.strokeStyle = boja;
    c.lineWidth = debljina * gustoca;
    c.stroke();
  };

  if (kopno) {
    c.fillStyle = MORE;
    c.fillRect(0, 0, platno.width, platno.height);
    c.setTransform(kamera);
    c.beginPath();
    for (const [x, y] of kopno) c.lineTo(x, y);
    c.fillStyle = KOPNO;
    c.fill();
  }
  c.lineJoin = c.lineCap = 'round';
  if (ploca) {
    crtaj(ploca.map(tacke => ({ tacke, okvir: okvir(tacke) })), MAGISTRALA);
  } else {
    crtaj(osnovno.rijeke, RIJEKA);
    if (uvecano && mreza && uvecanje > 7 * gustoca) {
      for (const k of uvecanje < 14 * gustoca ? [2, 1, 0] : [3, 2, 1, 0]) crtaj(mreza[k], KLASE[k]); // važniji preko sporednih
    } else {
      crtaj(osnovno.magistrale, MAGISTRALA);
      crtaj(osnovno.autoputevi, AUTOPUT);
    }
  }
  const slika = platno.transferToImageBitmap();
  postMessage({ slika, m, kljuc: data.kljuc, verzija: data.verzija }, [slika]);
};
