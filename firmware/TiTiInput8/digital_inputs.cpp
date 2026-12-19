// =====================================================================================
//  digital_inputs.cpp — هشت ورودی دیجیتال (i1 تا i8)
// =====================================================================================
//
//  هر ورودی هر DI_SAMPLE_MS نمونه گرفته می‌شود. سطح خام با پولاریتهٔ منو به «فعال / غیرفعال»
//  تبدیل می‌شود (diActiveHigh). تغییر فقط وقتی پذیرفته می‌شود که diDebounceMs ثابت بماند
//  (حذف لرزش کنتاکت). هر تغییر پذیرفته‌شده:
//    - changes() را زیاد می‌کند (محرک ارسال فوری telemetry به سرور و هاب)،
//    - اگر از غیرفعال به فعال باشد، شمارندهٔ «دفعات فعال شدن» همان ورودی را زیاد می‌کند
//      (برای شمارش پالس، مثلاً کنتور آب یا سرعت‌سنج).
//
//  این ماژول هیچ‌چیزی را روی پایه‌ها نمی‌نویسد؛ برنامهٔ دستگاه فقط خواننده است.
//  شمارنده‌ها در NVS (namespace "di") ذخیره می‌شوند، حداکثر هر ۵ ثانیه. قطع برق
//  شمارش همین پنجره را از دست می‌دهد، نه کل شمارنده را.
// =====================================================================================
#include <Preferences.h>
#include "core.h"

namespace di {
namespace {
struct Point {
  bool stable;          // وضعیت پذیرفته‌شده (پس از پولاریته): true = فعال
  bool candidate;       // آخرین نمونه
  uint32_t since;       // از چه لحظه candidate ثابت مانده
  volatile uint32_t activations;   // دفعات فعال شدن (لبهٔ بالارونده)
};

Point pts[DI_COUNT];
volatile uint8_t bits = 0;           // بیت i = ورودی i+1 فعال است (برای Modbus و پورتال)
volatile uint8_t sinceReport = 0;    // activations since the last telemetry, kept across the 250 ms gap
volatile uint32_t changeCount = 0;   // با هر تغییر پذیرفته‌شده زیاد می‌شود
uint32_t lastSample = 0;
bool cntDirty = false;
uint32_t cntSavedAt = 0;

void loadCounts() {
  Preferences p;
  if (!p.begin("di", true)) return;
  uint32_t buf[DI_COUNT] = {};
  if (p.getBytes("cnt", buf, sizeof buf) == sizeof buf) {
    for (uint8_t i = 0; i < DI_COUNT; i++) pts[i].activations = buf[i];
  }
  p.end();
}

void saveCounts(bool force) {
  if (!cntDirty) return;
  if (!force && millis() - cntSavedAt < 5000) return;   // a power cut can lose at most this window
  Preferences p;
  if (!p.begin("di", false)) return;
  uint32_t buf[DI_COUNT];
  for (uint8_t i = 0; i < DI_COUNT; i++) buf[i] = pts[i].activations;
  if (p.putBytes("cnt", buf, sizeof buf) == sizeof buf) {
    cntDirty = false;
    cntSavedAt = millis();
  }
  p.end();
}

// سطح خام پایه: HIGH = true
bool rawLevel(uint8_t i) { return digitalRead(DI_PINS[i]) == HIGH; }

// پولاریته: اگر فعال با LOW باشد، سطح LOW یعنی فعال
bool activeOf(bool level) { return settings::cur.diActiveHigh ? level : !level; }
}  // namespace

// GPIO34..39 are input-only: an internal pull is ignored there, so the board's resistor is the pull.
uint8_t pinModeFor(int8_t pin) {
  if (pin >= 34) return INPUT;
  if (settings::cur.diPull == DI_PULL_UP) return INPUT_PULLUP;
  if (settings::cur.diPull == DI_PULL_DOWN) return INPUT_PULLDOWN;
  return INPUT;
}

void begin() {
  for (uint8_t i = 0; i < DI_COUNT; i++) {
    pinMode(DI_PINS[i], pinModeFor(DI_PINS[i]));
    bool act = activeOf(rawLevel(i));
    pts[i] = Point{act, act, millis(), 0};
    if (act) bits = bits | (1 << i);
  }
  loadCounts();
  lastSample = millis();
  LOGI("input", "%u inputs ready, active %s, debounce %u ms", DI_COUNT,
       settings::cur.diActiveHigh ? "HIGH" : "LOW", settings::cur.diDebounceMs);
}

void loop() {
  uint32_t now = millis();
  if (now - lastSample < DI_SAMPLE_MS) return;
  lastSample = now;
  uint16_t debounce = settings::cur.diDebounceMs;
  for (uint8_t i = 0; i < DI_COUNT; i++) {
    Point& p = pts[i];
    bool act = activeOf(rawLevel(i));
    if (act != p.candidate) {                  // تغییر تازه: شمارش ثبات از اول
      p.candidate = act;
      p.since = now;
      continue;
    }
    if (act == p.stable || now - p.since < debounce) continue;
    p.stable = act;
    if (act) {
      p.activations = p.activations + 1;
      sinceReport |= 1u << i;              // a short pulse stays visible until telemetry is sent
      cntDirty = true;
    }
    changeCount = changeCount + 1;
    if (act) bits = bits | (1 << i); else bits = bits & ~(1 << i);
    LOGI("input", "%s %s", settings::cur.diName[i], act ? "ON" : "OFF");
  }
  saveCounts(false);
}

uint8_t state() { return bits; }
bool active(uint8_t i) { return i < DI_COUNT && ((bits >> i) & 1); }
bool fitted(uint8_t i) { return i < DI_COUNT && DI_PINS[i] >= 0; }
uint32_t activations(uint8_t i) { return i < DI_COUNT ? pts[i].activations : 0; }
uint8_t seenSinceReport() { return sinceReport; }
void clearSeen() { sinceReport = 0; }
uint32_t changes() { return changeCount; }
const char* name(uint8_t i) { return settings::cur.diName[i < DI_COUNT ? i : 0]; }
}  // namespace di
