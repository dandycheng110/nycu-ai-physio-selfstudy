// ad8232_read.ino — AD8232 心電模組讀取（課堂版，教學用途、非醫療診斷）
//
// 功能：以約 250 Hz 讀 A0 的類比 ECG 值（0–1023），每行印一個整數到序列埠。
// 電極貼片脫落（leads-off）時改印 "!"，讓電腦端知道要提醒重新貼好。
// 對接：week3/ex06_realtime_replay.py 的 stream_from_serial()。
// 接線見同資料夾「接線指南.md」。

const int PIN_ECG = A0;    // AD8232 OUTPUT → A0
const int PIN_LO_PLUS = 10;   // LO+ → D10（右臂電極脫落偵測）
const int PIN_LO_MINUS = 11;  // LO- → D11（左臂電極脫落偵測）

void setup() {
  Serial.begin(115200);            // 波特率要跟 Python 端一致
  pinMode(PIN_LO_PLUS, INPUT);
  pinMode(PIN_LO_MINUS, INPUT);
}

void loop() {
  if (digitalRead(PIN_LO_PLUS) == HIGH || digitalRead(PIN_LO_MINUS) == HIGH) {
    Serial.println("!");           // 任一電極脫落 → 印警告，資料不可信
  } else {
    Serial.println(analogRead(PIN_ECG));  // 正常：印 0–1023 的原始讀值
  }
  delayMicroseconds(3600);         // 讀取+傳輸本身耗時，補 3.6 ms 湊約 250 Hz
}
