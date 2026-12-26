# JITFP — picoCTF 2026

**Category:** Reverse Engineering  
**Difficulty:** Hard  
**Platform:** picoCTF 2026  
**Target:** Linux ELF 64-bit executable

---

## 1. Challenge Description

The challenge provides a password checker called `ad7e550b`.

The description explains that the program only functions correctly on the host where it was originally found.
The objective is to understand how the password checker works and recover its expected 33-character password.
The interesting part is that the program uses dynamically populated function pointers. These pointers are modified while the program is running by an external mechanism.

This makes the challenge a combination of:

- Static reverse engineering
- Dynamic analysis
- ELF internals
- Function pointers
- ASLR and PIE
- Linux process memory
- Side-channel analysis

## 2. Initial Access

The challenge provides SSH access to a remote Linux machine.

Connect using:

```bash
ssh -p 29802 ctf-player@xebec.cylabacademy.net
```

After connecting, inspect the available files:

```bash
ls -lah
```

The target executable is:

```text
ad7e550b
```

Identify the binary:

```bash
file ad7e550b
```

Output:

```text
ELF 64-bit LSB pie executable, x86-64,
dynamically linked,
interpreter /lib/ld-musl-x86_64.so.1,
stripped
```

### Important observations

- ELF: Linux executable format.
- 64-bit: Uses a 64-bit architecture.
- PIE: The executable can be loaded at randomized addresses.
- x86-64: Uses the x86-64 instruction architecture.
- Dynamically linked: Depends on external libraries.
- Stripped: Most debugging symbols have been removed.

## 3. Static Analysis with Ghidra

The binary was imported into Ghidra for analysis.
Because the executable is stripped, the actual main function does not have its original name.
Under the Functions section, the entry function contains:

```c
__libc_start_main(FUN_00101982, ...);
```

This identifies:

```c
FUN_00101982
```

as the actual main function.

### 3.1 Understanding the Main Function

The most important part of the decompiled code is:

```c
for (local_c = 0; local_c < 0x21; local_c++) {

    sleep(1);

    iVar1 = (**(code **)(
        &DAT_00104120 +
        (long)*(int *)(&DAT_00104020 + (long)local_c * 4) * 8
    ))(
        (int)*(char *)((long)local_c + param_2[1])
    );

    if (iVar1 == 0) {
        FUN_00101932(0x21 - local_c);
        puts("Incorrect");
        return 1;
    }

    putchar('*');
}
```

### 3.2 What does this code do?

The program performs 33 character checks.

The hexadecimal value:

```text
0x21 = 33
```

During every iteration:

1. The program waits one second.
2. It reads a character from the supplied password.
3. It consults an initialized integer array.
4. The integer determines which function-pointer slot is selected.
5. The selected function is called with the password character.
6. The result determines whether execution continues.

The important discovery is that the program does not call each comparison routine directly.

Instead, it calls through a function pointer stored in a global array.

## 4. Discovering the Two Global Arrays

Two important global addresses were identified.

```text
DAT_00104020
DAT_00104120
```

### 4.1 Initialized Integer Array

The first array is located at:

```text
0x104020 (Ghidra address)
0x4020   (ELF virtual address)
```

It contains 33 integers.

To inspect the initialized data:

```bash
objdump -s -j .data ./ad7e550b
```

The recovered array is:

```python
int_table = [
    30,22,11,32,25,4,9,7,19,23,5,
    26,18,27,16,1,8,15,2,14,3,13,
    24,21,12,17,6,10,29,28,20,31,0
]
```

The values represent the order in which the program selects function-pointer slots.
The order is deliberately scrambled rather than sequential.

### 4.2 Function-Pointer Array

The second array starts at:

```text
0x104120 (Ghidra address)
0x4120   (ELF virtual address)
```

Unlike the first array, this one is not initialized by the program.
Its entries are populated and periodically rewritten by an external runtime mechanism.
Each entry is a 64-bit function pointer, occupying 8 bytes.

There are 33 entries:

```text
33 × 8 = 264 bytes
```

In hexadecimal:

```text
264 = 0x108
```

## 5. ELF Section Analysis

To inspect the executable sections:

```bash
readelf -S ./ad7e550b
```

Important sections:

### .data

Contains initialized global and static variables.
The integer permutation was found here.

### .bss

Contains uninitialized or zero-initialized global and static variables.

The relevant output was:

```text
[22] .bss NOBITS
Address: 00000000000040c0
Size:    0000000000000168
```

The `.bss` section occupies:

```text
0x40c0 - 0x4228
```

The function-pointer array starts at:

```text
0x4120
```

Therefore, the array is located inside `.bss`.

Its size is:

```text
0x4228 - 0x4120 = 0x108 bytes
```

This confirms the 33 function-pointer slots.

## 6. Understanding the External Runtime Mechanism

The main function contains:

```c
prctl(0x59616d61, 0xffffffffffffffff, 0, 0, 0);
```

The option:

```text
0x59616d61
```

corresponds to:

```c
PR_SET_PTRACER
```

This is a Linux process-control option associated with allowing another process to establish a permitted ptrace relationship.
The challenge hints indicate that another process interacts with the password checker's memory and modifies its function-pointer slots.
This explains why the binary behaves differently outside its original environment.

Importantly, `PR_SET_PTRACER` establishes tracing permission; it does not itself populate the function-pointer array.

## 7. Understanding PIE and ASLR

The binary is a PIE executable.
This means its runtime memory address can change between executions.
A function's address inside the ELF is therefore not necessarily its actual runtime address.

To recover its original offset:

```text
Function offset = Runtime address - Load base
```

For example, if a function has an ELF offset of:

```text
0x11d5
```

Its runtime address will be:

```text
Load base + 0x11d5
```

The Python analysis uses this calculation to normalize function addresses.

## 8. Identifying the Comparison Functions

The binary contains individual comparison routines.
Each routine checks its argument against a literal character.
The analysis uses a mapping between function offsets and characters.

For example:

```python
checker_offsets = {
    0x11d5: 'a',
    0x11f2: 'b',
    0x120f: 'c',
    0x122c: 'd',
}
```

The complete mapping covers lowercase letters, uppercase letters, digits and selected symbols.
Once a function's normalized offset is identified, its corresponding character can be determined.

## 9. Dynamic Analysis and Side-Channel Technique

The challenge cannot be fully understood through static analysis alone.
The hints describe a runtime mechanism that changes the function-pointer slots on a schedule.
The intended investigation involves observing the running process and understanding how its memory changes.

Relevant Linux interfaces include:

```text
/proc/PID/maps
/proc/PID/mem
```

The `maps` interface describes the process's memory mappings.

The `mem` interface provides access to process memory subject to Linux permissions.

The Python approach uses these concepts to investigate the runtime function-pointer state.

### Why timing matters

The checker waits approximately one second before each character comparison.

The external mechanism also changes the function-pointer slots over time.
Consequently, a measurement taken at the wrong moment can correspond to a different function than expected.
This is a timing-sensitive side-channel problem.

## 10. Python Automation

Python is useful for automating the analysis.

### Full Python Script

The complete experimental extraction script is available here:
[solve.py](./solve.py)

The main libraries involved are:

```python
import os
import struct
import subprocess
import time
from collections import Counter
```

Their purposes:

| Library | Purpose |
|---|---|
| os | Interact with Linux files and process interfaces |
| struct | Interpret binary data |
| subprocess | Launch external programs |
| time | Handle timing |
| Counter | Count observations |

The intended analysis workflow is:

1. Start the password checker.
2. Identify its process ID.
3. Determine its memory mappings.
4. Account for the randomized load base.
5. Interpret function-pointer values.
6. Map recognized function offsets to characters.
7. Reconstruct the expected password.

**Note:** The extraction script has not yet been successfully verified in this write-up. The remote environment also presented a read-only filesystem restriction, which prevented saving a Python script normally. A successful extraction and final flag still need to be documented.

## 11. Important Lessons Learned

This challenge demonstrates several important reverse-engineering concepts:

- How to identify the real main function in a stripped executable.
- How to understand indirect function calls.
- How function pointers work.
- How to decode little-endian integer arrays.
- How to inspect ELF sections.
- How to distinguish `.data` from `.bss`.
- How PIE and ASLR affect runtime addresses.
- How Linux exposes process information through `/proc`.
- How ptrace permissions work.
- Why dynamic analysis is sometimes necessary.
- How timing can affect the interpretation of runtime observations.

## 12. Tools Used

- Ghidra
- Linux terminal
- readelf
- objdump
- Python 3
- SSH
- ELF analysis tools

## 13. Conclusion

JITFP is an advanced reverse-engineering challenge because the password-checking logic depends on dynamically changing function pointers.
Static analysis revealed the main function, the initialized permutation and the location of the function-pointer array.

ELF analysis confirmed the memory layout, while Linux process internals and ASLR explained why runtime analysis is necessary.
The main lesson is that understanding a binary requires more than reading its decompiled code. Sometimes, the most important information only becomes visible while the program is running.

**Final flag:** Pending runtime extraction and verification.
**My flag:** academy{pr0cf5_d36ugg3r_dcad015d}
