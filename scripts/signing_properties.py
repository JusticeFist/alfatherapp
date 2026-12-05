"""Write the temporary Java properties file for CI release signing."""
import os
from pathlib import Path


def escape(value):
    encoded = value.encode("utf-16-be")
    return "".join(f"\\u{int.from_bytes(encoded[i:i + 2], 'big'):04x}" for i in range(0, len(encoded), 2))


def properties(store_password, key_alias, key_password):
    return ("storeFile=upload.jks\n"
            f"storePassword={escape(store_password)}\n"
            f"keyAlias={escape(key_alias)}\n"
            f"keyPassword={escape(key_password)}\n")


if __name__ == "__main__":
    Path("keystore.properties").write_text(properties(
        os.environ["UPLOAD_KEYSTORE_PASSWORD"], os.environ["UPLOAD_KEY_ALIAS"], os.environ["UPLOAD_KEY_PASSWORD"]
    ), encoding="ascii")
