#include <WiFi.h>
#include <PubSubClient.h>

const char* WIFI_SSID = "YOUR_WIFI_NAME";
const char* WIFI_PASS = "YOUR_WIFI_PASSWORD";
const char* MQTT_HOST = "192.168.0.16";
const int MQTT_PORT = 1883;

const int THERM_PIN = 34;
const int SPEED_PIN = 27;

// Two-point calibration
const float CAL_RAW = 1500.0;
const float CAL_TEMP_C = 26.7;
const float CAL_SLOPE = 0.0597;  // degrees C per raw count, falls as raw rises

WiFiClient wifiClient;
PubSubClient mqtt(wifiClient);

volatile unsigned long pulseCount = 0;
unsigned long lastReport = 0;
unsigned long lastMqttTry = 0;

void IRAM_ATTR onPulse() {
  pulseCount = pulseCount + 1;
}

float rawToCelsius(int raw) {
  return CAL_TEMP_C + CAL_SLOPE * (CAL_RAW - raw);
}

void connectWifi() {
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  Serial.print("Connecting to Wi-Fi");
  unsigned long start = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - start < 15000) {
    delay(500);
    Serial.print(".");
  }
  if (WiFi.status() == WL_CONNECTED) {
    Serial.print("\nConnected, ESP32 IP: ");
    Serial.println(WiFi.localIP());
  } else {
    Serial.println("\nWi-Fi not connected yet");
  }
}

void tryMqtt() {
  if (mqtt.connected()) return;
  if (millis() - lastMqttTry < 5000) return;
  lastMqttTry = millis();
  Serial.print("Connecting to MQTT...");
  if (mqtt.connect("esp32-ecu-demo")) {
    Serial.println("connected");
  } else {
    Serial.print("failed, rc=");
    Serial.println(mqtt.state());
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(SPEED_PIN, INPUT);
  attachInterrupt(digitalPinToInterrupt(SPEED_PIN), onPulse, RISING);
  analogReadResolution(12);
  connectWifi();
  mqtt.setServer(MQTT_HOST, MQTT_PORT);
}

void loop() {
  if (WiFi.status() != WL_CONNECTED) connectWifi();
  if (WiFi.status() == WL_CONNECTED) {
    tryMqtt();
    mqtt.loop();
  }

  unsigned long now = millis();
  if (now - lastReport >= 1000) {
    noInterrupts();
    unsigned long pulses = pulseCount;
    pulseCount = 0;
    interrupts();

    int thermRaw = analogRead(THERM_PIN);
    float tempC = rawToCelsius(thermRaw);

    char payload[120];
    snprintf(payload, sizeof(payload),
             "{\"raw\":%d,\"temp_c\":%.1f,\"pulses\":%lu}",
             thermRaw, tempC, pulses);

    if (mqtt.connected()) mqtt.publish("esp32/sensors", payload);
    Serial.println(payload);

    lastReport = now;
  }
}
