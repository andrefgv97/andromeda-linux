"""Probar el perfil en una raíz de prueba, sin invocar el Homebrew del equipo."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from apoyo import REPO


@unittest.skipUnless((REPO / 'build_files/83-brew.sh').is_file(), "solo en el repositorio")
class PerfilBrew(unittest.TestCase):
    def test_solo_en_la_sesion_de_la_cuenta(self):
        with tempfile.TemporaryDirectory() as directorio:
            raiz = Path(directorio)
            perfiles = raiz / 'etc/profile.d'
            perfiles.mkdir(parents=True)
            paso = ['bash', str(REPO / 'build_files/83-brew.sh')]
            ambiente = {**os.environ, 'ROOT': directorio}
            subprocess.run(paso, env=ambiente, check=True)
            self.assertFalse(list(perfiles.iterdir()))
            for nombre in ('brew.sh', 'brew-bash-completion.sh'):
                (perfiles / nombre).write_text('echo perfil\n')
            for _ in range(2):
                subprocess.run(paso, env=ambiente, check=True)
            (raiz / 'prefix').mkdir()
            for perfil in perfiles.iterdir():
                fuente = perfil.read_text()
                self.assertEqual(fuente.count('# Andromeda:'), 1)
                def ejecutar(comando, uid, dominio):
                    (raiz / 'contexto').write_bytes(f'system_u:system_r:{dominio}:s0'.encode()+b'\x00')
                    guion = fuente.replace('/home/linuxbrew/.linuxbrew', directorio + '/prefix')
                    guion = guion.replace('/proc/self/attr/current', directorio + '/contexto')
                    (raiz / 'perfil').write_text(guion.replace('EUID:', 'PRUEBA_UID:'))
                    return subprocess.check_output(['bash','-c','. "$1"', comando, str(raiz / 'perfil')],
                                                   env={**ambiente, 'PRUEBA_UID':str(uid)}, text=True)
                self.assertEqual(ejecutar('bash', 1000, 'unconfined_t'), 'perfil\n')
                self.assertEqual(ejecutar('bash', 0, 'unconfined_t'), '')
                self.assertEqual(ejecutar('bash', 1000, 'xdm_t'), '')
                self.assertEqual(ejecutar('wayland-session', 1000, 'unconfined_t'), '')
