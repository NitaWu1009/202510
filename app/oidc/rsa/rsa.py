import base64
import logging

from Crypto.Cipher import PKCS1_v1_5
from Crypto.PublicKey import RSA

from . import RSA_PATH

PUBLIC_KEY_PATH = f"{RSA_PATH}/public.pem"
PRIVATE_KEY_PATH = f"{RSA_PATH}/private.pem"


def generate_rsa_keys():
    key = RSA.generate(2048)

    private_key = key.export_key(passphrase="apmic")
    public_key = key.publickey().export_key()

    with open(PRIVATE_KEY_PATH, "wb") as priv_file:
        priv_file.write(private_key)
    with open(PUBLIC_KEY_PATH, "wb") as pub_file:
        pub_file.write(public_key)
    logging.info("Generated RSA key successfully...")


def load_public_key():
    with open(PUBLIC_KEY_PATH, "rb") as f:
        public_key = f.read()
    return public_key.decode("utf-8")


def load_private_key():
    with open(PRIVATE_KEY_PATH, "rb") as f:
        private_key = RSA.import_key(f.read(), passphrase="apmic")
    return private_key


def decrypt_password(encrypted_password: str):
    private_key = load_private_key()
    cipher = PKCS1_v1_5.new(private_key)
    encrypted_message_bytes = base64.b64decode(encrypted_password)
    decrypted_message = cipher.decrypt(encrypted_message_bytes, None)
    return decrypted_message.decode("utf-8")
