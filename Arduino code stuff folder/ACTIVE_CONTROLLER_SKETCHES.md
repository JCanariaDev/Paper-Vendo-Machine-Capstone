# Active controller sketches

Use these three folders as the current three-controller firmware set:

| Controller | Folder and sketch | Mega communication |
| --- | --- | --- |
| Master controller | `main_mega/main_mega.ino` | — |
| Paper controller | `main_uno_paper/main_uno_paper.ino` | Serial2 at 9600: Mega D16/TX2 -> Uno D0/RX; Mega D17/RX2 <- Uno D1/TX |
| Ballpen controller | `main_uno_ballpen/main_uno_ballpen.ino` | Serial3 at 9600: Mega D14/TX3 -> Uno D0/RX; Mega D15/RX3 <- Uno D1/TX |

Connect Mega GND, Paper Uno GND, and Ballpen Uno GND together. The UART lines are crossed: TX connects to RX and RX connects to TX.

The Mega source in `main_mega` contains the three-controller integration: paper commands use `UNO_SERIAL` (Serial2), ballpen commands use `BALLPEN_SERIAL` (Serial3), and the hopper is assigned to Mega D22/D23. This submission copy keeps the current controller sketches and omits the historical backup folders.

Before uploading either Uno sketch over USB, disconnect its D0/D1 wires to the Mega if the Arduino IDE cannot upload reliably. Reconnect them afterward.
