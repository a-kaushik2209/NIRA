#include <Wire.h>
#include <Adafruit_Sensor.h>
#include <Adafruit_BMP280.h>

// Sensor pin definitions
#define MOISTURE_PIN 18   // Y201 D0
#define SOIL_PIN     19   // HW-280 D0
#define SOUND_PIN    23   // KY-037 D0
#define FLOW_SENSOR_PIN 25 // Water flow sensor signal pin

// BMP280 object
Adafruit_BMP280 bmp;

// Water flow variables
volatile int flowPulseCount = 0;
float calibrationFactor = 4.5; // Adjust based on sensor specs
float flowRate = 0.0;
float totalLitres = 0.0;
unsigned long oldTime = 0;

// Interrupt for flow sensor
void IRAM_ATTR pulseCounter() {
  flowPulseCount++;
}

void setup() {
  Serial.begin(115200);

  // Initialize BMP280
  if (!bmp.begin(0x76)) { // Try 0x77 if this fails
    Serial.println("Could not find BMP280 sensor!");
    while (1);
  }

  // Setup pins
  pinMode(MOISTURE_PIN, INPUT);
  pinMode(SOIL_PIN, INPUT);
  pinMode(SOUND_PIN, INPUT);
  pinMode(FLOW_SENSOR_PIN, INPUT_PULLUP);

  // Attach interrupt for flow sensor
  attachInterrupt(digitalPinToInterrupt(FLOW_SENSOR_PIN), pulseCounter, FALLING);

  oldTime = millis();

  Serial.println("Sensors initialized!");
}

void loop() {
  // BMP280 Readings
  float temperature = bmp.readTemperature();
  float pressure = bmp.readPressure() / 100.0; // Convert to hPa

  // Moisture sensor (Y201)
  int moisture = digitalRead(MOISTURE_PIN);

  // Soil sensor (HW-280)
  int soil = digitalRead(SOIL_PIN);

  // Sound sensor (digital)
  int sound = digitalRead(SOUND_PIN);

  // Water flow calculation
  detachInterrupt(digitalPinToInterrupt(FLOW_SENSOR_PIN));
  flowRate = ((1000.0 / (millis() - oldTime)) * flowPulseCount) / calibrationFactor;
  oldTime = millis();
  totalLitres += (flowRate / 60.0);
  flowPulseCount = 0;
  attachInterrupt(digitalPinToInterrupt(FLOW_SENSOR_PIN), pulseCounter, FALLING);

  // Print data
  Serial.println("---- SENSOR DATA ----");
  Serial.print("Temperature: ");
  Serial.print(temperature);
  Serial.println(" °C");

  Serial.print("Pressure: ");
  Serial.print(pressure);
  Serial.println(" hPa");

  Serial.print("Moisture: ");
  Serial.println(moisture == LOW ? "Wet" : "Dry");

  Serial.print("Soil: ");
  Serial.println(soil == LOW ? "Wet" : "Dry");

  Serial.print("Sound detected: ");
  Serial.println(sound == HIGH ? "Yes" : "No");

  Serial.print("Flow rate: ");
  Serial.print(flowRate);
  Serial.println(" L/min");

  Serial.print("Total volume: ");
  Serial.print(totalLitres);
  Serial.println(" L");

  Serial.println("----------------------\n");

  delay(3000); // 3-second delay
}