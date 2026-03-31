import base64
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.fernet import Fernet

def generate_rsa_keypair():
    """Generates an RSA private and public key pair."""
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
    )
    public_key = private_key.public_key()
    return private_key, public_key

def serialize_public_key(public_key) -> str:
    """Serializes a public key to a PEM formatted string."""
    pem = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    )
    return pem.decode('utf-8')

def deserialize_public_key(pem_string: str):
    """Deserializes a PEM formatted string back into a public key object."""
    return serialization.load_pem_public_key(pem_string.encode('utf-8'))

def generate_aes_key() -> str:
    """Generates a URL-safe base64-encoded 32-byte Fernet key."""
    return Fernet.generate_key().decode('utf-8')

def wrap_aes_key(public_key, aes_key_str: str) -> str:
    """Encrypts an AES key string with an RSA public key."""
    aes_key_bytes = aes_key_str.encode('utf-8')
    ciphertext = public_key.encrypt(
        aes_key_bytes,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None
        )
    )
    return base64.b64encode(ciphertext).decode('utf-8')

def unwrap_aes_key(private_key, wrapped_aes_key_b64: str) -> str:
    """Decrypts a base64 encoded wrapped AES key using an RSA private key."""
    ciphertext = base64.b64decode(wrapped_aes_key_b64)
    aes_key_bytes = private_key.decrypt(
        ciphertext,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None
        )
    )
    return aes_key_bytes.decode('utf-8')

def encrypt_payload(aes_key_str: str, plaintext: str) -> str:
    """Encrypts a plaintext string using Fernet."""
    f = Fernet(aes_key_str.encode('utf-8'))
    ciphertext = f.encrypt(plaintext.encode('utf-8'))
    return ciphertext.decode('utf-8')

def decrypt_payload(aes_key_str: str, ciphertext: str) -> str:
    """Decrypts a Fernet ciphertext back to a plaintext string."""
    f = Fernet(aes_key_str.encode('utf-8'))
    plaintext_bytes = f.decrypt(ciphertext.encode('utf-8'))
    return plaintext_bytes.decode('utf-8')
