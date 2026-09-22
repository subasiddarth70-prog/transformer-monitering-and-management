/*
  ESP32 Firmware Code for Smart Transformer Health Monitoring System
  Sends JSON telemetry to Flask server over Wi-Fi
*/

#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>

// 1. Wi-Fi Credentials
const char* ssid = "siddarth";
const char* password = "87654321";

// 2. Flask Server Telemetry URL (Replace PC_IP with your computer's LAN IP address e.g. 10.166.15.227)
// IMPORTANT: DO NOT use 127.0.0.1 (127.0.0.1 points to the ESP32 itself!)
const char* serverURL = "http://10.166.15.227:5000/api/update";

// 3. Node Identifier (Always T001)
const char* transformerID = "T001";

void setup() {
  Serial.begin(115200);
  delay(1000);

  Serial.println("\n-------------------------------------------");
  Serial.println("ESP32 Transformer Telemetry Node Initializing...");
  Serial.println("-------------------------------------------");
  Serial.print("Connecting to WiFi: ");
  Serial.println(ssid);

  WiFi.begin(ssid, password);

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println("\nWiFi Connected!");
  Serial.print("ESP32 IP: ");
  Serial.println(WiFi.localIP());
  Serial.println("Target Server: " + String(serverURL));
}

void loop() {
  if (WiFi.status() == WL_CONNECTED) {
    HTTPClient http;
    
    // Configure endpoint
    http.begin(serverURL);
    http.addHeader("Content-Type", "application/json");

    // Simulated / Sensor Values
    float voltage = 230.0 + (random(-30, 30) / 10.0);
    float current = 5.2 + (random(-10, 10) / 10.0);
    float temperature = 42.5 + (random(-5, 10) / 10.0);
    float oilLevel = 75.0;
    bool fireStatus = false;

    // Construct JSON object
    StaticJsonDocument<250> doc;
    doc["transformer_id"] = transformerID;
    doc["voltage"] = voltage;
    doc["current"] = current;
    doc["temperature"] = temperature;
    doc["oil_level"] = oilLevel;
    doc["fire"] = fireStatus;

    String jsonPayload;
    serializeJson(doc, jsonPayload);

    Serial.println("\nSending data:");
    Serial.println(jsonPayload);

    int httpResponseCode = http.POST(jsonPayload);

    Serial.print("HTTP Response Code: ");
    Serial.println(httpResponseCode);

    if (httpResponseCode == 200) {
      Serial.println("Data sent successfully!");
    } else if (httpResponseCode == -1) {
      Serial.println("[DIAGNOSTIC ERROR] HTTP Response Code -1: ESP32 cannot reach the Flask server!");
      Serial.println("  1. Check if Flask is running on laptop (python app.py)");
      Serial.println("  2. Verify laptop IP with 'ipconfig' (currently set: " + String(serverURL) + ")");
      Serial.println("  3. Ensure Windows Firewall port 5000 is open.");
      Serial.println("  4. Confirm ESP32 and laptop are connected to the EXACT SAME Wi-Fi/Hotspot network.");
    } else if (httpResponseCode > 0) {
      String response = http.getString();
      Serial.println("Server returned error response (" + String(httpResponseCode) + "): " + response);
    } else {
      Serial.println("HTTP Error code: " + String(httpResponseCode));
    }

    http.end();
  } else {
    Serial.println("WiFi Disconnected! Retrying connection...");
    WiFi.reconnect();
  }

  // Send telemetry every 5 seconds
  delay(5000);
}
