// Radnik (web worker) u kojem Python radi u pregledniku. Koristi se samo na GitHub Pages, vidi python.js.

import { loadPyodide } from 'https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs';

async function ucitajPython() {
  const [py, projekat] = await Promise.all([loadPyodide(), fetch('projekat.zip').then(o => o.arrayBuffer())]);
  py.unpackArchive(projekat, 'zip', { extractDir: '/projekat' });
  py.FS.mkdirTree('/projekat/data/nove_instance');
  py.runPython('import sys; sys.path.insert(0, "/projekat/src")');
  return { py, modul: py.pyimport('u_pregledniku') };
}
const ucitan = ucitajPython();

/** Poruka: {id, funkcija iz u_pregledniku.py, argumenti, fajlovi: putanja -> tekst}. */
onmessage = async ({ data: { id, funkcija, argumenti, fajlovi } }) => {
  try {
    const { py, modul } = await ucitan;
    for (const [putanja, tekst] of Object.entries(fajlovi)) py.FS.writeFile(`/projekat/${putanja}`, tekst);
    let zadnja;
    const javi = tekst => { zadnja = JSON.parse(tekst); postMessage({ id, poruka: zadnja }); };
    const rezultat = modul[funkcija](...argumenti, ...(funkcija === 'odgovori' ? [] : [javi]));
    // Nova instanca postoji samo u memoriji radnika, pa se njen fajl šalje stranici da ga sačuva.
    const fajl = funkcija === 'nova' && zadnja.ime ? py.FS.readFile(`/projekat/data/nove_instance/${zadnja.ime}.json`, { encoding: 'utf8' }) : null;
    postMessage({ id, gotovo: true, rezultat, fajl });
  } catch (e) {
    console.error(e);
    postMessage({ id, greska: 'Python u pregledniku nije uspio. Provjeri internet i osvježi stranicu.' });
  }
};
