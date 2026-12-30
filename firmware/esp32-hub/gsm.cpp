// GSM modem (SIM800 / SIM7600 / A7670: plain AT commands in text mode) and signed SMS commands.
// The modem runs in its own task, so a slow modem never stalls the hub; SMS in and out pass
// through two queues. SMS text is ASCII (GSM 7-bit): alarm texts are short English codes.
//
// Signed SMS (contract: docs/fa/platform/todo-smart-home.md section 3):
//   HUB <counter> <item> [<item> ...] <sig>
//   item:  <alias>.<tag>=<value>   (m1.relay_1=1)   |   s.<scene_id>   |   ack
//   sig:   first 8 bytes, hex, of HMAC-SHA256(smsKey, "<hubId> <counter> <items...>")
// The counter must grow with every message (a replay does nothing). The sender must also be a
// contact with "commands" on. A stranger gets no answer.

#include <HardwareSerial.h>
#include <Preferences.h>
#include <Client.h>
#include <deque>
#include "core.h"

static HardwareSerial modem(2);
static SemaphoreHandle_t mtx;
struct Sms { String number, text; };
static std::deque<Sms> outbox, inbox;
static volatile bool up = false;
static volatile bool sockHeld = false;                   // a TCP session owns the UART
static bool pdp = false;                                 // packet data is up (4G backup)
static volatile int csq = -1;
static volatile int vbatMv = 0;
static String oper;
static bool started = false;

// ---------------------------------------------------------------- AT helpers (task only) -------
static String atRead(uint32_t timeoutMs, const char *a, const char *b = nullptr) {
  String s;
  uint32_t t0 = millis();
  while (millis() - t0 < timeoutMs) {
    while (modem.available()) s += (char)modem.read();
    if ((a && s.indexOf(a) >= 0) || (b && s.indexOf(b) >= 0)) break;
    delay(5);
  }
  return s;
}

static String at(const String &cmd, uint32_t timeoutMs = 2000) {
  while (modem.available()) modem.read();               // drop old unsolicited lines
  modem.print(cmd);
  modem.print("\r");
  return atRead(timeoutMs, "OK", "ERROR");
}

// No answer: wake the modem. SIM800L has no power key, so pulse its RST pin (active LOW);
// boards with a power key get the key pulse instead.
static void pulsePower() {
  if (PIN_GSM_PWRKEY >= 0) {
    pinMode(PIN_GSM_PWRKEY, OUTPUT);
    digitalWrite(PIN_GSM_PWRKEY, HIGH);                 // transistor to GND: HIGH = key pressed
    vTaskDelay(1200 / portTICK_PERIOD_MS);
    digitalWrite(PIN_GSM_PWRKEY, LOW);
  } else if (PIN_GSM_RST >= 0) {
    pinMode(PIN_GSM_RST, OUTPUT);
    digitalWrite(PIN_GSM_RST, LOW);
    vTaskDelay(200 / portTICK_PERIOD_MS);
    digitalWrite(PIN_GSM_RST, HIGH);
  } else {
    return;
  }
  vTaskDelay(4000 / portTICK_PERIOD_MS);
}

static bool initModem() {
  for (int i = 0; i < 3; i++) {
    if (at("AT", 800).indexOf("OK") >= 0) break;
    if (i == 1) pulsePower();                           // no answer: press the power key
    if (i == 2) return false;
  }
  at("ATE0");
  at("AT+CFUN=1");
  at("AT+CMEE=1");
  String pin = at("AT+CPIN?", 3000);
  if (pin.indexOf("SIM PIN") >= 0 && S.simPin.length()) at("AT+CPIN=\"" + S.simPin + "\"", 5000);
  at("AT+CMGF=1");
  at("AT+CSCS=\"GSM\"");
  at("AT+CNMI=2,1,0,0,0");                              // new SMS: store and tell (+CMTI)
  at("AT+CPMS=\"SM\",\"SM\",\"SM\"");
  at("AT+CMGD=1,4");                                    // empty the SIM: old messages fill it up
  return true;
}

static void dataAttach() {
  if (!S.apn.length()) return;
  if (S.gsmModem == 2) {                                 // Quectel EC200U
    at("AT+QICSGP=1,1,\"" + S.apn + "\",\"\",\"\",1", 3000);
    String r = at("AT+QIACT=1", 150000);
    pdp = r.indexOf("OK") >= 0 || at("AT+QIACT?", 5000).indexOf("+QIACT:") >= 0;
    return;
  }
  if (S.gsmModem == 1) {                                 // Quectel MC60
    at("AT+QIFGCNT=0");
    at("AT+QICSGP=1,\"" + S.apn + "\"", 3000);
    at("AT+QIREGAPP", 5000);
    pdp = at("AT+QIACT", 150000).indexOf("OK") >= 0;
    return;
  }
  at("AT+CGATT=1", 10000);                               // SIM800L, the default
  at("AT+CGDCONT=1,\"IP\",\"" + S.apn + "\"", 3000);
  at("AT+CSTT=\"" + S.apn + "\",\"\",\"\"", 3000);
  at("AT+CIICR", 15000);
  String addr = at("AT+CIFSR", 3000);
  pdp = addr.indexOf('.') >= 0;
  if (pdp) at("AT+CIPHEAD=1");
}

static void dataDetach() {
  if (S.gsmModem == 0) at("AT+CIPSHUT", 5000);
  else at("AT+QIDEACT=1", 40000);
  pdp = false;
}

const char *gsmModemName() {
  if (S.gsmModem == 1) return "mc60";
  if (S.gsmModem == 2) return "ec200u";
  return "sim800l";
}

static void pollStatus() {
  String r = at("AT+CSQ");
  int p = r.indexOf("+CSQ:");
  if (p >= 0) csq = r.substring(p + 5).toInt();
  String reg = at("AT+CREG?");
  p = reg.indexOf("+CREG:");
  int comma = reg.indexOf(',', p);
  int stat = comma > 0 ? reg.substring(comma + 1).toInt() : 0;
  up = (stat == 1 || stat == 5) && csq > 0 && csq < 99;
  if (!up && S.gsmModem == 2) {                         // LTE registration
    String ereg = at("AT+CEREG?");
    int ep = ereg.indexOf("+CEREG:");
    int ecomma = ereg.indexOf(',', ep);
    int estat = ecomma > 0 ? ereg.substring(ecomma + 1).toInt() : 0;
    up = (estat == 1 || estat == 5) && csq > 0 && csq < 99;
  }
  String cbc = at("AT+CBC");                            // +CBC: 0,<percent>,<mV>
  int cp = cbc.indexOf("+CBC:");
  if (cp >= 0) {
    int last = cbc.indexOf(',', cbc.indexOf(',', cp) + 1);
    if (last > 0) vbatMv = cbc.substring(last + 1).toInt();
  }
  String op = at("AT+COPS?");
  int q1 = op.indexOf('"'), q2 = op.indexOf('"', q1 + 1);
  if (q1 >= 0 && q2 > q1) oper = op.substring(q1 + 1, q2);
  if (sockHeld) return;                                 // the backup socket is using the UART
  // No TLS on this modem. A public broker is never given a data session.
  bool gsmCloud = S.gsmData && !S.cloudTls && hostIsPrivate(S.cloudHost.c_str());
  if (gsmCloud && up && !anyLink()) {
    if (!pdp) dataAttach();
  } else if (pdp) {
    dataDetach();
  }
}

static void readUnread() {
  String r = at("AT+CMGL=\"REC UNREAD\"", 6000);
  int pos = 0;
  while ((pos = r.indexOf("+CMGL:", pos)) >= 0) {
    int eol = r.indexOf('\n', pos);
    if (eol < 0) break;
    String head = r.substring(pos, eol);
    int idx = head.substring(6).toInt();
    int q[4], k = 0, from = 0;                          // the sender is the 3rd quoted field
    while (k < 4 && (from = head.indexOf('"', from)) >= 0) { q[k++] = from++; }
    String number = k >= 4 ? head.substring(q[2] + 1, q[3]) : "";
    int next = r.indexOf("+CMGL:", eol);
    String body = r.substring(eol + 1, next < 0 ? r.length() : next);
    body.replace("\r", "");
    body.replace("OK", "");
    body.trim();
    xSemaphoreTakeRecursive(mtx, portMAX_DELAY);
    if (inbox.size() < 8) inbox.push_back({number, body});
    xSemaphoreGiveRecursive(mtx);
    at("AT+CMGD=" + String(idx));
    pos = eol;
  }
}

static bool isAscii(const String &s) {
  for (size_t i = 0; i < s.length(); i++) if ((uint8_t)s[i] >= 0x80) return false;
  return true;
}

// UTF-8 text -> UTF-16BE as hex (what the modem wants in UCS2 mode), at most `maxUnits` units.
static String utf16Hex(const String &s, size_t maxUnits) {
  String out;
  size_t units = 0;
  for (size_t i = 0; i < s.length() && units < maxUnits;) {
    uint8_t c = s[i];
    uint32_t cp;
    int n;
    if (c < 0x80) { cp = c; n = 1; }
    else if ((c & 0xE0) == 0xC0) { cp = c & 0x1F; n = 2; }
    else if ((c & 0xF0) == 0xE0) { cp = c & 0x0F; n = 3; }
    else { cp = '?'; n = (c & 0xF8) == 0xF0 ? 4 : 1; }  // outside the BMP: shown as ?
    for (int k = 1; k < n && cp != '?'; k++) cp = (cp << 6) | ((uint8_t)s[i + k] & 0x3F);
    i += n;
    char b[5];
    snprintf(b, sizeof b, "%04X", (unsigned)(cp & 0xFFFF));
    out += b;
    units++;
  }
  return out;
}

static bool sendOne(const Sms &m) {
  bool ucs2 = !isAscii(m.text);
  String number = m.number, body = m.text;
  if (ucs2) {                                           // Persian: UCS2 text mode, 70 characters
    at("AT+CSCS=\"UCS2\"");
    at("AT+CSMP=17,167,0,8");
    number = utf16Hex(m.number, 24);
    body = utf16Hex(m.text, SMS_UCS2_CHARS);
  } else {
    body = body.substring(0, 160);
  }
  modem.print("AT+CMGS=\"" + number + "\"\r");
  bool ok = false;
  if (atRead(5000, ">").indexOf('>') >= 0) {
    modem.print(body);
    modem.write(26);                                    // Ctrl-Z ends the message
    ok = atRead(40000, "+CMGS", "ERROR").indexOf("+CMGS") >= 0;
  } else {
    modem.write(27);
  }
  if (ucs2) {
    at("AT+CSCS=\"GSM\"");
    at("AT+CSMP=17,167,0,0");
  }
  return ok;
}

static void gsmTask(void *) {
  uint32_t lastStatus = 0, lastPoll = 0;
  bool ready = false;
  for (;;) {
    xSemaphoreTakeRecursive(mtx, portMAX_DELAY);
    if (sockHeld) {                                     // MQTT on the modem: leave the UART alone
      xSemaphoreGiveRecursive(mtx);
      vTaskDelay(20 / portTICK_PERIOD_MS);
      continue;
    }
    if (!ready) {
      ready = initModem();
      if (!ready) {
        up = false;
        xSemaphoreGiveRecursive(mtx);
        vTaskDelay(30000 / portTICK_PERIOD_MS);
        continue;
      }
      pollStatus();
    }
    uint32_t now = millis();
    if (now - lastStatus > 20000) { lastStatus = now; pollStatus(); if (csq < 0) ready = false; }
    if (modem.available()) {                            // a +CMTI line: read at once
      String s = atRead(200, "\n");
      if (s.indexOf("+CMTI") >= 0) lastPoll = 0;
    }
    if (now - lastPoll > 10000 || lastPoll == 0) { lastPoll = now ? now : 1; readUnread(); }
    Sms m;
    bool have = false;
    if (!outbox.empty() && up) { m = outbox.front(); outbox.pop_front(); have = true; }
    if (have) {
      bool ok = sendOne(m);
      xSemaphoreGiveRecursive(mtx);
      if (!ok) hlog(1, "SMS to %s failed", m.number.c_str());
    } else {
      xSemaphoreGiveRecursive(mtx);
    }
    vTaskDelay(100 / portTICK_PERIOD_MS);
  }
}

// ---------------------------------------------------------------- public ----------------------
void gsmBegin() {
  if (!S.gsmEnabled || started) return;
  mtx = xSemaphoreCreateRecursiveMutex();
  modem.setRxBufferSize(1024);
  modem.begin(GSM_BAUD, SERIAL_8N1, PIN_GSM_RX, PIN_GSM_TX);
  xTaskCreatePinnedToCore(gsmTask, "gsm", 6144, nullptr, 1, nullptr, 0);
  started = true;
}

bool gsmUp() { return started && up; }
bool gsmDataUp() { return started && pdp; }

// Plain TCP on the modem (SIM800 CIP). SMS pauses while this socket is open. TLS is not
// carried here: a hub that speaks TLS to the server stays on LAN / Wi-Fi.
class GsmClient : public Client {
  bool live = false;
  String rx, raw;
  void pull() {
    while (modem.available()) raw += (char)modem.read();
    if (raw.indexOf("CLOSED") >= 0) live = false;
    for (;;) {
      int ipd = raw.indexOf("+IPD,");
      if (ipd < 0) {
        if (raw.length() > 64) raw = raw.substring(raw.length() - 32);
        return;
      }
      if (ipd > 0) raw = raw.substring(ipd);
      int colon = raw.indexOf(':');
      if (colon < 0 || colon > 16) return;
      int len = raw.substring(5, colon).toInt();
      if ((int)raw.length() < colon + 1 + len) return;
      rx += raw.substring(colon + 1, colon + 1 + len);
      raw = raw.substring(colon + 1 + len);
    }
  }
 public:
  int connect(IPAddress ip, uint16_t port) override { return connect(ip, port, 15000); }
  int connect(const char *host, uint16_t port) override { return connect(host, port, 15000); }
  int connect(IPAddress ip, uint16_t port, int32_t timeout) {
    return connect(ip.toString().c_str(), port, timeout);
  }
  int connect(const char *host, uint16_t port, int32_t timeout) {
    if (!pdp || !host || !*host) return 0;
    xSemaphoreTakeRecursive(mtx, portMAX_DELAY);
    sockHeld = true;
    at("AT+CIPCLOSE", 3000);
    modem.print(String("AT+CIPSTART=\"TCP\",\"") + host + "\"," + String(port) + "\r");
    String r = atRead(timeout > 0 ? (uint32_t)timeout : 15000, "CONNECT", "ERROR");
    live = r.indexOf("CONNECT FAIL") < 0 && r.indexOf("CONNECT") >= 0;
    if (!live) sockHeld = false;
    rx = "";
    raw = "";
    xSemaphoreGiveRecursive(mtx);
    return live ? 1 : 0;
  }
  size_t write(uint8_t b) override { return write(&b, 1); }
  size_t write(const uint8_t *buf, size_t size) override {
    if (!live || !size) return 0;
    xSemaphoreTakeRecursive(mtx, portMAX_DELAY);
    modem.print("AT+CIPSEND=" + String((unsigned)size) + "\r");
    String prompt = atRead(5000, ">");
    size_t n = 0;
    if (prompt.indexOf('>') >= 0) {
      n = modem.write(buf, size);
      if (atRead(10000, "SEND OK", "ERROR").indexOf("SEND OK") < 0) n = 0;
    }
    xSemaphoreGiveRecursive(mtx);
    return n;
  }
  int available() override {
    if (xSemaphoreTakeRecursive(mtx, pdMS_TO_TICKS(20)) != pdTRUE) return rx.length();
    pull();
    int n = rx.length();
    xSemaphoreGiveRecursive(mtx);
    return n;
  }
  int read() override {
    if (!available()) return -1;
    if (xSemaphoreTakeRecursive(mtx, pdMS_TO_TICKS(20)) != pdTRUE) return -1;
    char c = rx[0];
    rx.remove(0, 1);
    xSemaphoreGiveRecursive(mtx);
    return (uint8_t)c;
  }
  int read(uint8_t *buf, size_t size) override {
    int n = 0;
    while ((size_t)n < size) {
      int c = read();
      if (c < 0) break;
      buf[n++] = (uint8_t)c;
    }
    return n;
  }
  int peek() override {
    if (!available()) return -1;
    return (uint8_t)rx[0];
  }
  void flush() override {}
  void stop() override {
    xSemaphoreTakeRecursive(mtx, portMAX_DELAY);
    at("AT+CIPCLOSE", 3000);
    live = false;
    sockHeld = false;
    rx = "";
    raw = "";
    xSemaphoreGiveRecursive(mtx);
  }
  uint8_t connected() override { return live; }
  operator bool() override { return live; }
};

static GsmClient gsmLink;
Client &gsmNet() { return gsmLink; }
int gsmVbatMv() { return vbatMv; }
int gsmSignal() { return csq; }
String gsmOperator() { return oper; }

void smsSend(const String &to, const String &text) {
  if (!started || !to.length()) return;
  xSemaphoreTakeRecursive(mtx, portMAX_DELAY);
  if (outbox.size() < 10) outbox.push_back({to, text});
  xSemaphoreGiveRecursive(mtx);
}

static uint32_t alarmWindowStart = 0;
static int alarmCount = 0;
static String lastAlarmText;
static uint32_t lastAlarmAt = 0;

void smsAlarm(const String &text) {
  if (!started || !S.smsEnabled) return;
  uint32_t now = millis();
  if (now - alarmWindowStart > 3600000UL || !alarmWindowStart) { alarmWindowStart = now ? now : 1; alarmCount = 0; }
  if (alarmCount >= SMS_ALARM_PER_HOUR) return;
  if (text == lastAlarmText && now - lastAlarmAt < 600000UL) return;   // same text: once per 10 min
  lastAlarmText = text;
  lastAlarmAt = now;
  alarmCount++;
  String who = S.hubId.length() ? S.hubId.substring(0, 8) : String("HUB");   // short, never cut inside a character
  for (auto &c : S.contacts) if (c.alarms) smsSend(c.number, who + ": " + text);
}

// ---------------------------------------------------------------- signed commands --------------
static String last9(const String &n) { return n.length() > 9 ? n.substring(n.length() - 9) : n; }

static String hex8(const uint8_t *mac) {
  char b[17];
  for (int i = 0; i < 8; i++) snprintf(b + i * 2, 3, "%02x", mac[i]);
  return String(b);
}

bool smsCommand(const String &from, const String &text, String &reply) {
  reply = "";
  static uint32_t recent[SMS_PER_10MIN];
  static uint8_t recentN = 0;
  bool allowed = false;
  for (auto &c : S.contacts) if (c.commands && last9(c.number) == last9(from)) allowed = true;
  if (!allowed || !S.smsEnabled || !S.smsKey.length()) return false;
  String t = text;
  t.trim();
  std::vector<String> w;
  for (int i = 0; i < (int)t.length();) {               // split on spaces
    int j = t.indexOf(' ', i);
    if (j < 0) j = t.length();
    if (j > i) w.push_back(t.substring(i, j));
    i = j + 1;
  }
  if (w.size() < 4 || !w[0].equalsIgnoreCase("HUB")) return false;
  uint32_t now = millis();
  recentN = min<uint8_t>(recentN, SMS_PER_10MIN);       // at most 5 commands in 10 minutes
  uint8_t live = 0;
  for (uint8_t i = 0; i < recentN; i++) if (now - recent[i] < 600000UL) recent[live++] = recent[i];
  recentN = live;
  if (recentN >= SMS_PER_10MIN) return false;
  uint32_t counter = (uint32_t)w[1].toInt();
  String signedText = S.hubId + " " + w[1];
  for (size_t i = 2; i + 1 < w.size(); i++) signedText += " " + w[i];
  uint8_t key[64], mac[32];
  size_t kl = b64urlDecode(S.smsKey, key, sizeof key);
  if (!kl) return false;
  hmacSha256(key, kl, (const uint8_t *)signedText.c_str(), signedText.length(), mac);
  Preferences p;
  p.begin("hub", false);
  uint32_t last = p.getUInt("smsctr", 0);
  bool ok = sameText(hex8(mac), w.back()) && counter > last;
  if (!ok) { p.end(); return false; }                   // wrong signature or a replay: silence
  p.putUInt("smsctr", counter);
  p.end();
  recent[recentN++] = now;
  int done = 0, total = 0;
  for (size_t i = 2; i + 1 < w.size(); i++) {
    total++;
    String item = w[i], err, target, value = "true";
    int eq = item.indexOf('=');
    String key2 = eq < 0 ? item : item.substring(0, eq);
    if (eq >= 0) value = item.substring(eq + 1);
    if (value == "1" || value == "on") value = "true";
    else if (value == "0" || value == "off") value = "false";
    if (key2 == "ack") target = "hub:ack";
    else if (key2.startsWith("s.")) target = "scene:" + key2.substring(2);
    else { int dot = key2.indexOf('.'); if (dot < 0) continue; target = key2.substring(0, dot) + ":" + key2.substring(dot + 1); }
    if (execTarget(target, value, "sms", err)) done++;
  }
  reply = "OK " + String(done) + "/" + String(total);
  return true;
}

void gsmLoop() {
  if (!started) return;
  Sms m;
  bool have = false;
  xSemaphoreTakeRecursive(mtx, portMAX_DELAY);
  if (!inbox.empty()) { m = inbox.front(); inbox.pop_front(); have = true; }
  xSemaphoreGiveRecursive(mtx);
  if (!have) return;
  String reply;
  if (smsCommand(m.number, m.text, reply) && reply.length()) smsSend(m.number, reply);
}
