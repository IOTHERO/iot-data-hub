// =====================================================================================
//  config.h — تنظیمات مرکزی TiTi Input-8
// =====================================================================================
//
//  همهٔ چیزهایی که قابل تنظیم هستند در همین فایل جمع شده‌اند:
//    ۱) هویت و نسخهٔ Firmware
//    ۲) پایه‌های سخت‌افزار (ورودی‌ها، LED، RS-485، کلید کانفیگ، LAN)
//    ۳) زمان‌بندی‌ها و محدودیت‌های هر بخش (Watchdog، Wi-Fi، MQTT، Modbus، ...)
//    ۴) مقدارهای پیش‌فرض تنظیمات (پس از ریست کارخانه همین‌ها برقرار می‌شوند)
//    ۵) ساختار تنظیماتی که کاربر از منوی وب عوض می‌کند (struct Settings)
//
//  این برنامه ماژول «ورودی دیجیتال» است: ۸ ورودی خوانده می‌شود و هیچ خروجی‌ای ندارد.
//  فرمان رله یا خروجی پذیرفته نمی‌شود.
//
//  قاعده‌ها:
//   - با عوض کردن این فایل، همهٔ فایل‌های برنامه دوباره کامپایل می‌شوند.
//   - مقدارهای «DEFAULT_...» فقط پیش‌فرض هستند؛ کاربر می‌تواند از منو عوضشان کند
//     و در حافظهٔ دستگاه (NVS) ذخیره می‌شوند.
//   - مقدارهای دیگر (زمان‌بندی، پایه‌ها) داخل برنامه ثابت هستند و فقط با کامپایل دوباره عوض می‌شوند.
//   - این Firmware نسخهٔ نخست است (بدون نصب قبلی)؛ اگر ساختار Settings عوض شد، VERSION بالا برود.
// =====================================================================================
#pragma once
#include <Arduino.h>

// -------------------------------------------------------------------------------------
//  ۱) هویت و نسخه
// -------------------------------------------------------------------------------------
#define FW_NAME     "TiTi Input-8"      // نام نمایشی محصول
#define FW_MODEL    "TI8-CPU"           // مدل (در منو و کنسول سریال نمایش داده می‌شود)
#define FW_VERSION  "1.1.0"             // نسخه؛ با آپدیت از پلتفرم مقایسه می‌شود
#define FW_VER_HEX  0x0110              // همان نسخه برای Modbus (رجیستر Input 3): بالا = major، پایین = minor

// -------------------------------------------------------------------------------------
//  ۲) پایه‌های سخت‌افزار
// -------------------------------------------------------------------------------------

// --- ورودی‌های دیجیتال ۱ تا ۸ ------------------------------------------------------------
// شمارهٔ GPIO هر ورودی از i1 تا i8. سطح ورودی (فعال با HIGH یا LOW، و پول‌آپ یا پول‌دان)
// در منو تنظیم می‌شود (Settings::diActiveHigh و diPull).
//   i8 روی GPIO36 است (فقط ورودی). GPIO12 پایهٔ Strapping (MTDI) است و اگر هنگام روشن شدن
//   HIGH باشد ESP32 بالا نمی‌آید، برای همین ورودی ۸ از آن برداشته شد. GPIO36 پول‌آپ داخلی
//   ندارد؛ مقاومت بالاکش مدار باید روی همین پایه باشد. GPIO5 (i1) هم Strapping است و در
//   مدار ورودی معمولی مشکلی نیست. GPIO39 کلید کانفیگ است (بخش پایین).
static constexpr uint8_t DI_COUNT = 8;
static constexpr int8_t DI_PINS[DI_COUNT] = {5, 18, 19, 21, 22, 23, 13, 36};

// --- چراغ‌ها (فعال با HIGH؛ مقاومت 2.2k سری) -------------------------------------------
static constexpr uint8_t PIN_LED_DATA = 14;                  // اتصال: ثابت روشن = به سرور وصل است
static constexpr uint8_t PIN_LED_RUN  = 27;                  // سلامت: چشمک آرام = سالم، تند = خطا، ثابت = حالت تنظیمات

// --- RS-485 ----------------------------------------------------------------------------
// پایه‌های DE و /RE ترانسیور به هم وصل‌اند (نت ADM_SE): HIGH = ارسال، LOW = دریافت.
static constexpr uint8_t PIN_RS485_SE = 4;
// UART2 در ESP32: GPIO16 = U2RXD (دریافت از خروجی RO ترانسیور)،
//                 GPIO17 = U2TXD (ارسال به ورودی DI ترانسیور).
// اگر برد شما برعکس سیم‌کشی شده، از منو گزینهٔ «جابه‌جایی RX/TX» را بزنید.
static constexpr uint8_t PIN_RS485_RX = 16;
static constexpr uint8_t PIN_RS485_TX = 17;

// --- کلید کانفیگ ------------------------------------------------------------------------
// GPIO39 فقط ورودی است و پول داخلی ندارد: COMMON به +3.3V، مقاومت 4.7k پایین‌کش بیرونی،
// روشن = HIGH. برنامه INPUT می‌گذارد. کلید کانفیگ GPIO39 است و ریست W5500 روی GPIO26.
static constexpr uint8_t PIN_CONFIG = 39;

// --- LAN: ماژول W5500 روی SPI ----------------------------------------------------------
// SCK، MOSI و CS خروجی‌اند؛ MISO و INT ورودی (GPIO34 و GPIO35 فقط ورودی‌اند).
// RST روی GPIO26 است (خروجی، و پایهٔ استرپ نیست): مقاومت 10k بالاکش بیرونی به 3.3V، فعال با LOW.
// پالس را خود برنامه می‌زند و ETH.begin با rst=-1 تا درایور دوباره پالس نزند.
// HAS_LAN 0 پالس ریست را حذف می‌کند؛ کلید کانفیگ همچنان GPIO39 خوانده می‌شود.
// برد بدون W5500: HAS_LAN را 0 کنید. GPIO36 ورودی ۸ است، نه پایهٔ آزاد.
// PCB 14021011 has no W5500. Driving the SPI pins is for the LAN revision only (-DHAS_LAN=1).
#ifndef HAS_LAN
#define HAS_LAN 0
#endif
static constexpr int8_t PIN_ETH_SCK  = 25;
static constexpr int8_t PIN_ETH_MOSI = 33;
static constexpr int8_t PIN_ETH_CS   = 32;
static constexpr int8_t PIN_ETH_MISO = 35;
static constexpr int8_t PIN_ETH_INT  = 34;
static constexpr int8_t PIN_ETH_RST  = 26;
static constexpr uint32_t LAN_LINK_WAIT_MS = 8000;           // حالت خودکار: این‌قدر منتظر کابل، بعد وای‌فای

// -------------------------------------------------------------------------------------
//  ۳) سریال، گزارش (Log) و چراغ‌ها
// -------------------------------------------------------------------------------------
static constexpr uint32_t SERIAL_BAUD = 115200;              // سرعت پورت سریال USB (کنسول تولید و گزارش)

static constexpr uint8_t  LOG_RING_ENTRIES = 48;             // چند خط آخر گزارش در حافظه می‌ماند (برای نمایش زنده در منو)
static constexpr uint8_t  LOG_LINE_CHARS = 112;              // حداکثر طول هر خط گزارش
static constexpr uint32_t LOG_REPEAT_WINDOW_MS = 5000;       // پیام تکراری در این مدت یک‌خطی خلاصه می‌شود (سریال شلوغ نشود)
static constexpr uint8_t  DEFAULT_LOG_LEVEL = 2;             // 0 خطا، 1 هشدار، 2 اطلاعات، 3 اشکال‌زدایی

static constexpr uint16_t LED_RUN_OK_HALF_MS = 500;          // چشمک آرام (سالم): نیم‌دورهٔ ۵۰۰ms = ۱ هرتز
static constexpr uint16_t LED_RUN_FAULT_HALF_MS = 100;       // چشمک تند (خطا): نیم‌دورهٔ ۱۰۰ms = ۵ هرتز
static constexpr uint16_t LED_IDENTIFY_HALF_MS = 80;         // چشمک دوتایی هنگام «شناسایی»
static constexpr uint16_t LED_ACTIVITY_MS = 60;              // مدت یک جرقهٔ DATA هنگام پیام یا فریم

// -------------------------------------------------------------------------------------
//  ۴) کلید کانفیگ و سلامت سیستم
// -------------------------------------------------------------------------------------
static constexpr uint16_t INPUT_SAMPLE_MS = 10;              // هر چند ms کلید کانفیگ خوانده شود
static constexpr uint16_t INPUT_STABLE_MS = 50;              // تغییر باید این‌قدر ثابت بماند تا قبول شود (حذف لرزش کلید)
static constexpr uint8_t  INPUT_BOOT_VOTES = 9;              // هنگام روشن شدن چند بار خوانده شود (رأی اکثریت)
static constexpr uint8_t  INPUT_BOOT_VOTE_GAP_MS = 5;        // فاصلهٔ بین دو خواندن هنگام روشن شدن

static constexpr uint32_t HEALTH_WDT_TIMEOUT_MS = 8000;      // Watchdog: اگر حلقهٔ اصلی این‌قدر گیر کند، برد ریست می‌شود
static constexpr uint32_t HEALTH_STABLE_AFTER_MS = 60000;    // بعد از این‌قدر کار بدون خطا، بوت «سالم» حساب می‌شود
static constexpr uint8_t  HEALTH_CRASH_LIMIT = 3;            // سه ریست غیرعادی پشت سر هم = حالت ایمن
static constexpr uint32_t HEALTH_LOW_HEAP_BYTES = 16 * 1024; // کمتر از این حافظهٔ آزاد = هشدار و چراغ خطا
static constexpr uint32_t HEALTH_LOW_HEAP_FOR_MS = 30000;    // اگر این‌قدر کم بماند، ریست کنترل‌شده
static constexpr uint32_t HEALTH_HEAP_REPORT_MS = 10UL * 60 * 1000;  // هر چند وقت وضعیت حافظه در گزارش (سطح اشکال‌زدایی)

// کلید کانفیگ در حین کار:
static constexpr uint8_t  FACTORY_GESTURE_TOGGLES = 5;       // در حالت منو: این‌قدر خاموش/روشن = ریست کارخانه (فراموشی رمز مدیر)
static constexpr uint32_t FACTORY_GESTURE_WINDOW_MS = 15000; // ... در این مدت
static constexpr uint32_t PAIRING_HOLD_MS = 3000;            // در حالت Wi-Fi: کلید کانفیگ این‌قدر روشن = درخواست جفت‌سازی با اپ
static constexpr uint32_t MODBUS_LINK_FRESH_MS = 5000;       // اگر در این مدت فریمی از Master آمده باشد، چراغ DATA روشن است

// -------------------------------------------------------------------------------------
//  ۵) ورودی‌های دیجیتال (منطق خواندن در digital_inputs.cpp)
// -------------------------------------------------------------------------------------
static constexpr uint8_t  DI_SAMPLE_MS = 2;                  // هر چند ms همهٔ ورودی‌ها نمونه گرفته شوند
static constexpr uint16_t DI_DEBOUNCE_MIN_MS = 1;            // حداقل زمان ثبات یک تغییر (حذف لرزش کنتاکت)
static constexpr uint16_t DI_DEBOUNCE_MAX_MS = 5000;         // حداکثر زمان ثبات
static constexpr uint16_t DEFAULT_DI_DEBOUNCE_MS = 20;       // پیش‌فرض: کنتاکت‌های معمولی
static constexpr uint8_t  DEFAULT_DI_ACTIVE_HIGH = 0;        // 0: ورودی با LOW فعال است (فعال = صفر)، 1: با HIGH
static constexpr uint8_t  DEFAULT_DI_PULL = 1;               // 0 بدون مقاومت داخلی (مدار بیرونی)، 1 پول‌آپ، 2 پول‌دان
// فعال با LOW: پول‌آپ داخلی ورودی بی‌اتصال را HIGH (غیرفعال) نگه می‌دارد و اتصال به زمین آن را فعال می‌کند.

// -------------------------------------------------------------------------------------
//  ۶) حالت تنظیمات (Portal): شبکهٔ وای‌فای خود برد و منوی وب
// -------------------------------------------------------------------------------------
static constexpr uint8_t PORTAL_IP[4] = {192, 168, 1, 100};  // نشانی منو وقتی به وای‌فای خود برد وصل هستید
#define PORTAL_AP_SSID_PREFIX "TiTi-I8-"                     // نام شبکه = پیشوند + چهار رقم آخر MAC
static constexpr uint8_t  PORTAL_AP_CHANNEL = 6;             // کانال وای‌فای برد
static constexpr uint8_t  PORTAL_AP_MAX_CLIENTS = 4;         // حداکثر کاربر هم‌زمان
#define DEFAULT_AP_PASSWORD "titi1234"                       // رمز وای‌فای برد (۸ تا ۶۳ حرف) — در نصب نهایی عوضش کنید
#define DEFAULT_ADMIN_PASSWORD "admin"                       // رمز ورود به منو — در نصب نهایی عوضش کنید

static constexpr uint8_t  PORTAL_MAX_TOKENS = 4;             // حداکثر نشست هم‌زمان ورود
static constexpr uint32_t PORTAL_TOKEN_TTL_MS = 8UL * 3600 * 1000;  // اعتبار هر نشست ورود (۸ ساعت)
static constexpr uint8_t  PORTAL_MAX_FAILS = 5;              // این‌قدر رمز اشتباه پشت سر هم = قفل شدن ورود
static constexpr uint32_t PORTAL_LOCKOUT_MS = 60000;         // مدت قفل (یک دقیقه)
static constexpr uint32_t PORTAL_PUSH_MS = 400;              // هر چند ms وضعیت زنده ورودی‌ها به مرورگر فرستاده شود
static constexpr uint8_t  PORTAL_MAX_WS = 4;                 // حداکثر مرورگر هم‌زمان (WebSocket)

// -------------------------------------------------------------------------------------
//  ۷) وای‌فای (حالت Wi-Fi / MQTT)
// -------------------------------------------------------------------------------------
#define DEFAULT_NTP_SERVER "pool.ntp.org"                    // سرور زمان (اگر در محل شما مسدود است، در منو عوض کنید)
#define NTP_FALLBACK_1 "pool.ntp.org"                        // دو سرور زمان پشتیبان
#define NTP_FALLBACK_2 "time.google.com"
static constexpr uint32_t WIFI_CONNECT_TIMEOUT_MS = 20000;   // هر تلاش اتصال تا چند ms صبر کند
static constexpr uint32_t WIFI_BACKOFF_MIN_MS = 5000;        // فاصلهٔ تلاش مجدد: از ۵ ثانیه شروع و دو برابر می‌شود
static constexpr uint32_t WIFI_BACKOFF_MAX_MS = 60000;       // ... تا سقف یک دقیقه
static constexpr uint16_t WIFI_BACKOFF_JITTER_MS = 2000;     // چند ثانیه تصادفی اضافه (همه بردها هم‌زمان وصل نشوند)

// -------------------------------------------------------------------------------------
//  ۸) اتصال به سرور (MQTT)
// -------------------------------------------------------------------------------------
static constexpr uint16_t DEFAULT_TELEMETRY_S = 30;          // هر چند ثانیه وضعیت ورودی‌ها حتی بدون تغییر ارسال شود
static constexpr uint16_t DEFAULT_MQTT_PORT = 1883;          // بدون TLS (با TLS معمولاً 8883)
static constexpr uint16_t DEFAULT_MQTT_KEEPALIVE_S = 30;
static constexpr uint8_t  DEFAULT_MQTT_QOS = 1;

// تلاش مجدد اتصال طبق قرارداد سرور: اولین تلاش بعد از ۰ تا ۱۰ ثانیه تصادفی، بعد دو برابر تا ۵ دقیقه، ±۲۰٪.
// (برای اینکه با برگشت برق، هزاران دستگاه هم‌زمان به سرور نچسبند.)
static constexpr uint32_t MQTT_CONNECT_TIMEOUT_MS = 15000;
static constexpr uint32_t MQTT_RETRY_FIRST_MAX_MS = 10000;
static constexpr uint32_t MQTT_RETRY_CAP_MS = 300000;
static constexpr uint32_t MQTT_STABLE_MS = 60000;            // اتصالی که این‌قدر دوام بیاورد، شمارندهٔ تلاش را صفر می‌کند
static constexpr uint32_t MQTT_TELEMETRY_MIN_GAP_MS = 250;   // سرور بیش از ۵ پیام در ثانیه را دور می‌ریزد؛ ما حداکثر ۴
static constexpr uint32_t MQTT_TLS_CLOCK_WAIT_MS = 20000;    // TLS تاریخ گواهی را می‌سنجد: تا این‌قدر برای ساعت (NTP) صبر کن
static constexpr uint32_t MQTT_NETWORK_TIMEOUT_MS = 10000;
static constexpr int      MQTT_RX_BUFFER = 12288;            // پیام بزرگ از سرور (مثلاً کلید محلی)
static constexpr int      MQTT_TX_BUFFER = 2048;
static constexpr int      MQTT_TASK_STACK = 6144;

// نشانی و محدودیت‌های ارتباط HTTP(S) با هاب (دریافت کلید محلی، آپدیت Firmware):
static constexpr size_t   HUBAPI_MAX_JSON_BYTES = 16 * 1024;
static constexpr int      HUBAPI_TIMEOUT_MS = 15000;
static constexpr int      HUBAPI_TASK_STACK = 8192;

// -------------------------------------------------------------------------------------
//  ۹) کنترل محلی (وقتی اینترنت قطع است ولی وای‌فای خانه هست)
//  فقط خواندن وضعیت؛ فرمان محلی به ورودی‌ها داده نمی‌شود.
// -------------------------------------------------------------------------------------
static constexpr uint16_t LOCAL_DEFAULT_PORT = 8080;         // پورت سرور کوچک داخل برد؛ سرور می‌تواند عوضش کند
static constexpr uint32_t LOCAL_NONCE_TTL_MS = 30000;        // هر کد یک‌بارمصرف (nonce) ۳۰ ثانیه اعتبار دارد
static constexpr uint8_t  LOCAL_MAX_NONCES = 16;             // حداکثر nonce باز هم‌زمان
static constexpr size_t   LOCAL_MAX_BODY = 1024;             // حداکثر اندازهٔ درخواست
static constexpr uint8_t  LOCAL_LOG_ENTRIES = 40;            // چند رویداد بدون سرور (تغییر ورودی، قاعدهٔ آفلاین) تا اتصال دوباره نگه داشته شود

// قواعد آفلاین (rules.cpp)
static constexpr size_t   RULES_MAX_JSON_BYTES = 12 * 1024;  // حداکثر اندازهٔ پیام قواعد
static constexpr uint8_t  RULES_MAX_RUNS = 8;                // حداکثر قاعدهٔ در حال اجرای هم‌زمان
static constexpr uint8_t  RULES_MAX_COUNT = 32;              // حداکثر تعداد قاعده

// -------------------------------------------------------------------------------------
//  ۱۰) Modbus RTU (برد در نقش Slave)
// -------------------------------------------------------------------------------------
static constexpr uint32_t DEFAULT_MB_BAUD = 9600;            // سرعت‌های مجاز: ۱۲۰۰ تا ۱۱۵۲۰۰ (فهرست در settings.cpp)
static constexpr uint8_t  DEFAULT_MB_PARITY = 0;             // 0 بدون، 1 زوج (Even)، 2 فرد (Odd)
static constexpr uint8_t  DEFAULT_MB_STOP_BITS = 1;
static constexpr uint8_t  DEFAULT_MB_ADDR = 1;               // آدرس دستی Slave (۱ تا ۲۴۷)
static constexpr uint16_t MB_FRAME_MAX = 256;                // بزرگ‌ترین فریم Modbus RTU (استاندارد ۲۵۶ بایت)
static constexpr int      MB_UART_RX_BUFFER = 512;           // بافر دریافت UART
static constexpr int      MB_TASK_STACK = 4096;
static constexpr uint8_t  MB_TASK_PRIORITY = 3;

// --- نقشهٔ رجیسترها (اندازهٔ هر جدول) -----------------------------------------------------
// جدول کامل با آدرس در README.md و در منوی تنظیمات (صفحهٔ ارتباط، بخش RS-485) هست.
//   Coil     (FC1/5/15) : ندارد (ماژول ورودی است)
//   Discrete (FC2)      : ۰..۷       ورودی i1 تا i8 (۱ = فعال)
//   Input    (FC4)      : ۰..۲۵      ۰ ورودی‌ها، ۱ کلید کانفیگ، ۲ آدرس، ۳ نسخه، ۴..۵ زمان کارکرد،
//                                    ۶..۷ فریم و CRC، ۸..۹ بوت و حالت ایمن، ۱۰..۲۵ تعداد لبه‌های هر ورودی (۳۲ بیتی)
//   Holding  (FC3/6/16) : ۰          فرمان: 2 = شناسایی (چراغ‌ها چشمک)؛ هیچ فرمان دیگری پذیرفته نمی‌شود
static constexpr uint16_t MB_COIL_COUNT = 0;
static constexpr uint16_t MB_DISCRETE_COUNT = DI_COUNT;
static constexpr uint16_t MB_INPUT_COUNT = 26;
static constexpr uint16_t MB_HOLDING_COUNT = 1;

// --- آدرس شروع هر جدول روی سیم (برای سازگاری با PLCهای مختلف) -------------------------------
// آدرس روی سیم = آدرس شروع + شمارهٔ داخلی. اندیس جدول‌ها در آرایهٔ Settings::mbBase:
enum MbTable : uint8_t { MB_T_COIL = 0, MB_T_DISCRETE = 1, MB_T_INPUT = 2, MB_T_HOLDING = 3 };
static constexpr uint16_t MB_TABLE_LEN[4] = {MB_COIL_COUNT, MB_DISCRETE_COUNT, MB_INPUT_COUNT, MB_HOLDING_COUNT};

// -------------------------------------------------------------------------------------
//  ۱۱) ساختار تنظیمات (آنچه از منو تنظیم و در حافظه ذخیره می‌شود)
// -------------------------------------------------------------------------------------
enum LinkMode : uint8_t { MODE_UNSET = 0, MODE_WIFI = 1, MODE_RS485 = 2 };             // نوع ارتباط (WIFI = شبکه: وای‌فای یا LAN)
enum NetMode : uint8_t { NET_AUTO = 0, NET_WIFI = 1, NET_LAN = 2 };                     // کدام شبکه در حالت MQTT
enum ServerProto : uint8_t { PROTO_PLATFORM = 0, PROTO_GENERIC = 1 };                   // پلتفرم TiTiSwitch یا MQTT عمومی
enum DiPull : uint8_t { DI_PULL_NONE = 0, DI_PULL_UP = 1, DI_PULL_DOWN = 2 };           // مقاومت داخلی هر ورودی

static constexpr uint8_t MAX_SERVERS = 4;   // حداکثر سرور (به ترتیب امتحان می‌شوند)
static constexpr uint8_t MAX_NETS = 2;      // وای‌فای اصلی و پشتیبان

struct WifiNet {
  char ssid[33];
  char pass[65];
};

struct ServerCfg {
  bool enabled;
  uint8_t proto;          // ServerProto
  char name[24];
  char host[64];
  uint16_t port;
  bool tls;
  char user[64];          // پلتفرم: شناسهٔ دستگاه (device id)
  char pass[96];          // پلتفرم: رمز دستگاه (device secret)
  char clientId[48];      // خالی = از شناسهٔ دستگاه یا MAC ساخته می‌شود
  char prefix[64];        // پلتفرم: پیشوند تاپیک (معمولاً خالی)؛ عمومی: تاپیک پایه
  uint16_t keepalive;
  uint8_t qos;
};

// تنظیمات به صورت یک بلوک (blob) در NVS ذخیره می‌شود.
// نسخهٔ ۱: این Firmware بدون نصب قبلی است. اگر فیلدی اضافه شد، فقط به انتها اضافه شود و
// VERSION در settings.cpp بالا برود.
struct Settings {
  uint16_t version;
  char deviceName[32];
  uint8_t mode;           // LinkMode

  // --- Wi-Fi ---
  WifiNet nets[MAX_NETS];  // [0] اصلی، [1] پشتیبان
  bool dhcp;
  uint32_t ip, gateway, subnet, dns1, dns2;   // IPAddress به صورت عدد ۳۲ بیتی
  char hostname[32];
  char ntp[48];

  // --- سرورها (به ترتیب امتحان می‌شوند؛ اگر یکی وصل نشد نفر بعدی) ---
  ServerCfg servers[MAX_SERVERS];
  char deviceId[32];      // شناسهٔ دستگاه در پلتفرم؛ در تاپیک‌ها: d/<id>/...
  uint16_t telemetryS;    // هر چند ثانیه وضعیت ارسال شود
  char apiUrl[96];        // نشانی HTTP(S) هاب (کلید محلی، آپدیت)، مثلاً https://hub.example.com
  bool localEnabled;      // کنترل محلی از وای‌فای خانه (فقط خواندن)
  bool otaEnabled;        // پذیرش آپدیت Firmware از پلتفرم

  // --- شبکه ---
  uint8_t netMode;        // NetMode: 0 خودکار (LAN اگر کابل وصل است، وگرنه وای‌فای)، 1 فقط وای‌فای، 2 فقط LAN

  // --- RS-485 / Modbus RTU Slave ---
  uint8_t mbAddr;
  uint32_t mbBaud;
  uint8_t mbParity;       // 0 بدون، 1 زوج، 2 فرد
  uint8_t mbStopBits;     // 1 یا 2
  uint16_t mbRespDelayMs; // تأخیر پیش از جواب (برای Masterهای کند)
  bool mbSwapRxTx;        // جابه‌جایی پایه‌های RX و TX

  // --- سیستم ---
  char apPass[65];        // رمز وای‌فای برد (حالت تنظیمات)
  char adminPass[33];     // رمز ورود به منو
  uint8_t logLevel;

  bool mbWordSwap;        // عددهای ۳۲ بیتی Modbus: اول کلمهٔ پایین (Low word first)
  uint16_t mbBase[4];     // آدرس شروع هر جدول روی سیم: [0] Coil [1] Discrete [2] Input [3] Holding
  bool mbLenient;         // خواندن بلوکی که بخشی از آن خارج از نقشه است: بخش خارج را صفر جواب بده

  // --- ورودی‌های دیجیتال ---
  uint16_t diDebounceMs;  // زمان ثبات یک تغییر (لرزش کنتاکت)
  uint8_t diActiveHigh;   // 1: فعال با HIGH، 0: فعال با LOW
  uint8_t diPull;         // DiPull: مقاومت داخلی ورودی‌ها
  char diName[DI_COUNT][20];  // نام نمایشی هر ورودی (منو و داشبورد)
};

// -------------------------------------------------------------------------------------
//  ۱۲) دسترسی به تنظیمات ذخیره‌شده (settings.cpp)
// -------------------------------------------------------------------------------------
namespace settings {
extern Settings cur;                       // تنظیمات فعلی (فقط خواندنی؛ برای تغییر از save استفاده کنید)
void defaults(Settings& s);                // مقادیر پیش‌فرض
void load();                               // خواندن از حافظه
bool save(const Settings& s);              // پیش از ذخیره اعتبارسنجی می‌کند؛ اگر نامعتبر بود چیزی ذخیره نمی‌شود
bool validate(Settings& s, String& err);   // خطا: نام فیلد نامعتبر در err
// بازگشت به تنظیمات کارخانه. هویت تولید (شناسه و رمز پلتفرم، سرور، نشانی هاب، CA و برچسب)
// می‌ماند، مگر wipeIdentity=true که دستگاه کاملاً خام می‌شود (فقط کنسول تولید).
void factoryReset(bool wipeIdentity = false);

// برچسب محصول از فایل CSV سامانهٔ تولید (QR، شمارهٔ سریال). جدا از تنظیمات نگه داشته می‌شود.
struct Label { String qr; String serial; };
Label label();
bool setLabel(const String& qr, const String& serial);

// گواهی CA سرور (PEM) برای اتصال امن؛ اگر ثبت نشده باشد فایل /ca.pem از حافظهٔ LittleFS و
// در نهایت گواهی‌های عمومی داخلی ESP32 استفاده می‌شود.
String caPem();
bool setCaPem(const String& pem);

uint8_t modbusAddress();                   // آدرس مؤثر Slave؛ 0 = نامعتبر
int8_t platformServer();                   // اندیس اولین سرور پلتفرم فعال، -1 اگر نیست
const char* deviceSecret();                // رمز دستگاه (رمز همان سرور)
const char* fwPub();                       // 64 hex Ed25519 public key; empty refuses OTA
bool setFwPub(const char* hex);            // empty clears; anything else must be 64 hex characters
String apSsid();                           // نام وای‌فای برد: TiTi-I8-xxxx
String defaultClientId();
}
