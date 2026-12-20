# Pico Bank — Mobile Reverse Engineering

## Challenge Information

- Category: Reverse Engineering
- Difficulty: Medium
- Tools: JADX, Python 3, curl
- Platform: picoMini by CMU-Africa

## Objective

Reverse engineer the Pico Bank Android application,
discover its OTP, communicate with the backend,
and recover the hidden flag.

## 1. APK Analysis

Used JADX to decompile the APK and inspect its
Java source code and Android resources.

## 2. OTP Discovery

Located:

resources/res/values/strings.xml

Discovered the hardcoded OTP:

9673

## 3. Backend Analysis

Inspected OTP.java and identified the
/verify-otp endpoint.

The application sends an HTTP POST request
containing the OTP as JSON.

## 4. Backend Verification

Command:

curl -X POST \
"http://xebec.cylabacademy.net:17887/verify-otp" \
-H "Content-Type: application/json" \
-d '{"otp":"9673"}'

The server confirmed successful verification
and returned the second flag fragment.

## 5. Transaction Analysis

Inspected MainActivity.java and discovered
binary-encoded values inside transaction amounts.

Converted the binary values into ASCII
to recover the first flag fragment.

## 6. Conclusion

The challenge demonstrated:

- Android static analysis
- Hardcoded credential discovery
- HTTP endpoint analysis
- Binary-to-ASCII decoding
- Mobile application security weaknesses
