/* arma.cjs — arma la matrioska de prueba con lo que hizo cancion.py.
   node arma.cjs CARPETA_DE_WAV CARPETA_DE_INSTRUMENTOS SALIDA.mka

   SPDX-FileCopyrightText: 2026 Andromeda Linux
   SPDX-License-Identifier: GPL-2.0-or-later */
const fs = require('fs'), path = require('path'), Flac = require('../pagina/flac.js'), M = require('../pagina/matrioska.js'), A = require('../pagina/archivos.js');
const [, , wavs, instrumentos, salida] = process.argv, lee = n => { const v = A.audio(new Uint8Array(fs.readFileSync(path.join(wavs, n + '.wav')))); return { ...Flac.escribe(v.canales, v.hz, v.bits), onda: M.perfil(v.canales) }; };
const PISTAS = [['Maderas y tambor', 'percusion', '#1E7C76', 'percusion'], ['Contrabajo', 'bajo', '#E89A1E', 'bajo'], ['Guitarra', 'guitarra', '#C44A28', 'melodia'], ['Guitarra eléctrica', 'electrica', '#E8687A', 'melodia'], ['Cajita de música', 'cajita', '#6A50B4', 'melodia'], ['Coro', 'coro', '#3C78BE', 'voz']];
(async () => {
  const comun = { titulo: 'Dos millones de años', artista: 'Sudo', hecha: '2026-12-27' }, datos = { tempo: 108, compas: '3/4', tono: 'Do menor' }, blob = f => new Blob([fs.readFileSync(f)]), mezcla = lee('cancion'), idea = lee('semilla');
  const semilla = await M.escribe({ ...comun, muneca: 'semilla', pistas: [{ ...idea, nombre: 'Así empezó' }], onda: idea.onda, letra: 'Una noche, frente al mar, vi Andrómeda. Me dijeron que esa luz salió de allá hace unos dos millones y medio de años, cuando todavía no existía la gente como la de ahora.\n\nMe dio por silbarle algo, para contestarle. Lo grabé con el teléfono, con todo y olas. Esto es lo que salió.' });
  const proyecto = await A.empaca([['Dos millones de años/cancion.py', path.join(__dirname, 'cancion.py')], ['Dos millones de años/instrumentos.py', path.join(instrumentos, 'instrumentos.py')], ['Dos millones de años/materia.py', path.join(instrumentos, 'materia.py')], ['Dos millones de años/Dos millones de años.mid', path.join(wavs, 'Dos millones de años.mid')], ['Dos millones de años/LEEME.txt', path.join(__dirname, 'LEEME.txt')]].map(([nombre, f]) => ({ nombre, blob: blob(f) })));
  const taller = await M.escribe({ ...comun, muneca: 'taller', pistas: [M.toctoc(2)], datos: { programa: 'Python', ...datos, notas: 'La canción es un programa: cada cuerda, cada golpe y cada voz se calculan. Cámbiale el tempo o las notas y vuelve a tocarla.', archivos: (await A.desempaca(proyecto)).map(x => x.nombre) }, adjuntos: [{ nombre: 'proyecto.zip', mime: 'application/zip', datos: proyecto }] }, { blob: semilla, muneca: 'semilla' });
  const p = PISTAS.map(([nombre, que, color, tipo]) => ({ ...lee(nombre), nombre, que, color, tipo }));
  const pistas = await M.escribe({ ...comun, muneca: 'pistas', datos, onda: mezcla.onda, pistas: [{ ...mezcla, nombre: 'Mezcla' }, ...p], lista: p.map(({ nombre, que, color, onda }) => ({ nombre, que, color, onda })) }, { blob: taller, muneca: 'taller' });
  const todo = await M.escribe({ ...comun, muneca: 'cancion', datos, onda: mezcla.onda, pistas: [{ ...mezcla, nombre: 'Mezcla' }], adjuntos: [{ nombre: 'cover.jpg', mime: 'image/jpeg', datos: blob(path.join(__dirname, '../pagina/cover.jpg')) }] }, { blob: pistas, muneca: 'pistas' });
  fs.writeFileSync(salida, Buffer.from(await todo.arrayBuffer()));
  console.log((todo.size / 1e6).toFixed(1), 'MB · mezcla', (mezcla.cuadros.reduce((s, q) => s + q.length, 0) / 1e6).toFixed(1), '·', p.map(x => x.nombre + ' ' + (x.cuadros.reduce((s, q) => s + q.length, 0) / 1e6).toFixed(1)).join(', '), '· semilla', (semilla.size / 1e6).toFixed(1), '· taller', (taller.size / 1e6).toFixed(2));
})();
