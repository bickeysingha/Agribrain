#define SOIL_PIN A0     // Soil moisture analog pin

void setup() {
  Serial.begin(9600);
  Serial.println("Soil Moisture Sensor Calibration");
  Serial.println("--------------------------------");
  Serial.println("Taking readings every second...");
  Serial.println("Record these values for:");
  Serial.println("1. Sensor in completely dry soil");
  Serial.println("2. Sensor in ideally moist soil");
  Serial.println("3. Sensor in water (100% saturated)");
}

void loop() {
  int soilRaw = analogRead(SOIL_PIN);
  
  Serial.print("{\"soil_raw\":");
  Serial.print(soilRaw);
  Serial.println("}");
  
  // Show approximate current mapping
  float moisturePct = map(soilRaw, 0, 1023, 100, 0);
  moisturePct = constrain(moisturePct, 0, 100);
  
  
  delay(1000);
}