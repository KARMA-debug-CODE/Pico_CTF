# Pico Bank — Android Mobile Reverse Engineering

## Challenge Information

| Property | Details |
|---|---|
| Challenge | Pico Bank |
| Category | Reverse Engineering |
| Difficulty | Medium |
| Author | Prince Niyonshuti N. |
| Platform | picoMini by CMU-Africa |
| Tools | JADX, Python 3, curl, grep, sed |
| Operating System | Kali Linux |
| APK Analysis | Static Analysis |

---

# 1. Challenge Overview

## Challenge Description

Pico Bank is an Android banking application that claims to provide advanced security for its users.

The challenge presents a mobile application security assessment in which we are required to investigate the application's authentication mechanism, recover leaked credentials, and locate a hidden flag.

The challenge provides the following user profile:

- Name: Alex Johnson
- Email: johnson@picobank.com
- Date of Birth: March 14, 1990
- Last Transaction Amount: $345.67
- Pet Name: tricky
- Favorite Color: Blue

The challenge also mentions that a Pico Bank user's credentials were leaked in an unusual way.

Our objective is to reverse engineer the Android application, understand its authentication implementation, investigate its backend communication, and recover the hidden flag.

## Investigation Strategy

We divided the investigation into two main parts:

1. **Android application analysis:** Inspect the APK, discover the OTP, and investigate transaction data containing hidden information.
2. **Backend analysis:** Understand the application's HTTP communication, reproduce the OTP verification request, and recover the backend flag fragment.

We used JADX as our primary Android reverse-engineering tool.

---

# 2. Understanding Android APK Reverse Engineering

Before beginning the investigation, it is important to understand what an APK contains.

An APK (Android Package Kit) is the installation package used to distribute Android applications.

It is essentially an archive containing different application components.

Important components include:

| Component | Purpose |
|---|---|
| `classes.dex` | Compiled Android application bytecode |
| `AndroidManifest.xml` | Application configuration and component declarations |
| `resources.arsc` | Compiled Android resources |
| `res/` | Application resources such as layouts and strings |
| `assets/` | Additional application files |
| `lib/` | Native libraries, when present |

The original Java or Kotlin source code is not normally included in a distributed APK.

Instead, Android applications contain compiled DEX bytecode.

To understand the application, we need to decompile this bytecode into a more readable representation.

## Why JADX?

JADX is a decompiler that reconstructs Java-like source code from Android DEX files.

It allows us to inspect:

- Application classes and methods.
- Authentication logic.
- Hardcoded strings.
- Android resources.
- API endpoints.
- Data processing operations.

Rather than manually examining Dalvik instructions, we can inspect reconstructed Java-like code.

For this reason, JADX was selected as the primary tool for this challenge.

---

# 3. Setting Up the Environment

The investigation was performed using Kali Linux.

## 3.1 Installing JADX

We installed JADX using:

```bash
sudo apt update
sudo apt install jadx -y
```

After installation, we checked the version:

```bash
jadx --version
```

Output:

```text
1.5.7
```

This confirmed that JADX was installed correctly.

## 3.2 Locating the APK

After obtaining the Pico Bank APK, we located it using:

```bash
find ~/Downloads -type f -iname "*.apk"
```

This command searches the Downloads directory recursively for Android APK files.

## 3.3 Decompiling the APK

We decompiled the application into a directory named `PicoBank`:

```bash
jadx -d ~/PicoBank ~/Downloads/picobank.apk
```

Explanation:

- `jadx`: launches the JADX decompiler.
- `-d`: specifies the output directory.
- `~/PicoBank`: destination directory.
- `picobank.apk`: original Android application.

After decompilation, we obtained the application's reconstructed source code and resources.

The important files included:

```text
PicoBank/
├── resources/
│   └── res/
│       └── values/
│           └── strings.xml
│
└── sources/
    └── com/
        └── example/
            └── picobank/
                ├── MainActivity.java
                ├── OTP.java
                ├── Transaction.java
                └── TransactionAdapter.java
```

These files became the main focus of our investigation.

---

# 4. Discovering the Hardcoded OTP

Our first objective was to investigate the application's authentication mechanism.

We knew that the application required an OTP (One-Time Password).

An OTP is a verification code used to confirm a user's identity during an authentication process.

Instead of manually examining every resource file, we searched for the resource identifier `otp_value`.

Command:

```bash
grep -Rni "otp_value" ~/PicoBank/resources
```

### Understanding the command

- `grep`: searches for text inside files.
- `-R`: recursively searches directories.
- `-n`: displays the matching line number.
- `-i`: performs a case-insensitive search.

### Result

```text
/home/karma/PicoBank/resources/res/values/strings.xml:158:
<string name="otp_value">9673</string>
```

We also found the corresponding resource declaration in `public.xml`:

```xml
<public
    type="string"
    name="otp_value"
    id="0x7f0f009b" />
```

The important discovery was inside `strings.xml`:

```xml
<string name="otp_value">9673</string>
```

This revealed that the application stored the OTP directly inside its resources.

### Recovered OTP

```text
9673
```

## Why Is This a Security Problem?

An Android APK can be extracted and decompiled.

Consequently, storing sensitive authentication values directly inside application resources exposes them to anyone who can inspect the APK.

This is an example of sensitive information exposure through hardcoded application resources.

---

# 5. Investigating OTP.java

Finding the OTP was only the beginning.

We needed to understand how the application processed the submitted code.

Inside the decompiled source directory, we found:

```text
sources/com/example/picobank/OTP.java
```

We inspected the file using:

```bash
sed -n '1,130p' ~/PicoBank/sources/com/example/picobank/OTP.java
```

The `sed` command displays lines 1 through 130.

## 5.1 Understanding the OTP Class

At the beginning of the class, we found:

```java
private EditText otpDigit1;
private EditText otpDigit2;
private EditText otpDigit3;
private EditText otpDigit4;

private RequestQueue requestQueue;

private Button submitOtpButton;
```

These variables represent:

- Four input fields for OTP digits.
- A Volley request queue.
- A button used to submit the OTP.

Volley is an Android networking library that simplifies HTTP communication.

## 5.2 Understanding How the OTP Is Collected

Inside the `onCreate()` method, we found:

```java
this.submitOtpButton.setOnClickListener(
    new View.OnClickListener() {

        @Override
        public void onClick(View v) {

            String otp =
                OTP.this.otpDigit1.getText().toString()
                + OTP.this.otpDigit2.getText().toString()
                + OTP.this.otpDigit3.getText().toString()
                + OTP.this.otpDigit4.getText().toString();

            OTP.this.verifyOtp(otp);
        }
    }
);
```

This code executes when the user presses the OTP submission button.

The application reads the four input fields and concatenates their contents.

For example:

```text
9 + 6 + 7 + 3 = 9673
```

The resulting string is passed to:

```java
verifyOtp(otp);
```

This told us that `verifyOtp()` was responsible for processing the submitted code.

---

# 6. Understanding the OTP Verification Method

The most important method in `OTP.java` was:

```java
private void verifyOtp(String otp)
```

Inside this method, we discovered:

```java
String endpoint = "your server url/verify-otp";
```

The endpoint contained a placeholder instead of a complete URL.

However, the path was visible:

```text
/verify-otp
```

This suggested that the application communicated with a backend endpoint responsible for OTP verification.

## 6.1 Local OTP Validation

We also discovered this code:

```java
if (getResources()
    .getString(R.string.otp_value)
    .equals(otp)) {

    Intent intent = new Intent(
        this,
        MainActivity.class
    );

    startActivity(intent);
    finish();

} else {

    Toast.makeText(
        this,
        "Invalid OTP",
        0
    ).show();
}
```

Let's understand what happens.

First, the application retrieves the stored OTP:

```java
getResources().getString(R.string.otp_value)
```

It then compares that value with the submitted OTP:

```java
.equals(otp)
```

If the values match, the application opens `MainActivity`.

Since we had already recovered the OTP from `strings.xml`, we knew the correct value:

```text
9673
```

### Important Observation

The application performs local OTP validation independently of the backend request.

The local check starts the main activity when the OTP matches, but the method also continues constructing and submitting the network request.

Therefore, local authentication and backend verification are separate operations.

---

# 7. Understanding the Backend Request

Further down in `verifyOtp()`, we discovered:

```java
JSONObject postData = new JSONObject();

try {
    postData.put("otp", otp);

} catch (JSONException e) {

    e.printStackTrace();

}
```

This code creates a JSON object containing the submitted OTP.

The resulting JSON structure is:

```json
{
    "otp": "9673"
}
```

Next, the application creates a Volley request:

```java
JsonObjectRequest jsonObjectRequest =
    new JsonObjectRequest(
        1,
        endpoint,
        postData,
        new Response.Listener<JSONObject>() {

            @Override
            public void onResponse(JSONObject response) {
                // Response handling
            }

        },
        new Response.ErrorListener() {

            @Override
            public void onErrorResponse(VolleyError error) {
                // Error handling
            }

        }
    );
```

### Understanding JsonObjectRequest

The request contains several arguments:

| Argument | Meaning |
|---|---|
| `1` | HTTP POST method in Volley |
| `endpoint` | Backend URL |
| `postData` | JSON request body |
| Response listener | Processes successful responses |
| Error listener | Handles network errors |

Finally, the request is added to the queue:

```java
this.requestQueue.add(jsonObjectRequest);
```

This is how the application communicates with its backend.

---

# 8. Understanding the Backend Response

The response listener contained another important discovery.

We found:

```java
boolean success = response.getBoolean("success");

if (success) {

    String flag = response.getString("flag");

    String hint = response.getString("hint");

    Intent intent2 = new Intent(
        OTP.this,
        MainActivity.class
    );

    intent2.putExtra("flag", flag);

    intent2.putExtra("hint", hint);

    OTP.this.startActivity(intent2);

    OTP.this.finish();

}
```

This code tells us that the backend response is expected to contain:

```json
{
    "success": true,
    "flag": "...",
    "hint": "..."
}
```

Let's understand the important operations.

### Reading the success value

```java
boolean success = response.getBoolean("success");
```

The application reads the `success` field from the JSON response.

### Extracting the flag

```java
String flag = response.getString("flag");
```

This retrieves the value stored under the `flag` key.

### Extracting the hint

```java
String hint = response.getString("hint");
```

This retrieves the additional information returned by the server.

### Passing the information to MainActivity

```java
intent2.putExtra("flag", flag);
intent2.putExtra("hint", hint);
```

The application passes the backend values to `MainActivity` through Android Intent extras.

This was a major discovery.

It indicated that the backend could return one portion of the flag while another portion remained hidden inside the application.

We therefore had two investigation paths:

1. Investigate the backend verification endpoint.
2. Investigate the application's internal data.

---

# 9. Backend Verification and Recovery of the Second Flag Fragment

## 9.1 Identifying the Verification Endpoint

The original Java source contained:

```java
String endpoint = "your server url/verify-otp";
```

Although the hostname was represented by a placeholder, the endpoint path was visible:

```text
/verify-otp
```

We used the active challenge instance hostname:

```text
xebec.cylabacademy.net
```

The successful request used port `17887`.

Therefore, the endpoint was:

```text
http://xebec.cylabacademy.net:17887/verify-otp
```

The port was obtained from the active challenge instance, not from the Java source.

## 9.2 Reproducing the Application Request with curl

We already knew three important details from the source code:

1. The backend expected a POST request.
2. The request body contained JSON.
3. The JSON object contained an `otp` field.

Instead of using the Android interface, we reproduced the application's HTTP request using curl from Kali Linux.

Command:

```bash
curl -X POST \
  "http://xebec.cylabacademy.net:17887/verify-otp" \
  -H "Content-Type: application/json" \
  -d '{"otp":"9673"}'
```

### Understanding Each Option

**`-X POST`**

Specifies that the HTTP request should use the POST method.

**`-H`**

Adds an HTTP request header.

We specified:

```text
Content-Type: application/json
```

This tells the server that the request body contains JSON.

**`-d`**

Provides the data to send to the server.

Our request body was:

```json
{
    "otp": "9673"
}
```

This reproduced the relevant network communication implemented by the Android application.

## 9.3 Server Response

The backend returned:

```json
{
    "success": true,
    "message": "OTP verified successfully",
    "flag": "s3cur3d_m0b1l3_l0g1n_2e890810}",
    "hint": "The other part of the flag is hidden in the app"
}
```

The response contained four important fields.

**success**

```json
"success": true
```

This indicated that the backend accepted the submitted OTP.

**message**

```json
"message": "OTP verified successfully"
```

The server explicitly confirmed successful verification.

**flag**

```json
"flag": "s3cur3d_m0b1l3_l0g1n_2e890810}"
```

This field contained the second portion of the hidden flag.

**hint**

```json
"hint": "The other part of the flag is hidden in the app"
```

This informed us that another portion of the flag was stored inside the Android application.

## 9.4 Recovering the Second Flag Fragment

The second fragment was extracted directly from the `flag` field of the JSON response.

```text
s3cur3d_m0b1l3_l0g1n_2e890810}
```

This was not guessed or manually constructed. It was returned by the backend following successful OTP verification.

At this point, we had recovered one portion of the flag from the backend.

The server's hint directed us back to the Android application's internal data.

---

# 10. Investigating MainActivity.java

We returned to the decompiled source code.

The relevant file was:

```text
sources/com/example/picobank/MainActivity.java
```

We searched for transaction-related information:

```bash
grep -Rni "transaction" ~/PicoBank/sources
```

This revealed that the application maintained a transaction list.

We then inspected the transaction initialization code:

```bash
sed -n '45,85p' ~/PicoBank/sources/com/example/picobank/MainActivity.java
```

Inside the file, we discovered suspicious transaction values.

For example:

```java
this.transactionList.add(
    new Transaction(
        "Grocery Shopping",
        "2023-07-21",
        "$ 1100001",
        false
    )
);
```

Another transaction contained:

```java
this.transactionList.add(
    new Transaction(
        "Electricity Bill",
        "2023-07-20",
        "$ 1100011",
        false
    )
);
```

Additional transactions contained similar values.

For example:

```java
new Transaction(
    "Salary",
    "2023-07-18",
    "$ 1100001",
    true
);
```

At first glance, these values looked like ordinary transaction amounts.

However, they were suspicious because they consisted exclusively of binary digits.

This suggested that the transaction amounts might represent encoded information instead of actual monetary values.

---

# 11. Understanding Binary-to-ASCII Encoding

To understand the hidden data, we need to understand binary representation.

Binary is a base-2 number system that uses only:

- 0
- 1

ASCII is a character encoding standard that assigns numerical values to characters.

For example:

| Character | Decimal ASCII | Binary |
|---|---:|---|
| p | 112 | 1110000 |
| i | 105 | 1101001 |
| c | 99 | 1100011 |
| o | 111 | 1101111 |
| C | 67 | 1000011 |
| T | 84 | 1010100 |
| F | 70 | 1000110 |
| { | 123 | 1111011 |

Consider:

```text
1110000
```

Converting it to decimal gives:

```text
1110000 (binary) = 112 (decimal)
```

ASCII character 112 represents:

```text
p
```

Therefore, a sequence of binary numbers can represent readable text.

We suspected that the transaction amounts contained an ASCII-encoded message.

---

# 12. Extracting and Decoding the Transactions with Python

Instead of manually converting every transaction, we automated the process using Python.

## 12.1 Creating the Script

We created a file:

```bash
nano decode.py
```

The script:

```python
import re

path = "sources/com/example/picobank/MainActivity.java"

with open(path, "r") as f:
    source = f.read()

values = re.findall(r'"\$\s*(\d+)"', source)

decoded = ""

for value in values:
    try:
        decoded += chr(int(value, 2))
    except ValueError:
        print("Invalid value:", value)

print("Transactions:", len(values))
print("Decoded text:", decoded)
```

## 12.2 Understanding the Python Code

### Step 1: Importing regular expressions

```python
import re
```

The `re` module allows us to search text using patterns.

### Step 2: Specifying the source file

```python
path = "sources/com/example/picobank/MainActivity.java"
```

This identifies the Java file containing our transaction data.

### Step 3: Reading the file

```python
with open(path, "r") as f:
    source = f.read()
```

We open the file and read its contents into a string.

### Step 4: Extracting binary values

```python
values = re.findall(r'"\$\s*(\d+)"', source)
```

The regular expression searches for numerical values appearing after the dollar sign in transaction strings.

For example:

```text
"$ 1100001"
```

The extracted value is:

```text
1100001
```

### Step 5: Converting binary into characters

```python
chr(int(value, 2))
```

This performs two operations:

1. `int(value, 2)` interprets the string as a base-2 number and converts it into an integer.
2. `chr()` converts that integer into its corresponding character.

### Step 6: Reconstructing the message

```python
decoded += chr(int(value, 2))
```

Each decoded character is appended to the previous one.

The result is a reconstructed text string.

## 12.3 Decoded Result

Using the transaction values from our APK, we recovered:

```text
academy{1_l13d_4b0ut_b31ng_
```

This was the first portion of the hidden message.

The transaction amounts represented individual characters encoded in binary.

---

# 13. Reconstructing the Flag

At this stage, we had recovered two portions of the hidden information.

### First Portion — Android Application

Recovered by decoding the transaction values:

```text
academy{1_l13d_4b0ut_b31ng_
```

### Second Portion — Backend Server

Recovered from the successful OTP verification response:

```text
s3cur3d_m0b1l3_l0g1n_2e890810}
```

Combining the two portions produced:

```text
academy{1_l13d_4b0ut_b31ng_s3cur3d_m0b1l3_l0g1n_2e890810}
```

The reconstructed value should be verified against the challenge platform's expected flag format before being considered a confirmed submission.

---

# 14. Security Analysis and Lessons Learned

This challenge demonstrated several security weaknesses and reverse-engineering techniques.

## 14.1 Hardcoded OTP

The OTP was stored directly inside an Android resource:

```xml
<string name="otp_value">9673</string>
```

Since APK resources can be extracted and inspected, storing authentication secrets in this manner exposes them to reverse engineering.

## 14.2 Client-Side Authentication

The application performed local OTP validation:

```java
getResources().getString(R.string.otp_value).equals(otp)
```

Client-side validation should not be treated as a trusted security boundary.

Authentication decisions should be enforced by a properly secured backend.

## 14.3 Backend Communication

The application used Volley to send a JSON POST request to its verification endpoint.

By examining the source code, we identified:

- The HTTP method.
- The request structure.
- The endpoint path.
- The expected response fields.

We reproduced the relevant request with curl and inspected the server response.

## 14.4 Information Hidden in Ordinary Application Data

The transaction amounts appeared to represent financial information.

However, their binary representation revealed a hidden message.

This demonstrated why reverse engineers should investigate suspicious application data instead of assuming every field serves only its apparent purpose.

## 14.5 Distributed Flag Storage

The challenge distributed the flag across two different locations:

- The Android application's transaction data.
- The backend verification response.

Recovering the complete flag required investigating both components.

---

# 15. Tools Used

| Tool | Purpose |
|---|---|
| JADX | Decompiling Android APK files |
| grep | Searching source code and resources |
| sed | Inspecting selected source-code lines |
| Python 3 | Automating binary-to-ASCII conversion |
| curl | Communicating with the backend |
| Kali Linux | Investigation environment |

---

# 16. Conclusion

The Pico Bank challenge demonstrated how static Android analysis can expose sensitive information and reveal weaknesses in an application's authentication implementation.

We began by obtaining the APK and decompiling it with JADX.

We then inspected the Android resources and discovered a hardcoded OTP.

By investigating the `OTP.java` class, we understood how the application collected the OTP, validated it locally, and communicated with its backend using a JSON POST request.

We reproduced the backend request using curl and recovered the second portion of the hidden flag.

Finally, we investigated `MainActivity.java`, identified suspicious binary values inside the transaction data, and wrote a Python script to convert those values into ASCII characters.

Combining the recovered information gave us a reconstructed flag.

**The central lesson:** Effective mobile reverse engineering requires understanding application resources, source-code logic, data representation, and communication with external services. Seemingly ordinary application data can contain information that is easy to overlook.

---

**Challenge:** Pico Bank  
**Status:** Investigation completed; final flag format requires platform verification.
