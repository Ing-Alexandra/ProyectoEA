#include <Arduino.h>

// ==========================================
// CONFIGURACION DE PINES
// ==========================================

const byte dataPin = 2;
const byte clockPin = 3;
const byte latchPin = 4;

const byte pinesPisos[8] = {
  5, 6, 7, 8, 9, 10, 11, 12
};

// ==========================================
// VARIABLES
// ==========================================

// 8 pisos x 8 registros
byte columnas[8][8];

// Tiempo de iluminacion por piso
const unsigned int tiempoPiso = 1000;

// Bandera para interrumpir el patron que se esta ejecutando
bool detener = false;

// Sale de la funcion actual si se pidio interrumpir
#define REVISAR_DETENER() if (detener) return

// Dibujo del corazon (indice = altura z, cada bit = posicion horizontal)
const byte corazon[8] = {
  0b00000000,
  0b00011000,
  0b00111100,
  0b01111110,
  0b11111111,
  0b11111111,
  0b11111111,
  0b01100110
};

// ==========================================
// CONTROL DE PISOS
// ==========================================

void apagarPisos() {
  for (byte i = 0; i < 8; i++) {
    digitalWrite(pinesPisos[i], LOW);
  }
}

void activarPiso(byte piso) {
  apagarPisos();
  digitalWrite(pinesPisos[piso], HIGH);
}

// ==========================================
// CONTROL DE REGISTROS
// ==========================================

void enviarColumnas(byte piso) {
  digitalWrite(latchPin, LOW);

  for (int i = 7; i >= 0; i--) {
    shiftOut(dataPin, clockPin, MSBFIRST, columnas[piso][i]);
  }

  digitalWrite(latchPin, HIGH);
}

// ==========================================
// APAGAR TODO
// ==========================================

void apagarTodo() {
  apagarPisos();

  for (byte piso = 0; piso < 8; piso++) {
    for (byte registro = 0; registro < 8; registro++) {
      columnas[piso][registro] = 0x00;
    }
  }

  enviarColumnas(0);
}

// ==========================================
// ENCENDER TODO
// ==========================================

void encenderTodo() {
  for (byte piso = 0; piso < 8; piso++) {
    for (byte registro = 0; registro < 8; registro++) {
      columnas[piso][registro] = 0xFF;
    }
  }
}

// ==========================================
// ENCENDER LED POR COORDENADAS
// ==========================================

void encenderLED(byte x, byte y, byte z) {
  if (x < 8 && y < 8 && z < 8) {
    columnas[z][y] |= (1 << x);
  }
}

// ==========================================
// LIMPIAR MATRIZ
// ==========================================

void limpiarMatriz() {
  for (byte piso = 0; piso < 8; piso++) {
    for (byte registro = 0; registro < 8; registro++) {
      columnas[piso][registro] = 0x00;
    }
  }
}

// ==========================================
// INTERRUPCION POR SERIAL
// ==========================================

// Descarta saltos de linea / espacios pendientes
void descartarEspacios() {
  while (Serial.available() > 0) {
    char c = Serial.peek();

    if (c == '\n' || c == '\r' || c == ' ') {
      Serial.read();
    } else {
      break;
    }
  }
}

// Si llega cualquier comando mientras corre un patron,
// se marca para interrumpirlo. El comando queda en el buffer
// y se ejecuta justo despues (0 = apagar, otro numero = nuevo patron).
void revisarSerial() {
  descartarEspacios();

  if (Serial.available() > 0) {
    detener = true;
  }
}

// ==========================================
// MULTIPLEXACION
// ==========================================

void mostrarCubo() {
  for (byte piso = 0; piso < 8; piso++) {
    // Apagar todos los pisos antes de cambiar datos
    apagarPisos();

    // Actualizar registros
    enviarColumnas(piso);

    // Activar piso correspondiente
    digitalWrite(pinesPisos[piso], HIGH);

    // Tiempo de iluminacion
    delayMicroseconds(tiempoPiso);

    // Apagar piso
    digitalWrite(pinesPisos[piso], LOW);
  }
}

// ==========================================
// MANTENER CUBO ENCENDIDO (interrumpible)
// ==========================================

void mantenerCubo(unsigned long tiempo) {
  unsigned long inicio = millis();

  while (!detener && millis() - inicio < tiempo) {
    mostrarCubo();
    revisarSerial();
  }
}

// ==========================================
// MENU SERIAL
// ==========================================

void mostrarMenu() {
  Serial.println();
  Serial.println(F("================================"));
  Serial.println(F("          CUBO LED 8X8X8"));
  Serial.println(F("================================"));
  Serial.println(F("1. Probar pisos"));
  Serial.println(F("2. Probar filas"));
  Serial.println(F("3. Probar columnas"));
  Serial.println(F("4. Probar 512 LED individualmente"));
  Serial.println(F("5. Encender piso especifico"));
  Serial.println(F("6. Encender fila especifica"));
  Serial.println(F("7. Encender columna especifica"));
  Serial.println(F("8. Encender todo (hasta enviar 0)"));
  Serial.println(F("9. Efecto de llenado"));
  Serial.println(F("10. Lluvia y explosion"));
  Serial.println(F("11. Espiral 3D"));
  Serial.println(F("12. Onda diagonal"));
  Serial.println(F("13. Cubos concentricos"));
  Serial.println(F("14. Serpiente 3D"));
  Serial.println(F("15. Tormenta de energia"));
  Serial.println(F("16. Corazones"));
  Serial.println(F("17. Fuegos artificiales"));
  Serial.println(F("18. Ondas de agua"));
  Serial.println(F("19. Aspas giratorias"));
  Serial.println(F("20. Esfera pulsante"));
  Serial.println(F("21. Cubo rebotando"));
  Serial.println(F("0. Apagar todo (interrumpe cualquier patron)"));
  Serial.println(F("================================"));
}

// ==========================================
// LEER NUMERO DESDE SERIAL
// ==========================================

int leerNumero() {
  while (Serial.available() == 0) {
  }

  int numero = Serial.parseInt();

  while (Serial.available() > 0) {
    Serial.read();
  }

  return numero;
}

// ==========================================
// PRUEBA 1: PISOS
// ==========================================

void pruebaPisos() {
  Serial.println(F("Probando pisos..."));
  apagarTodo();

  for (byte piso = 0; piso < 8; piso++) {
    for (byte registro = 0; registro < 8; registro++) {
      columnas[piso][registro] = 0xFF;
    }

    mantenerCubo(500);
    REVISAR_DETENER();

    for (byte registro = 0; registro < 8; registro++) {
      columnas[piso][registro] = 0x00;
    }

    Serial.print(F("Piso: "));
    Serial.println(piso);
  }

  apagarTodo();
}

// ==========================================
// PRUEBA 2: FILAS
// ==========================================

void pruebaFilas() {
  Serial.println(F("Probando filas..."));
  apagarTodo();

  for (byte fila = 0; fila < 8; fila++) {
    for (byte piso = 0; piso < 8; piso++) {
      for (byte registro = 0; registro < 8; registro++) {
        columnas[piso][registro] = (1 << fila);
      }
    }

    mantenerCubo(500);
    REVISAR_DETENER();

    Serial.print(F("Fila: "));
    Serial.println(fila);
  }

  apagarTodo();
}

// ==========================================
// PRUEBA 3: COLUMNAS
// ==========================================

void pruebaColumnas() {
  Serial.println(F("Probando columnas..."));
  apagarTodo();

  for (byte columna = 0; columna < 8; columna++) {
    for (byte piso = 0; piso < 8; piso++) {
      for (byte registro = 0; registro < 8; registro++) {
        columnas[piso][registro] = 0x00;
      }

      columnas[piso][columna] = 0xFF;
    }

    mantenerCubo(500);
    REVISAR_DETENER();

    Serial.print(F("Columna: "));
    Serial.println(columna);
  }

  apagarTodo();
}

// ==========================================
// PRUEBA 4: 512 LED INDIVIDUALES
// ==========================================

void pruebaIndividual() {
  Serial.println(F("Probando los 512 LED..."));
  apagarTodo();

  for (byte piso = 0; piso < 8; piso++) {
    for (byte registro = 0; registro < 8; registro++) {
      for (byte bit = 0; bit < 8; bit++) {
        apagarTodo();
        columnas[piso][registro] = (1 << bit);
        mantenerCubo(100);
        REVISAR_DETENER();
      }
    }
  }

  apagarTodo();
  Serial.println(F("Prueba terminada."));
}

// ==========================================
// PRUEBA 5: PISO ESPECIFICO
// ==========================================

void pruebaPisoEspecifico() {
  Serial.println(F("Introduce el piso (0-7):"));
  int piso = leerNumero();

  if (piso >= 0 && piso <= 7) {
    apagarTodo();

    for (byte registro = 0; registro < 8; registro++) {
      columnas[piso][registro] = 0xFF;
    }

    mantenerCubo(3000);
    apagarTodo();

    Serial.print(F("Piso encendido: "));
    Serial.println(piso);
  } else {
    Serial.println(F("Piso incorrecto."));
  }
}

// ==========================================
// PRUEBA 6: FILA ESPECIFICA
// ==========================================

void pruebaFilaEspecifica() {
  Serial.println(F("Introduce la fila (0-7):"));
  int fila = leerNumero();

  if (fila >= 0 && fila <= 7) {
    apagarTodo();

    for (byte piso = 0; piso < 8; piso++) {
      for (byte registro = 0; registro < 8; registro++) {
        columnas[piso][registro] = (1 << fila);
      }
    }

    mantenerCubo(3000);
    apagarTodo();

    Serial.print(F("Fila seleccionada: "));
    Serial.println(fila);
  } else {
    Serial.println(F("Fila incorrecta."));
  }
}

// ==========================================
// PRUEBA 7: COLUMNA ESPECIFICA
// ==========================================

void pruebaColumnaEspecifica() {
  Serial.println(F("Introduce la columna (0-7):"));
  int columna = leerNumero();

  if (columna >= 0 && columna <= 7) {
    apagarTodo();

    for (byte piso = 0; piso < 8; piso++) {
      columnas[piso][columna] = 0xFF;
    }

    mantenerCubo(3000);
    apagarTodo();

    Serial.print(F("Columna seleccionada: "));
    Serial.println(columna);
  } else {
    Serial.println(F("Columna incorrecta."));
  }
}

// ==========================================
// PRUEBA 8: CUBO COMPLETO (SIN LIMITE DE TIEMPO)
// ==========================================

// Se queda encendido hasta que llegue cualquier comando
// (normalmente 0 = apagar todo).

void pruebaCompleta() {
  Serial.println(F("Cubo encendido. Envia 0 para apagar."));
  apagarTodo();
  encenderTodo();

  while (!detener) {
    mantenerCubo(100);
  }
}

// ==========================================
// PRUEBA 9: LLENADO
// ==========================================

void pruebaLlenado() {
  Serial.println(F("Iniciando efecto de llenado..."));
  apagarTodo();

  for (byte piso = 0; piso < 8; piso++) {
    for (byte registro = 0; registro < 8; registro++) {
      for (byte bit = 0; bit < 8; bit++) {
        columnas[piso][registro] |= (1 << bit);
        mantenerCubo(100);
        REVISAR_DETENER();
      }
    }

    Serial.print(F("Piso completado: "));
    Serial.println(piso);
  }

  mantenerCubo(1000);
  REVISAR_DETENER();
  apagarTodo();
  Serial.println(F("Llenado terminado."));
}

// ==========================================
// EFECTO 10A: LLUVIA
// ==========================================

void efectoLluvia() {
  Serial.println(F("Iniciando lluvia..."));

  const byte cantidadGotas = 20;
  byte gotas[cantidadGotas][3];

  for (byte i = 0; i < cantidadGotas; i++) {
    gotas[i][0] = random(0, 8);
    gotas[i][1] = random(0, 8);
    gotas[i][2] = random(0, 8);
  }

  for (byte frame = 0; frame < 70; frame++) {
    limpiarMatriz();

    for (byte i = 0; i < cantidadGotas; i++) {
      byte x = gotas[i][0];
      byte y = gotas[i][1];
      byte z = gotas[i][2];

      encenderLED(x, y, z);

      if (z < 7) {
        encenderLED(x, y, z + 1);
      }

      if (z == 0) {
        gotas[i][0] = random(0, 8);
        gotas[i][1] = random(0, 8);
        gotas[i][2] = 7;
      } else {
        gotas[i][2]--;
      }
    }

    mantenerCubo(70);
    REVISAR_DETENER();
  }
}

// ==========================================
// EFECTO 10B: EXPLOSION
// ==========================================

void efectoExplosion() {
  Serial.println(F("Iniciando explosion..."));

  const byte centroX = 3;
  const byte centroY = 3;
  const byte centroZ = 3;

  for (byte radio = 0; radio <= 12; radio++) {
    limpiarMatriz();

    for (byte z = 0; z < 8; z++) {
      for (byte y = 0; y < 8; y++) {
        for (byte x = 0; x < 8; x++) {
          int distancia =
            abs((int)x - centroX) +
            abs((int)y - centroY) +
            abs((int)z - centroZ);

          if (distancia == radio) {
            encenderLED(x, y, z);
          }
        }
      }
    }

    mantenerCubo(100);
    REVISAR_DETENER();
  }

  encenderTodo();
  mantenerCubo(250);
  REVISAR_DETENER();

  for (int radio = 12; radio >= 0; radio--) {
    limpiarMatriz();

    for (byte z = 0; z < 8; z++) {
      for (byte y = 0; y < 8; y++) {
        for (byte x = 0; x < 8; x++) {
          int distancia =
            abs((int)x - centroX) +
            abs((int)y - centroY) +
            abs((int)z - centroZ);

          if (distancia >= radio) {
            encenderLED(x, y, z);
          }
        }
      }
    }

    mantenerCubo(80);
    REVISAR_DETENER();
  }

  apagarTodo();
}

// ==========================================
// MODO 10: LLUVIA Y EXPLOSION
// ==========================================

void pruebaEfectoEspecial() {
  Serial.println(F("LLUVIA Y EXPLOSION"));
  apagarTodo();

  efectoLluvia();
  REVISAR_DETENER();
  mantenerCubo(300);
  REVISAR_DETENER();

  efectoExplosion();
  REVISAR_DETENER();
  mantenerCubo(300);
  REVISAR_DETENER();

  efectoLluvia();
  REVISAR_DETENER();
  apagarTodo();

  Serial.println(F("Efecto terminado."));
}

// ==========================================
// EFECTO 11: ESPIRAL 3D
// ==========================================

void obtenerPuntoPerimetro(byte posicion, byte &x, byte &y) {
  posicion %= 28;

  if (posicion < 7) {
    x = posicion;
    y = 0;
  } else if (posicion < 14) {
    x = 7;
    y = posicion - 7;
  } else if (posicion < 21) {
    x = 21 - posicion;
    y = 7;
  } else {
    x = 0;
    y = 28 - posicion;
  }
}

void efectoEspiral3D() {
  Serial.println(F("Efecto 11: Espiral 3D"));

  const byte longitudEstela = 18;

  for (int paso = 0; paso < 224; paso++) {
    limpiarMatriz();

    for (byte cola = 0; cola < longitudEstela; cola++) {
      int posicion = paso - cola;

      if (posicion >= 0) {
        byte x, y;
        obtenerPuntoPerimetro(posicion / 2, x, y);
        byte z = (posicion / 7) % 8;
        encenderLED(x, y, z);
      }
    }

    mantenerCubo(55);
    REVISAR_DETENER();
  }

  apagarTodo();
}

// ==========================================
// EFECTO 12: ONDA DIAGONAL
// ==========================================

void efectoOndaDiagonal() {
  Serial.println(F("Efecto 12: Onda diagonal"));

  for (byte vuelta = 0; vuelta < 3; vuelta++) {
    for (int fase = 0; fase <= 21; fase++) {
      limpiarMatriz();

      for (byte z = 0; z < 8; z++) {
        for (byte y = 0; y < 8; y++) {
          for (byte x = 0; x < 8; x++) {
            int posicion = x + y + z;

            if (posicion == fase ||
                posicion == fase - 1 ||
                posicion == fase - 2) {
              encenderLED(x, y, z);
            }
          }
        }
      }

      mantenerCubo(65);
      REVISAR_DETENER();
    }

    for (int fase = 21; fase >= 0; fase--) {
      limpiarMatriz();

      for (byte z = 0; z < 8; z++) {
        for (byte y = 0; y < 8; y++) {
          for (byte x = 0; x < 8; x++) {
            int posicion = x + y + z;

            if (posicion == fase ||
                posicion == fase + 1 ||
                posicion == fase + 2) {
              encenderLED(x, y, z);
            }
          }
        }
      }

      mantenerCubo(65);
      REVISAR_DETENER();
    }
  }

  apagarTodo();
}

// ==========================================
// EFECTO 13: CUBOS CONCENTRICOS
// ==========================================

void efectoCubosConcentricos() {
  Serial.println(F("Efecto 13: Cubos concentricos"));

  for (byte repeticion = 0; repeticion < 4; repeticion++) {
    for (int radio = 0; radio <= 3; radio++) {
      limpiarMatriz();

      for (byte z = 0; z < 8; z++) {
        for (byte y = 0; y < 8; y++) {
          for (byte x = 0; x < 8; x++) {
            int dx = abs((int)x - 3);
            int dy = abs((int)y - 3);
            int dz = abs((int)z - 3);

            int distancia = max(dx, max(dy, dz));

            if (distancia == radio ||
                distancia == radio + 1) {
              encenderLED(x, y, z);
            }
          }
        }
      }

      mantenerCubo(180);
      REVISAR_DETENER();
    }

    for (int radio = 3; radio >= 0; radio--) {
      limpiarMatriz();

      for (byte z = 0; z < 8; z++) {
        for (byte y = 0; y < 8; y++) {
          for (byte x = 0; x < 8; x++) {
            int dx = abs((int)x - 3);
            int dy = abs((int)y - 3);
            int dz = abs((int)z - 3);

            int distancia = max(dx, max(dy, dz));

            if (distancia == radio ||
                distancia == radio + 1) {
              encenderLED(x, y, z);
            }
          }
        }
      }

      mantenerCubo(180);
      REVISAR_DETENER();
    }
  }

  apagarTodo();
}

// ==========================================
// EFECTO 14: SERPIENTE 3D
// ==========================================

void efectoSerpiente3D() {
  Serial.println(F("Efecto 14: Serpiente 3D"));

  const byte largo = 22;
  byte serpiente[largo][3];

  byte x = 3;
  byte y = 3;
  byte z = 3;

  for (byte i = 0; i < largo; i++) {
    serpiente[i][0] = x;
    serpiente[i][1] = y;
    serpiente[i][2] = z;
  }

  for (byte paso = 0; paso < 180; paso++) {
    // Desplazar las posiciones de la cola
    for (int i = largo - 1; i > 0; i--) {
      serpiente[i][0] = serpiente[i - 1][0];
      serpiente[i][1] = serpiente[i - 1][1];
      serpiente[i][2] = serpiente[i - 1][2];
    }

    // Elegir un nuevo movimiento
    byte direccion = random(0, 6);

    if (direccion == 0 && x < 7) x++;
    if (direccion == 1 && x > 0) x--;
    if (direccion == 2 && y < 7) y++;
    if (direccion == 3 && y > 0) y--;
    if (direccion == 4 && z < 7) z++;
    if (direccion == 5 && z > 0) z--;

    serpiente[0][0] = x;
    serpiente[0][1] = y;
    serpiente[0][2] = z;

    limpiarMatriz();

    for (byte i = 0; i < largo; i++) {
      encenderLED(serpiente[i][0], serpiente[i][1], serpiente[i][2]);
    }

    mantenerCubo(75);
    REVISAR_DETENER();
  }

  apagarTodo();
}

// ==========================================
// EFECTO 15: TORMENTA DE ENERGIA
// ==========================================

void efectoTormentaEnergia() {
  Serial.println(F("Efecto 15: Tormenta de energia"));

  for (byte evento = 0; evento < 28; evento++) {
    byte centroX = random(0, 8);
    byte centroY = random(0, 8);
    byte centroZ = random(0, 8);

    // Destello inicial
    encenderTodo();
    mantenerCubo(35);
    REVISAR_DETENER();
    limpiarMatriz();

    // Descarga alrededor de un punto aleatorio
    for (byte radio = 0; radio < 4; radio++) {
      limpiarMatriz();

      for (byte z = 0; z < 8; z++) {
        for (byte y = 0; y < 8; y++) {
          for (byte x = 0; x < 8; x++) {
            int distancia =
              abs((int)x - centroX) +
              abs((int)y - centroY) +
              abs((int)z - centroZ);

            if (distancia == radio ||
                distancia == radio + 1) {
              encenderLED(x, y, z);
            }
          }
        }
      }

      mantenerCubo(65);
      REVISAR_DETENER();
    }

    // Pequenos relampagos aleatorios
    for (byte chispa = 0; chispa < 5; chispa++) {
      limpiarMatriz();

      for (byte led = 0; led < 45; led++) {
        encenderLED(random(0, 8), random(0, 8), random(0, 8));
      }

      mantenerCubo(45);
      REVISAR_DETENER();
    }

    limpiarMatriz();
    mantenerCubo(30);
    REVISAR_DETENER();
  }

  apagarTodo();
}

// ==========================================
// EFECTO 16: CORAZONES
// ==========================================

// Dibuja el corazon extruido entre los planos y0 e y1
void dibujarCorazonVolumen(byte y0, byte y1) {
  for (byte y = y0; y <= y1; y++) {
    for (byte z = 0; z < 8; z++) {
      columnas[z][y] |= corazon[z];
    }
  }
}

// Dibuja el corazon plano girando alrededor del eje vertical
void dibujarCorazonGirado(float angulo) {
  float c = cos(angulo);
  float s = sin(angulo);

  for (byte z = 0; z < 8; z++) {
    for (byte u = 0; u < 8; u++) {
      if (corazon[z] & (1 << u)) {
        float d = u - 3.5;
        byte x = (byte)(3.5 + d * c + 0.5);
        byte y = (byte)(3.5 + d * s + 0.5);
        encenderLED(x, y, z);
      }
    }
  }
}

void efectoCorazones() {
  Serial.println(F("Efecto 16: Corazones"));

  // 1) Un corazon atraviesa el cubo de atras hacia adelante y regresa
  for (int i = 0; i < 14; i++) {
    byte y = (i < 8) ? i : 14 - i;
    limpiarMatriz();
    dibujarCorazonVolumen(y, y);
    mantenerCubo(90);
    REVISAR_DETENER();
  }

  // 2) Corazon girando (2 vueltas)
  for (int paso = 0; paso < 48; paso++) {
    limpiarMatriz();
    dibujarCorazonGirado(paso * 0.2618);
    mantenerCubo(60);
    REVISAR_DETENER();
  }

  // 3) Corazon 3D latiendo
  const byte grosores[7] = {2, 4, 6, 8, 6, 4, 2};

  for (byte latido = 0; latido < 4; latido++) {
    for (byte i = 0; i < 7; i++) {
      byte g = grosores[i];
      byte y0 = 4 - g / 2;
      limpiarMatriz();
      dibujarCorazonVolumen(y0, y0 + g - 1);
      mantenerCubo(80);
      REVISAR_DETENER();
    }
  }

  apagarTodo();
}

// ==========================================
// EFECTO 17: FUEGOS ARTIFICIALES
// ==========================================

// Cascara esferica de radio r alrededor de (cx, cy, cz)
bool enCascara(int x, int y, int z, int cx, int cy, int cz, int r) {
  int d2 = (x - cx) * (x - cx) + (y - cy) * (y - cy) + (z - cz) * (z - cz);
  return d2 > r * r - r && d2 <= r * r + r;
}

void efectoFuegosArtificiales() {
  Serial.println(F("Efecto 17: Fuegos artificiales"));

  for (byte cohete = 0; cohete < 5; cohete++) {
    int cx = random(1, 7);
    int cy = random(1, 7);
    int cz = random(4, 7);

    // Subida del cohete
    for (int z = 0; z <= cz; z++) {
      limpiarMatriz();
      encenderLED(cx, cy, z);
      if (z > 0) encenderLED(cx, cy, z - 1);
      mantenerCubo(55);
      REVISAR_DETENER();
    }

    // Explosion: la cascara crece
    for (int r = 1; r <= 4; r++) {
      limpiarMatriz();

      for (byte z = 0; z < 8; z++) {
        for (byte y = 0; y < 8; y++) {
          for (byte x = 0; x < 8; x++) {
            if (enCascara(x, y, z, cx, cy, cz, r)) {
              encenderLED(x, y, z);
            }
          }
        }
      }

      mantenerCubo(90);
      REVISAR_DETENER();
    }

    // Chispas que caen
    for (int caida = 1; caida <= 5; caida++) {
      limpiarMatriz();

      for (byte z = 0; z < 8; z++) {
        for (byte y = 0; y < 8; y++) {
          for (byte x = 0; x < 8; x++) {
            if (z - caida >= 0 &&
                enCascara(x, y, z, cx, cy, cz, 4) &&
                random(0, 3) != 0) {
              encenderLED(x, y, z - caida);
            }
          }
        }
      }

      mantenerCubo(90);
      REVISAR_DETENER();
    }

    limpiarMatriz();
    mantenerCubo(150);
    REVISAR_DETENER();
  }

  apagarTodo();
}

// ==========================================
// EFECTO 18: ONDAS DE AGUA
// ==========================================

void efectoOndas() {
  Serial.println(F("Efecto 18: Ondas de agua"));

  for (int t = 0; t < 90; t++) {
    limpiarMatriz();
    float fase = t * 0.35;

    for (byte y = 0; y < 8; y++) {
      for (byte x = 0; x < 8; x++) {
        float dx = x - 3.5;
        float dy = y - 3.5;
        float distancia = sqrt(dx * dx + dy * dy);
        float altura = 3.5 + 3.5 * sin(distancia * 1.1 - fase);
        encenderLED(x, y, (byte)(altura + 0.5));
      }
    }

    mantenerCubo(60);
    REVISAR_DETENER();
  }

  apagarTodo();
}

// ==========================================
// EFECTO 19: ASPAS GIRATORIAS
// ==========================================

// Plano vertical que gira; con torsion cada piso gira un poco mas
void dibujarPlanoGirado(float angulo, float torsion) {
  for (byte z = 0; z < 8; z++) {
    float a = angulo + z * torsion;
    float c = cos(a);
    float s = sin(a);

    for (int i = -7; i <= 7; i++) {
      float d = i * 0.5;
      byte x = (byte)(3.5 + d * c + 0.5);
      byte y = (byte)(3.5 + d * s + 0.5);
      encenderLED(x, y, z);
    }
  }
}

void efectoAspas() {
  Serial.println(F("Efecto 19: Aspas giratorias"));

  // Plano recto girando
  for (int paso = 0; paso < 36; paso++) {
    limpiarMatriz();
    dibujarPlanoGirado(paso * 0.2618, 0);
    mantenerCubo(60);
    REVISAR_DETENER();
  }

  // Plano retorcido girando
  for (int paso = 0; paso < 36; paso++) {
    limpiarMatriz();
    dibujarPlanoGirado(paso * 0.2618, 0.35);
    mantenerCubo(60);
    REVISAR_DETENER();
  }

  apagarTodo();
}

// ==========================================
// EFECTO 20: ESFERA PULSANTE
// ==========================================

// R en medios LED (1 a 12). Usa coordenadas centradas (2x - 7).
void dibujarEsfera(int R) {
  limpiarMatriz();

  int minimo = (R - 1) * (R - 1);
  int maximo = (R + 1) * (R + 1);

  for (byte z = 0; z < 8; z++) {
    for (byte y = 0; y < 8; y++) {
      for (byte x = 0; x < 8; x++) {
        int dx = 2 * x - 7;
        int dy = 2 * y - 7;
        int dz = 2 * z - 7;
        int d2 = dx * dx + dy * dy + dz * dz;

        if (d2 >= minimo && d2 <= maximo) {
          encenderLED(x, y, z);
        }
      }
    }
  }
}

void efectoEsfera() {
  Serial.println(F("Efecto 20: Esfera pulsante"));

  for (byte repeticion = 0; repeticion < 3; repeticion++) {
    for (int R = 1; R <= 12; R++) {
      dibujarEsfera(R);
      mantenerCubo(50);
      REVISAR_DETENER();
    }

    for (int R = 11; R >= 2; R--) {
      dibujarEsfera(R);
      mantenerCubo(50);
      REVISAR_DETENER();
    }
  }

  apagarTodo();
}

// ==========================================
// EFECTO 21: CUBO REBOTANDO
// ==========================================

void efectoCuboRebotando() {
  Serial.println(F("Efecto 21: Cubo rebotando"));

  int px = 0, py = 2, pz = 4;
  int vx = 1, vy = 1, vz = -1;

  for (int paso = 0; paso < 130; paso++) {
    limpiarMatriz();

    for (byte dz = 0; dz < 2; dz++) {
      for (byte dy = 0; dy < 2; dy++) {
        for (byte dx = 0; dx < 2; dx++) {
          encenderLED(px + dx, py + dy, pz + dz);
        }
      }
    }

    mantenerCubo(70);
    REVISAR_DETENER();

    // Cada eje se mueve a distinta frecuencia para que
    // la trayectoria no sea siempre la misma diagonal
    px += vx;
    if (px <= 0 || px >= 6) vx = -vx;

    if (paso % 3 != 0) {
      py += vy;
      if (py <= 0 || py >= 6) vy = -vy;
    }

    if (paso % 2 == 0) {
      pz += vz;
      if (pz <= 0 || pz >= 6) vz = -vz;
    }
  }

  apagarTodo();
}

// ==========================================
// SETUP
// ==========================================

void setup() {
  Serial.begin(9600);
  randomSeed(analogRead(A0));

  pinMode(dataPin, OUTPUT);
  pinMode(clockPin, OUTPUT);
  pinMode(latchPin, OUTPUT);

  for (byte i = 0; i < 8; i++) {
    pinMode(pinesPisos[i], OUTPUT);
  }

  apagarTodo();

  Serial.println(F("Cubo LED inicializado."));
  mostrarMenu();
}

// ==========================================
// LOOP
// ==========================================

void loop() {
  descartarEspacios();

  if (Serial.available() > 0) {
    int opcion = leerNumero();

    // Nuevo comando: se limpia la bandera de interrupcion
    detener = false;

    switch (opcion) {
      case 1:  pruebaPisos();             break;
      case 2:  pruebaFilas();             break;
      case 3:  pruebaColumnas();          break;
      case 4:  pruebaIndividual();        break;
      case 5:  pruebaPisoEspecifico();    break;
      case 6:  pruebaFilaEspecifica();    break;
      case 7:  pruebaColumnaEspecifica(); break;
      case 8:  pruebaCompleta();          break;
      case 9:  pruebaLlenado();           break;
      case 10: pruebaEfectoEspecial();    break;
      case 11: efectoEspiral3D();         break;
      case 12: efectoOndaDiagonal();      break;
      case 13: efectoCubosConcentricos(); break;
      case 14: efectoSerpiente3D();       break;
      case 15: efectoTormentaEnergia();   break;
      case 16: efectoCorazones();         break;
      case 17: efectoFuegosArtificiales(); break;
      case 18: efectoOndas();             break;
      case 19: efectoAspas();             break;
      case 20: efectoEsfera();            break;
      case 21: efectoCuboRebotando();     break;

      case 0:
        apagarTodo();
        Serial.println(F("Cubo apagado."));
        return;

      default:
        Serial.println(F("Opcion no valida."));
        mostrarMenu();
        return;
    }

    // Si el patron fue interrumpido, dejar el cubo apagado.
    // El comando que lo interrumpio sigue en el buffer y se
    // ejecuta en la siguiente vuelta del loop.
    apagarTodo();

    if (detener) {
      Serial.println(F("Interrumpido."));
    } else {
      Serial.println(F("Listo."));
    }
  }
}