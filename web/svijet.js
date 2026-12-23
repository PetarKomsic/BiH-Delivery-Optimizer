// "Svijet" je ravan ploče na kojoj leži karta: jedna jedinica je oko 1,1 km, x raste na istok, a y na jug.
// Koriste ga maketa.js i crtac.js.

export const uSvijet = ([sir, duz]) => [(duz - 17.72) * 72, (43.93 - sir) * 100];
export const izSvijeta = ([x, y]) => [43.93 - y / 100, 17.72 + x / 72];

/** Pravougaonik oko tačaka: [najmanje x, najmanje y, najveće x, najveće y]. */
export function okvir(tacke) {
  const o = [Infinity, Infinity, -Infinity, -Infinity];
  for (const [x, y] of tacke) {
    if (x < o[0]) o[0] = x;
    if (y < o[1]) o[1] = y;
    if (x > o[2]) o[2] = x;
    if (y > o[3]) o[3] = y;
  }
  return o;
}
