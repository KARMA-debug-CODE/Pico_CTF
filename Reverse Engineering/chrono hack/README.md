# Chronohack — picoCTF 2025 Write-up

**Category:** Reverse Engineering  
**Difficulty:** Medium 
**Challenge:** Chronohack  
**Author:** Theoneste ByagutangazapicoCTF  

## 1. Challenge Overview

The Chronohack challenge presents a token-generation service. The objective is to discover a randomly generated 20-character token and submit it to the remote server to retrieve the flag.
At first glance, this looks like a brute-force problem. However, the challenge provides a leaked token-generation source file, which reveals a weakness in how randomness is initialized.
The key vulnerability is the use of the current system time in milliseconds as the seed for Python's pseudo-random number generator.

## 2. Analysing the Source Code

The important part of the leaked source code is:

```python
alphabet = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"

random.seed(int(time.time() * 1000))

s = ""
for i in range(length):
    s += random.choice(alphabet)

return s
```

The token is generated using Python's `random` module.

The important observation is:

```python
random.seed(int(time.time() * 1000))
```

The seed is derived from the current Unix timestamp in milliseconds.

Python's `random` module is deterministic. If I know the seed and reproduce the exact same sequence of operations, I can generate the same token.
Therefore, instead of trying every possible 20-character combination, I only need to identify the approximate timestamp used by the server.

## 3. Understanding the Vulnerability

The token generator uses:

- A predictable alphabet.
- A fixed token length of 20 characters.
- Python's deterministic pseudo-random number generator.
- A timestamp-based seed.

The server allows only 50 guesses per connection.
This creates an opportunity: I can generate candidate tokens locally using nearby millisecond timestamps and submit them to the server.
If the correct seed is found, the generated token will match the server's token.

## 4. Our Initial Approach

My first approach was to write a Python script that:

1. Connected to the remote challenge server.
2. Recorded local timestamps.
3. Generated candidate tokens using nearby timestamps.
4. Submitted the candidates automatically.
5. Checked whether the server accepted a token.

I used the following token-generation logic:

```python
import random

alphabet = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"

def generate_token(seed):
    random.seed(seed)
    return ''.join(random.choice(alphabet) for _ in range(20))
```

This correctly reproduced the token-generation algorithm.
However, My first attempts failed.

## 5. Challenges We Encountered

### Challenge 1: Time synchronization

The most important problem was identifying the exact timestamp used by the remote server.
My local machine and the remote challenge server could have slightly different system times.
Even a difference of a few milliseconds could produce a completely different token.

I checked our local clock using:

```bash
date +%s%3N
```

I also checked the system time synchronization status:

```bash
timedatectl status
```

Although our machine had NTP synchronization enabled, this did not guarantee that its clock matched the remote server's clock exactly.

### Challenge 2: Network latency

Initially, I ran the script from our Kali Linux environment.
I measured the time before connecting, after connecting, and after receiving the server's welcome message.
Some of our observed connection delays were approximately:

- 620 ms
- 649 ms
- 842 ms

One connection even took over 2 seconds.

This made it difficult to estimate when the remote token generator had initialized.

### Challenge 3: Searching too narrow a timestamp range

My first scripts tested only 50 candidate timestamps around an estimated midpoint.
The problem was that our estimated timestamp could be outside that small window.
Consequently, all 50 guesses could fail even though our token-generation algorithm was correct.

### Challenge 4: Improving connection timing

I then moved the experiment to the picoCTF web shell.
This significantly reduced the observed connection delay. One diagnostic connection took approximately 68 ms from the initial timestamp measurement to receiving the server's welcome message.
This was an improvement, but it did not completely eliminate uncertainty about the remote server's clock and process startup time.

## 6. Learning from the Write-up Research

After several unsuccessful attempts, I studied another Chronohack solution.

The important improvement was to search across a much wider timestamp-adjustment range instead of testing only one narrow window.

The strategy was:

1. Record the local timestamp immediately before connecting.
2. Connect to the challenge server.
3. Generate 50 candidate tokens, incrementing the seed by one millisecond for each attempt.
4. Close the connection.
5. Reconnect to obtain a fresh challenge process.
6. Adjust the starting timestamp and repeat.

The adjustment range was expanded from approximately -50 ms to +1000 ms, using overlapping batches.

This approach covered a much larger range of possible clock differences and network timing variations.

The crucial lesson was that the algorithm was not the problem. My timestamp estimation was.

## 7. Final Exploitation Strategy

The final approach relied on reproducing the original token generator exactly and systematically searching possible timestamp seeds.
The core logic was:

```python
import random

ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"

def generate_token(seed):
    random.seed(seed)
    return ''.join(
        random.choice(ALPHABET)
        for _ in range(20)
    )
```

For each connection, the script used a timestamp captured immediately before connecting:

```python
start_time = time.time()
start_ms = int(start_time * 1000)
```

Candidate seeds were then calculated using:

```python
seed = start_ms + adjustment + attempt
```

Each connection provided 50 guesses. After exhausting those guesses, the script established a new connection and continued with another adjustment.
This made it possible to search a wider timestamp range without exceeding the server's 50-attempt limit on a single connection.

## 8. Results

After improving the timestamp search strategy and accounting for the timing issues encountered during my earlier attempts, I successfully retrieved the challenge flag.

**Flag:**

```text
academy{UseSecure#$_Random@j3n3r@T0rsc8b14049}
```

<escape> </escape>

## 9. What We Learned

This challenge demonstrated several important cybersecurity and programming concepts:

- **PRNG predictability:** Python's `random` module is deterministic and should not be used for security-sensitive token generation.
- **Weak seeding:** Using timestamps as seeds can make generated values predictable when an attacker can estimate the generation time.
- **Timing attacks:** Small differences in execution and network timing can significantly affect an exploitation attempt.
- **Network latency:** The time a client observes is not necessarily the time at which a remote process was initialized.
- **Automation:** Python sockets can automate interactions with remote services and systematically test candidate values.
- **Reverse engineering:** Understanding the source code can reveal weaknesses that are not immediately visible from the program's external behaviour.

## 10. Security Recommendation

For security-sensitive token generation, developers should avoid Python's ordinary `random` module.

Instead, use Python's `secrets` module:

```python
import secrets
import string

alphabet = string.ascii_letters + string.digits

token = ''.join(
    secrets.choice(alphabet)
    for _ in range(20)
)
```

The `secrets` module is designed for generating cryptographically strong random values suitable for authentication tokens and other security-sensitive applications.

## Conclusion

Chronohack was a good demonstration of how a seemingly random authentication token can become predictable because of an insecure seed-generation mechanism.
My biggest obstacle was not reproducing Python's random algorithm. It was estimating the remote server's timestamp accurately enough.
By investigating the timing behaviour, measuring network latency, improving my search range, and automating the connection process, I successfully recovered the flag.

**Challenge completed.**
