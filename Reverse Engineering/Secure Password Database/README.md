# Secure_Password_database
This is a CTF (capture the flag) challenge for what used to be PICO CTF now is Cylabacademy(https://cylabacademy.org/) , The challenge is a Reverse Engineer category and named:Secure_Password_Database.

# 1. Challenge Description

The challenge provides an authentication program that asks us to create a password, displays the password stored in its database, and then asks us to enter a hash to access the account.

The remote service is:
nc chatelaine.cylabacademy.net 29815 ## the port changes every after launching a new instance 


## Our objective is to understand how the program generates the expected hash and use that knowledge to authenticate successfully.

# 2. Examining the Executable

The challenge provides an ELF executable named: system.out.
First, I identified the file:

file system.out

Then I checked its security protections using:
checksec --file=system.out

The results showed:

    Full RELRO
    Stack Canary enabled
    NX enabled
    PIE enabled
    55 symbols

The binary also contained useful debugging symbols, making reverse engineering easier.

# 3. connecting to the remote:
After connecting using netcat (nc chatelaine.cylabacademy.net 29815) the following results shows :
   Please set a password for your account:
   Your successfully stored password:
   Enter your hash to access your account!
   
# 4.Opening the Binary in Ghidra

I opened system.out in Ghidra and allowed it to analyze the executable.
I navigated to the Symbol Tree and found these functions:

    main
    hash
    make_secret

These functions were particularly important because they revealed how the authentication system worked.

# 5. Understanding the hash() Function

I opened the hash function in Ghidra.
Its reconstructed pseudocode was:

long hash(byte *param_1)
{
    byte *local_20;
    long local_10;

    local_10 = 0x1505;
    local_20 = param_1;

    while (true) {
        if (*local_20 == 0) break;

        local_10 = (long)(int)(uint)*local_20
                   + local_10 * 0x21;

        local_20 = local_20 + 1;
    }

    return local_10;
}

I discovered that this was a variation of the DJB2 hashing algorithm.
The algorithm starts with:
5381

Because:
0x1505 = 5381

It multiplies the current hash by 33 and adds the value of the next character.
The mathematical formula is:

hf = 33hi + ci

Where:

    hi is the current hash.
    hf is the final hash.
    ci is the ASCII value of the current character.
    33 is the multiplication factor.

The process continues until the program encounters a null terminator.
This function revealed something important. The program stores a hidden secret in an array called obf_bytes.

However, the bytes are obfuscated using XOR.
Every byte is XORed with:

0xAA

The operation is:

[
decoded = obfuscated ⊕ 0xAA 
## lets understand this formula , first XOR means Exclusive OR ,its a logical operation that compares two bits .
The symbol is:
⊕ (\oplus , unicode: U + 2295) 

Its rules are very simple:
First bit	Second bit	Result
0	0 -	0
0	1	- 1
1	0	- 1
1	1	- 0
The rule to remember:
- Same bits → 0
- Different bits → 1
## What does 0xAA mean?
Remember that computers work with binary, but programmers often represent binary values using hexadecimal.

0x means the number is written in hexadecimal.
Let's convert:
0xAA

Each hexadecimal digit represents four bits:
- A = 1010
- A = 1010
Therefore:
0xAA=10101010

]

XOR is reversible. Applying XOR with the same value again recovers the original byte.

For example:

C3 XOR AA = 69
And hexadecimal 69 represents the character i.

# 7. Extracting obf_bytes

I returned to Ghidra and searched for obf_bytes in the Symbol Tree.
I located it in the .rodata section.
The complete array was:

C3 FF C8 C2 92 9B 8B C0 80 C2 C4 8B 00

The last byte, 00, is the null terminator.
The 12 bytes before it represent the obfuscated secret.

# 8. Decoding the Hidden Secret

I applied XOR with 0xAA to each byte.
Obfuscated byte	Decoded byte	Character

C3	69	i
FF	55	U
C8	62	b
C2	68	h
92	38	8
9B	31	1
8B	21	!
C0	6A	j
80	2A	*
C2	68	h
C4	6E	n
8B	21	!

The recovered secret was:
iUbh81!j*hn!

This was the hidden string constructed by make_secret().

# 9. Calculating the Hash with Python
Now that I had recovered the secret, I needed to calculate its DJB2 hash.

I wrote a small Python script: 

obfuscated = [
    0xC3, 0xFF, 0xC8, 0xC2,
    0x92, 0x9B, 0x8B, 0xC0,
    0x80, 0xC2, 0xC4, 0x8B
]

# Decode the hidden secret using XOR
secret = bytes(b ^ 0xAA for b in obfuscated)

# Initialize DJB2
h = 5381

# Calculate the hash
for c in secret:
    h = (h * 33 + c) & 0xFFFFFFFFFFFFFFFF

print("Secret:", secret.decode())
print("Hash:", h)
print("Hex:", hex(h)) 



Running the script:
python3 solve.py

Produced:
Secret: iUbh81!j*hn!
Hash: 15237662580160011234
Hex: 0xd3770d6251b31be2
The 64-bit mask ensures that the calculation follows the unsigned 64-bit arithmetic behavior of the target.

# 10. Understanding the Authentication Process
Looking back at main(), I found this important section:

local_f8 = make_secret(local_e5);

if (local_f8 == local_100) {
    local_f0 = fopen("flag.txt", "r");
}

This tells us that the program:

1. Calls make_secret() to reconstruct the hidden secret.
2. Calculates its hash.
3. Compares the result with the numerical value entered by the user.
4. Opens flag.txt if both values match.
   
One interesting detail is that the password entered during registration is not what determines the authentication hash. The program generates its authentication secret separately from obf_bytes.

The decompiler also initially displayed make_secret() as returning void, even though main() uses its result. This is why checking the assembly and return-value behavior is important when reverse engineering.

# 11. Getting the Flag

I connected to the remote service:

nc chatelaine.cylabacademy.net 23146

I entered the recovered secret as the registration password:

Please set a password for your account:
iUbh81!j*hn!
Then entered its length:
12
Finally, when the program requested the authentication hash, I entered:
15237662580160011234
Authentication succeeded!

The server returned:
academy{d0nt_trust_us3rs}

As the final flag

# Final takeaway

A program can hide important information through obfuscation, but understanding its operations can reveal how that information is reconstructed.

Instead of guessing the authentication value, I analyzed the binary, discovered its algorithm, recovered the hidden secret, and calculated the expected hash.
