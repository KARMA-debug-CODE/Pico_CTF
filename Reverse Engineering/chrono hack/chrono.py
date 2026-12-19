
#!/usr/bin/env python3

import socket
import time
import random
import argparse

ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
TOKEN_LENGTH = 20
GUESSES_PER_CONNECTION = 50


def generate_token(seed):
    """Reproduce the challenge's token-generation algorithm."""
    random.seed(seed)
    return ''.join(
        random.choice(ALPHABET)
        for _ in range(TOKEN_LENGTH)
    )


def attempt_batch(host, port, adjustment):
    """Try 50 candidate seeds on one fresh connection."""

    start_ms = int(time.time() * 1000) + adjustment

    print(f"\n[+] Adjustment: {adjustment} ms")

    try:
        with socket.create_connection((host, port), timeout=5) as sock:
            sock.settimeout(5)

            banner = sock.recv(4096)
            print(banner.decode(errors="replace"))

            for attempt in range(GUESSES_PER_CONNECTION):
                seed = start_ms + attempt
                token = generate_token(seed)

                print(
                    f"[*] Attempt {attempt + 1}/50 "
                    f"| Seed: {seed}"
                )

                sock.sendall(token.encode() + b"\n")

                response = b""

                while b"Enter your guess" not in response:
                    chunk = sock.recv(4096)

                    if not chunk:
                        break

                    response += chunk

                print(response.decode(errors="replace"))

                if b"Congratulations" in response:
                    print("\n[+] SUCCESS! Token accepted.")
                    return True

                if b"Sorry" not in response:
                    print("[-] Unexpected server response.")
                    return False

    except (OSError, TimeoutError) as error:
        print(f"[-] Connection error: {error}")

    return False


def main():
    parser = argparse.ArgumentParser(
        description="Chronohack timestamp-seed solver"
    )

    parser.add_argument("host", help="Challenge server hostname")
    parser.add_argument("port", type=int, help="Challenge server port")

    args = parser.parse_args()

    print("[+] Chronohack solver started")

    for adjustment in range(-50, 1000, 40):
        if attempt_batch(args.host, args.port, adjustment):
            print("[+] Challenge solved!")
            return

    print("[-] Search range exhausted.")


if __name__ == "__main__":
    main()
