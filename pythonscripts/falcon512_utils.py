from falcon_python import Falcon512
from typing import Tuple


def create_keypairs()-> Tuple[bytes,bytes]:
    public_key, private_key = Falcon512.generate_keypair()
    return public_key,private_key

def is_msg_valid(msg: str, pk: bytes, sk: bytes )-> bool:
        try:
            signed = Falcon512.sign_message(msg.encode("utf-8"),sk)
            verified_msg = Falcon512.verify_sign(signed, pk)
            return verified_msg == msg.encode("utf-8")
        except Exception as e:
             return False




