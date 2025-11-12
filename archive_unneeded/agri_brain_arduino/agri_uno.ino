// AgriBrain - Arduino Uno sketch for DHT11, MQ135, Soil Moisture
// Outputs CSV lines over Serial: moisture_pct,temperature_c,air_quality_raw

#include <DHT.h>

#define DHTPIN 2        // DHT11 data pin
#define DHTTYPE DHT11
#define SOIL_PIN A0     // Soil moisture analog pin
#define MQ135_PIN A1    // MQ135 analog pin (air quality)

DHT dht(DHTPIN, DHTTYPE);

void setup() {
  Serial.begin(9600);
  dht.begin();
  delay(2000);
}

void loop() {
  // Read soil moisture (0-1023 -> convert to percent)
  int soilRaw = analogRead(SOIL_PIN);
  float moisturePct = map(soilRaw, 0, 1023, 100, 0); // invert if sensor returns lower=wet
  moisturePct = constrain(moisturePct, 0, 100);

  // Read temperature from DHT11
  float tempC = dht.readTemperature();
  if (isnan(tempC)) {
    tempC = 0.0; // fallback
  }

  // Read MQ135 raw analog value (0-1023)
  int mqRaw = analogRead(MQ135_PIN);
  // We'll send the raw value; calibration to PPM requires sensor-specific curve
  float mqVal = mqRaw;

  // JSON output
  Serial.print("{\"soil_pct\":");
  Serial.print(moisturePct, 1);
  Serial.print(",\"temp_c\":");
  Serial.print(tempC, 1);
  Serial.print(",\"mq_raw\":");
  Serial.print(mqVal, 1);
  Serial.println("}");

  delay(1000);
}
