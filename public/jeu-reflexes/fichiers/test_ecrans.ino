// TEST DES ECRANS - matrice 8x8 + 4 chiffres
// Carte : ESP32S3 Dev Module. Ce programme verifie seulement le cablage.
#include <Arduino.h>
#include <esp_timer.h>

const int PIN_DATA = 38;                     // vers DS de la puce A
const int PIN_CLOCK = 39;                    // vers SH des deux puces
const int PIN_LATCH = 21;                    // vers ST des deux puces
const int PIN_CHIFFRE[4] = {14, 3, 46, 45};  // chiffres 1 a 4, de gauche a droite

// Puce A : sortie Q -> ligne.   Q1=ligne 1 ... Q7=ligne 7, Q0=ligne 8
// Puce B : sortie Q -> colonne. Q1=colonne 1 ... Q7=colonne 7, Q0=colonne 8
// Les segments partagent la puce B : A,B,C,D,E,F,G = Q1..Q7, point = Q0
static inline uint8_t bitQ(int i) { return i == 7 ? 0x01 : (uint8_t)(2 << i); }  // i de 0 a 7

volatile bool image[8][8];         // image[ligne][colonne]
volatile uint8_t segments[4];      // bit 0 = segment A ... bit 6 = G, bit 7 = point

const uint8_t CHIFFRES[10] = {0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07, 0x7F, 0x6F};

void envoyer(uint8_t lignes, uint8_t colonnes) {
  digitalWrite(PIN_LATCH, LOW);
  shiftOut(PIN_DATA, PIN_CLOCK, MSBFIRST, (uint8_t)~colonnes);  // puce B (0 = allume)
  shiftOut(PIN_DATA, PIN_CLOCK, MSBFIRST, lignes);              // puce A (1 = allume)
  digitalWrite(PIN_LATCH, HIGH);
}

// Les resistances sont cote lignes et cote chiffres : on allume donc UNE colonne
// a la fois. 16 temps : 8 colonnes x 2 moities de lignes.
void balayer(void *) {
  static int t = 0;
  int c = t / 2, debut = (t % 2) * 4;
  for (int i = 0; i < 4; i++) digitalWrite(PIN_CHIFFRE[i], LOW);
  uint8_t l = 0;
  for (int i = debut; i < debut + 4; i++) if (image[i][c]) l |= bitQ(i);
  envoyer(l, bitQ(c));
  for (int i = 0; i < 4; i++) if ((segments[i] >> c) & 1) digitalWrite(PIN_CHIFFRE[i], HIGH);
  t = (t + 1) % 16;
}

void effacer() {
  for (int l = 0; l < 8; l++) for (int c = 0; c < 8; c++) image[l][c] = false;
  for (int i = 0; i < 4; i++) segments[i] = 0;
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_DATA, OUTPUT);
  pinMode(PIN_CLOCK, OUTPUT);
  pinMode(PIN_LATCH, OUTPUT);
  for (int i = 0; i < 4; i++) { pinMode(PIN_CHIFFRE[i], OUTPUT); digitalWrite(PIN_CHIFFRE[i], LOW); }
  envoyer(0, 0);
  esp_timer_handle_t minuteur;
  esp_timer_create_args_t reglage = {};
  reglage.callback = balayer;
  reglage.name = "ecrans";
  esp_timer_create(&reglage, &minuteur);
  esp_timer_start_periodic(minuteur, 300);
}

void loop() {
  Serial.println("1. Matrice : une ligne qui descend, du haut vers le bas");
  for (int l = 0; l < 8; l++) {
    effacer();
    for (int c = 0; c < 8; c++) image[l][c] = true;
    Serial.printf("   ligne %d\n", l + 1);
    delay(500);
  }
  Serial.println("2. Matrice : une colonne qui va de gauche a droite");
  for (int c = 0; c < 8; c++) {
    effacer();
    for (int l = 0; l < 8; l++) image[l][c] = true;
    Serial.printf("   colonne %d\n", c + 1);
    delay(500);
  }
  Serial.println("3. Chiffres : un segment a la fois, dans l'ordre A B C D E F G point");
  for (int s = 0; s < 8; s++) {
    effacer();
    for (int i = 0; i < 4; i++) segments[i] = 1 << s;
    delay(500);
  }
  Serial.println("4. Chiffres : 1 2 3 4, de gauche a droite");
  effacer();
  for (int i = 0; i < 4; i++) segments[i] = CHIFFRES[i + 1];
  delay(2500);
  Serial.println("5. Tout ensemble : le chrono et le cadre");
  effacer();
  for (int i = 0; i < 8; i++) { image[0][i] = true; image[7][i] = true; image[i][0] = true; image[i][7] = true; }
  unsigned long debut = millis();
  while (millis() - debut < 5000) {
    int v = millis() - debut;
    segments[0] = CHIFFRES[v / 1000 % 10] | 0x80;
    segments[1] = CHIFFRES[v / 100 % 10];
    segments[2] = CHIFFRES[v / 10 % 10];
    segments[3] = CHIFFRES[v % 10];
    delay(20);
  }
}
