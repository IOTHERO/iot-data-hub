#pragma once
// Interfaces between the parts of the hub firmware. Light on purpose (no ArduinoJson here):
// JSON crosses part boundaries as text, so a part only includes the heavy libraries it uses.

#include <Arduino.h>
#include <vector>
#include <time.h>
#include "config.h"

// ------------------------------------------------------------------ settings --------------------
struct Contact {
  String number;           // +98912...
  String name;
  bool commands = true;    // may send signed SMS commands
  bool alarms = true;      // receives alarm SMS
};

struct Settings {
  String deviceName = PRODUCT_NAME;
  String hubId, hubSecret;                 // the hub's own identity on the server (h/<hubId>/...)
  String fwPub;                            // 64 hex chars: Ed25519 public key. Empty refuses OTA (no unsigned image)
  String adminPass = ADMIN_PASS_DEFAULT;
  String apPass = AP_PASS_DEFAULT;
  uint8_t logLevel = 2;                    // 0 error, 1 warn, 2 info, 3 debug

  // network: netMode 0 = LAN first, 1 = Wi-Fi first, 2 = LAN only, 3 = Wi-Fi only
  uint8_t netMode = 0;
  bool ethDhcp = true;
  String ethIp, ethGw, ethMask = "255.255.255.0", ethDns;
  String wifiSsid, wifiPass, wifiSsid2, wifiPass2;
  String hostname = "titi-hub";
  String ntp = "pool.ntp.org";
  int16_t utcOffsetMin = DEFAULT_UTC_OFFSET_MIN;

  // server (cloud / OPC platform)
  bool cloudEnabled = false;
  String cloudHost;
  uint16_t cloudPort = 1883;
  String cloudPrefix;                      // topic prefix, as on the platform broker
  uint16_t cloudKeepalive = 30;
  uint16_t cloudLostAlarmS = CLOUD_LOST_ALARM_S;
  bool cloudTls = false;                   // TLS to the server (the certificate is always checked)
  String cloudCa;                          // private CA, PEM; empty = the built-in public CAs

  // modules (they connect to this hub as their MQTT server)
  uint16_t brokerPort = BROKER_PORT_DEFAULT;
  uint16_t moduleOfflineS = MODULE_OFFLINE_S_DEFAULT;

  // phone app on the home network
  bool localEnabled = true;
  uint16_t localPort = LOCAL_PORT_DEFAULT;
  String localKey;                         // base64url, 32 bytes; made on first start or sent by the server

  // GSM and SMS. gsmModem: 0 SIM800L (default), 1 MC60, 2 EC200U.
  // An unknown value is stored as 0 and gsmModemFault explains it. The pin map is the SIM800
  // map; MC60 and EC200U are separate AT paths and are not confirmed on a built board.
  bool gsmEnabled = false;
  bool gsmData = false;           // default off. 4G data only when Ethernet and Wi-Fi are both down
  uint8_t gsmModem = 0;
  String gsmModemFault;
  String apn, simPin;
  // RS-485 master. Defaults match config.h (9600 8N1, start address 0).
  uint32_t rtuBaud = 9600;
  uint8_t rtuParity = 0;          // 0 none, 1 even, 2 odd
  uint8_t rtuStop = 1;
  uint16_t rtuBase = 0;
  bool smsEnabled = false;
  String smsLang = "en";                   // alarm SMS text: "en" (7-bit) or "fa" (Persian, UCS2)
  String smsKey;                           // base64url, signs SMS commands
  std::vector<Contact> contacts;
  std::vector<String> holidays;            // extra holidays, Jalali "YYYY/MM/DD" (the fixed ones are built in)
};

extern Settings S;
bool settingsLoad();                                 // NVS; false = first start (defaults kept)
bool settingsSave();
void settingsFactory();                              // erase all (settings, registry, scenes)
String settingsJson(bool withSecrets);               // for the portal and for backup
String settingsApply(const String &json);            // validate + apply a (partial) change; "" = ok, else the bad field
String newKey();                                     // 32 random bytes, base64url
String nvsReadBlob(const char *key);                 // large JSON texts (registry, scenes)
bool nvsWriteBlob(const char *key, const String &value);

// ------------------------------------------------------------------ modules (registry) ----------
struct Value { String tag; double v = 0; };
struct Module {
  String id, secret, name, alias;          // alias: short name used in SMS ("m1")
  String secretHash;                       // SHA-256 hex of the secret (registry from the server,
                                           // which never has the secret itself); "" = use secret
  uint8_t rtu = 0;                         // 1..247: on the RS-485 bus at this Modbus address
                                           // (the hub polls it); 0 = an MQTT module
  bool input = false;                      // DEVICE 8DI: discrete inputs 0..7 as input_1..input_8
                                           // (read-only, registry "kind":"input"). false = DEVICE 8DO relays
  bool online = false;
  uint32_t lastSeenMs = 0;
  String addr, firmware;
  std::vector<Value> values;
  String lastCmdId, lastCmdStatus;         // the newest command and its ack
  bool alarmRaised = false;
};
extern std::vector<Module> modules;
bool registryLoad();
bool registrySave();
String registryJson(bool withSecrets);
String registryApply(const String &json, bool keepLocalRtu = false);   // [{id,secret,name,alias,rtu}]
// keepLocalRtu (registry from the server): RS-485 modules set here stay, the server cannot see them

// RS-485 bus (rs485.cpp): the hub as Modbus RTU master; its modules look like MQTT ones upward
void rtuBegin();
void rtuLoop();
bool rtuSend(Module &m, const String &topic, const String &payload);   // cmd to a bus module
void moduleMessage(const String &id, const char *kind, const String &payload);   // as if published
Module *findModule(const String &idOrAlias);
bool moduleValue(const Module &m, const String &tag, double &out);

// ------------------------------------------------------------------ alarms, log -----------------
struct Alarm { String code, text; time_t at = 0; bool acked = false; bool active = true; };
void alarmRaise(const char *code, const String &text, bool sms = true);
void alarmClear(const char *code);
void alarmAckAll();
bool alarmAny();                             // any active alarm
bool alarmUnacked();                         // any not yet acknowledged
String alarmsJson();
void hlog(uint8_t level, const char *fmt, ...);
String logTail(uint32_t &seq);               // lines newer than seq, newline separated

// ------------------------------------------------------------------ clock ------------------------
void clockBegin();                           // DS3231 on SDA 21, SCL 22, SQW 34, then NTP when a link is up
void clockLoop();
bool clockValid();
time_t nowUtc();
time_t nowLocal();                           // UTC + utcOffsetMin
void clockSet(time_t utc, const char *source);   // sets system time and the RTC
bool rtcPresent();
bool rtcLostPower();
float rtcTempC();
String clockSource();
// Jalali calendar (same algorithm as hub/jalali.py). Weekday 0 = Saturday.
void toJalali(int gy, int gm, int gd, int &jy, int &jm, int &jd);
bool isHoliday(int jy, int jm, int jd);      // fixed holidays + the list in Settings
int gsmVbatMv();                             // SIM800L supply voltage, 0 = unknown
const char *gsmModemName();

// ------------------------------------------------------------------ network ---------------------
void netBegin(bool configMode);
void netLoop();
bool ethUp();
bool wifiUp();
bool apOn();
bool anyLink();
String netAddr();                            // main IP address, "" when none
String netJson();
void netScanStart();                         // Wi-Fi scan in the background
String netScanJson();                        // {"busy":bool,"nets":[{ssid,rssi,open}]}
String moduleScanJson();                     // mDNS _titiswitch._tcp: {found:[{id,kind,name,addr,port}]}

// ------------------------------------------------------------------ broker, server link ---------
void brokerBegin();
void brokerLoop();
bool cloudUp();
void enrollmentOpen(uint16_t seconds);
uint16_t enrollmentLeft();
// target: "<module id or alias>:<tag>"; value is JSON text (true, 1, 25.5); pulse_s 0 = none.
// If that module is offline the command waits and is sent once when it is back. The same
// command_id is not sent twice. A reachable module is still commanded while the server is down.
bool commandModule(const String &target, const String &valueJson, float pulseS, const char *by, String &err);
void cloudPublishHub(const char *kind, const String &payload);   // h/<hubId>/<kind>; queued while the server link is down, then sent once
void cloudEnvelope(const String &moduleId, const char *kind, const String &payload);
String modulesStateJson();                   // [{id,name,alias,online,age_s,addr,fw,values:{}}]
size_t modulesOnline();

// ------------------------------------------------------------------ scenes ------------------------
void scenesBegin();
void scenesLoop();
bool sceneRun(const String &id, const char *by, String &err);
String scenesJson();                         // the stored scenes (JSON array text)
String scenesSummaryJson();                  // [{id,name,enabled,running}]
bool scenesPut(const String &json, String &err);
void sceneNote(const String &id, const char *by);   // log entry for the server (sent when online)
// events for "event" triggers: cloud_lost, cloud_back, module_offline, module_online (device = module id)
void sceneEvent(const char *event, const String &device);

// ------------------------------------------------------------------ local API (phone) -------------
void localBegin();
void localLoop();
bool fwLookup(const String &release, String &fetch);   // GET /fw/<release> on the local port; no separate setting
// shared by the local API and SMS: execute "<target>" with a value (command, "scene:<id>", "hub:ack").
bool execTarget(const String &target, const String &valueJson, const char *by, String &err);

// ------------------------------------------------------------------ GSM / SMS ---------------------
class Client;
void gsmBegin();
void gsmLoop();
bool gsmUp();
bool gsmDataUp();                        // PDP is up: 4G can carry the server link
bool hostIsPrivate(const char *host);    // literal private, loopback, link-local, or localhost
Client &gsmNet();                        // TCP on the modem, only while that backup is the link
int gsmSignal();                             // 0..31 from AT+CSQ, -1 unknown
String gsmOperator();
void smsSend(const String &to, const String &text);
void smsAlarm(const String &text);           // to every contact with alarms on (rate limited)
bool smsCommand(const String &from, const String &text, String &reply);   // parse + run a signed SMS

// ------------------------------------------------------------------ portal ------------------------
void portalBegin(bool configMode);
void portalLoop();

// ------------------------------------------------------------------ crypto helpers (hub.ino) ------
String b64urlEncode(const uint8_t *data, size_t len);
size_t b64urlDecode(const String &in, uint8_t *out, size_t outMax);
void hmacSha256(const uint8_t *key, size_t keyLen, const uint8_t *msg, size_t len, uint8_t out[32]);
String sha256Hex(const String &text);                 // lowercase hex
bool moduleSecretOk(const Module &m, const String &secret);   // plain secret or its SHA-256
bool sameText(const String &a, const String &b);     // constant time for equal lengths
String hubStatusJson();                      // the dashboard's numbers (uptime, heap, links, ...)
bool configMode();
extern bool g_configMode;
