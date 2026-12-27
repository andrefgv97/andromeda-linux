/* muestra.cjs — prepara la canción de muestra para la página: las pistas en MP3, que pesan poco y cualquiera las puede revisar,
   y una ficha con lo demás. La matrioska se arma en el aparato de quien la abre, con el mismo código de «Haz la tuya».
   node muestra.cjs CARPETA_DE_WAV CARPETA_DE_INSTRUMENTOS CARPETA_DE_LA_PAGINA

   SPDX-FileCopyrightText: 2026 Andromeda Linux
   SPDX-License-Identifier: GPL-2.0-or-later */
const fs = require('fs'), path = require('path'), { execFileSync } = require('child_process'), M = require('../pagina/matrioska.js'), A = require('../pagina/archivos.js');
const [, , wavs, instrumentos, pagina] = process.argv, donde = path.join(pagina, 'muestra'); fs.rmSync(donde, { recursive: true, force: true }); fs.mkdirSync(donde, { recursive: true });
const lee = n => A.audio(new Uint8Array(fs.readFileSync(path.join(wavs, n + '.wav'))));
function mp3(n, archivo, calidad) { const f = path.join(donde, archivo); execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', path.join(wavs, n + '.wav'), '-c:a', 'libmp3lame', ...calidad, '-map_metadata', '-1', f]); return { archivo: 'muestra/' + archivo, bytes: fs.statSync(f).size }; }
const PISTAS = [['Maderas y tambor', 'percusion', '#1E7C76', 'percusion', 'maderas'], ['Contrabajo', 'bajo', '#E89A1E', 'bajo', 'contrabajo'], ['Guitarra', 'guitarra', '#C44A28', 'melodia', 'guitarra'], ['Guitarra eléctrica', 'electrica', '#E8687A', 'melodia', 'electrica'], ['Cajita de música', 'cajita', '#6A50B4', 'melodia', 'cajita'], ['Coro', 'coro', '#3C78BE', 'voz', 'coro']];
const mezcla = lee('cancion'), idea = lee('semilla'), texto = f => fs.readFileSync(f, 'utf8');
const ficha = {
  titulo: 'Dos millones de años', artista: 'Sudo', hz: mezcla.hz, muestras: mezcla.canales[0].length, onda: M.perfil(mezcla.canales), portada: 'cover.jpg',
  pistas: PISTAS.map(([nombre, que, color, tipo, a]) => ({ nombre, que, color, tipo, onda: M.perfil(lee(nombre).canales), ...mp3(nombre, a + '.mp3', ['-q:a', '1']) })),
  semilla: { muestras: idea.canales[0].length, onda: M.perfil(idea.canales), ...mp3('semilla', 'semilla.mp3', ['-b:a', '112k']), letra: 'Una noche, frente al mar, vi Andrómeda. Me dijeron que esa luz salió de allá hace unos dos millones y medio de años, cuando todavía no existía la gente como la de ahora.\n\nMe dio por silbarle algo, para contestarle. Lo grabé con el teléfono, con todo y olas. Esto es lo que salió.' },
  datos: { programa: 'Python', tempo: 108, compas: '3/4', tono: 'Do menor', notas: 'La canción es un programa: cada cuerda, cada golpe y cada voz se calculan. Cámbiale el tempo o las notas y vuelve a tocarla.' },
  archivos: Object.fromEntries([['LEEME.txt', path.join(__dirname, 'LEEME.txt')], ['cancion.py', path.join(__dirname, 'cancion.py')], ['instrumentos.py', path.join(instrumentos, 'instrumentos.py')], ['materia.py', path.join(instrumentos, 'materia.py')]].map(([n, f]) => ['Dos millones de años/' + n, texto(f)])),
};
fs.writeFileSync(path.join(donde, 'ficha.json'), JSON.stringify(ficha, null, 1)); console.log(ficha.pistas.map(p => `${p.nombre} ${(p.bytes / 1e6).toFixed(2)}`).join(', '), '· semilla', (ficha.semilla.bytes / 1e6).toFixed(2), '· total', ((ficha.pistas.reduce((s, p) => s + p.bytes, 0) + ficha.semilla.bytes) / 1e6).toFixed(1), 'MB');
