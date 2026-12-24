/**
 * Marlin 3D Printer Firmware
 * Copyright (c) 2020 MarlinFirmware [https://github.com/MarlinFirmware/Marlin]
 *
 * Based on Sprinter and grbl.
 * Copyright (c) 2011 Camiel Gubbels / Erik van der Zalm
 *
 * This program is free software: you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation, either version 3 of the License, or
 * (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with this program.  If not, see <https://www.gnu.org/licenses/>.
 *
 */

#include "../../inc/MarlinConfig.h"

#if ENABLED(DIRECT_PIN_CONTROL)

#include "../gcode.h"

#if HAS_FAN
  #include "../../module/temperature.h"
#endif

#if ENABLED(UV_LID_INTERLOCK)
  #include "../../feature/uv_interlock.h"
#endif

#if ENABLED(RMR_MOTOR_POWER_REQUIRED)
  #include "../../feature/motor_power.h"
#endif

#ifdef MAPLE_STM32F1
  // these are enums on the F1...
  #define INPUT_PULLDOWN INPUT_PULLDOWN
  #define INPUT_ANALOG INPUT_ANALOG
  #define OUTPUT_OPEN_DRAIN OUTPUT_OPEN_DRAIN
#endif

bool pin_is_protected(const pin_t pin);

void protected_pin_err() {
  SERIAL_ERROR_MSG(STR_ERR_PROTECTED_PIN);
}

/**
 * M42: Change pin status via G-Code
 *
 *  P<pin>  Pin number (LED if omitted)
 *          For LPC1768 specify pin P1_02 as M42 P102,
 *                                  P1_20 as M42 P120, etc.
 *
 *  S<byte> Pin status from 0 - 255
 *  I       Flag to ignore Marlin's pin protection
 *
 *  T<mode> Pin mode: 0=INPUT  1=OUTPUT  2=INPUT_PULLUP  3=INPUT_PULLDOWN
 *                    4=INPUT_ANALOG  5=OUTPUT_OPEN_DRAIN
 */
void GcodeSuite::M42() {
  const int pin_index = PARSED_PIN_INDEX('P', GET_PIN_MAP_INDEX(LED_PIN));
  if (pin_index < 0) return;

  const pin_t pin = GET_PIN_MAP_PIN(pin_index);

  if (!parser.boolval('I') && pin_is_protected(pin)) return protected_pin_err();

  #if ENABLED(RMR_MOTOR_POWER_REQUIRED)
    // RMR (#569): without motor power the lamp pin takes only its OFF level. S2..254 are a PWM duty and
    // light the lamp, and so can T2 (the pull-up on a floating relay input), so ahead of the T switch.
    if (pin == UV_LAMP_PIN && !motor_power::ok()) {
      const bool level = parser.seenval('S'), off = level && parser.value_byte() == UV_LAMP_OFF_LEVEL,
                 mode = parser.seenval('T'), output = !mode || parser.value_byte() == 1;
      if ((level || mode) && !(off && output)) {
        SERIAL_ECHO_MSG("UV refused: " RMR_NO_POWER_WHY);
        return;
      }
    }
  #endif

  bool avoidWrite = false;
  if (parser.seenval('T')) {
    switch (parser.value_byte()) {
      case 0: pinMode(pin, INPUT); avoidWrite = true; break;
      case 1: pinMode(pin, OUTPUT); break;
      case 2: pinMode(pin, INPUT_PULLUP); avoidWrite = true; break;
      #ifdef INPUT_PULLDOWN
        case 3: pinMode(pin, INPUT_PULLDOWN); avoidWrite = true; break;
      #endif
      #ifdef INPUT_ANALOG
        case 4: pinMode(pin, INPUT_ANALOG); avoidWrite = true; break;
      #endif
      #ifdef OUTPUT_OPEN_DRAIN
        case 5: pinMode(pin, OUTPUT_OPEN_DRAIN); break;
      #endif
      default: SERIAL_ECHOLNPGM("Invalid Pin Mode"); return;
    }
  }

  if (!parser.seenval('S')) return;
  const byte pin_status = parser.value_byte();

  #if ENABLED(UV_LID_INTERLOCK)
    // UV lamp lid interlock: refuse to energize UV with the lid open, and record the
    // commanded state so the idle() task can cut UV if the lid opens mid-cure.
    if (pin == UV_LAMP_PIN) {
      const bool want_uv_on = (pin_status == UV_LAMP_ON_VALUE);
      if (want_uv_on && !uv_interlock::permit_uv_on()) {
        SERIAL_ECHO_MSG("UV inhibited: lid open (interlock)");
        return;
      }
      uv_interlock::note_uv(want_uv_on);
    }
  #endif

  #if HAS_FAN
    switch (pin) {
      #define _CASE(N) case FAN##N##_PIN: thermalManager.fan_speed[N] = pin_status; return;
      REPEAT(FAN_COUNT, _CASE)
    }
  #endif

  if (avoidWrite) {
    SERIAL_ECHOLNPGM("?Cannot write to INPUT");
    return;
  }

  // An OUTPUT_OPEN_DRAIN should not be changed to normal OUTPUT (STM32)
  // Use M42 Px T1/5 S0/1 to set the output type and then set value
  #ifndef OUTPUT_OPEN_DRAIN
    pinMode(pin, OUTPUT);
  #endif
  extDigitalWrite(pin, pin_status);

  // For pure digital-high / digital-low writes, skip the PWM path entirely.
  // On AVR, hal.set_pwm_duty() maps to analogWrite(), which hijacks the hardware
  // timer compare unit for the pin. That fights other timer users (e.g. Timer1
  // is Marlin's stepper ISR, Timer0 is millis()) and leaves pin state undefined
  // after the first S1/S0 sequence. STM32 already had this guard; extend it to
  // all architectures so M42 S0/S1 is always a clean digitalWrite.
  if (pin_status <= 1) return;

  #ifdef ARDUINO_ARCH_STM32
    // A simple I/O will be set to 0 by hal.set_pwm_duty()
    if (pin_status <= 1 && !PWM_PIN(pin)) return;
  #endif
  hal.set_pwm_duty(pin, pin_status);
}

#endif // DIRECT_PIN_CONTROL
