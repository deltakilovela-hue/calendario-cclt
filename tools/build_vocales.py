"""Cifra los datos del espacio de vocales y los deja listos para publicar.

Los datos en claro y la clave viven FUERA del repositorio, en
  ../vocales-cclt-privado/datos.json   (lo que se edita)
  ../vocales-cclt-privado/clave.txt    (la contraseña que se comparte con las vocales)
y este script escribe solo el archivo cifrado vocales/datos.enc.json.
Sin la contraseña, ese archivo no se puede leer aunque sea público.

Uso:  python tools/build_vocales.py
"""
import base64, json, os, re, secrets, sys, unicodedata
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

REPO = Path(__file__).resolve().parent.parent
PRIV = REPO.parent / 'vocales-cclt-privado'
SRC = PRIV / 'datos.json'
KEYFILE = PRIV / 'clave.txt'
OUT = REPO / 'vocales' / 'datos.enc.json'
ITER = 600_000

PALABRAS = ('pastel vela globo fiesta regalo confeti dulce flor luna sol estrella mango limon '
            'canela vainilla fresa cereza nube mar rio bosque monte jardin colibri delfin tortuga '
            'girasol tulipan arcoiris cometa brisa trueno coral perla jade rubi zafiro ambar '
            'guitarra tambor maraca violin piano trompeta acordeon flauta marimba arpa').split()


def clave():
    if KEYFILE.exists():
        return KEYFILE.read_text(encoding='utf-8').strip()
    pw = '-'.join(secrets.choice(PALABRAS) for _ in range(3)) + '-' + str(secrets.randbelow(90) + 10)
    KEYFILE.write_text(pw + '\n', encoding='utf-8')
    print('Se creó una contraseña nueva en', KEYFILE)
    return pw


def norm(pw):
    # igual que en la página: sin acentos, minúsculas, espacios -> guiones
    pw = ''.join(ch for ch in unicodedata.normalize('NFD', pw) if unicodedata.category(ch) != 'Mn')
    return re.sub(r'\s+', '-', pw.strip().lower())


def b64(b):
    return base64.b64encode(b).decode('ascii')


def main():
    data = json.loads(SRC.read_text(encoding='utf-8'))
    pw = clave()
    salt, iv = os.urandom(16), os.urandom(12)
    key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=ITER).derive(norm(pw).encode('utf-8'))
    plain = json.dumps(data, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    ct = AESGCM(key).encrypt(iv, plain, None)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({'v': 1, 'iter': ITER, 'salt': b64(salt), 'iv': b64(iv), 'ct': b64(ct)}), encoding='utf-8')
    print('Cifrado ->', OUT.relative_to(REPO), f'({len(data.get("cumples", []))} cumpleaños)')


if __name__ == '__main__':
    sys.exit(main())
