/* tle5012b.h -- the lever board's angle sensor, Infineon TLE5012B E1000, on SPI1
 * (elec/lever_sensor.py, since 2026-12-03; it replaced the MA730, see that file's header).
 *
 * Wiring (lever_sensor U2 = CH32V203C8T6, U4 = TLE5012B):
 *   PA5 SPI1_SCK  -> SCK (2)        PA6 SPI1_MISO <- DATA (4)
 *   PA7 SPI1_MOSI -> R19 2k2 -> DATA (4)            PA4 GPIO -> CSQ (3)
 * One bidirectional DATA line (SSC): the MCU talks through R19 and listens direct, so when the
 * sensor drives the line the MCU's own output only pushes 1.5 mA against it.
 *
 * Off Infineon's TLE5012B data sheet rev 2.0 (2014-02):
 *   p.29  table 4-13: 8 Mbit/s at most, CSQ setup / hold 105 ns, CSQ high 600 ns between
 *         transfers, 130 ns between the command and the sensor's answer (twr_delay)
 *   p.31  command word: RW(15) LOCK(14:11) UPD(10) ADDR(9:4) ND(3:0); lock 0000 for registers
 *         0x00..0x04 and 1010 for 0x05..0x11
 *   p.32  safety word: 15 no reset, 14 no system error, 13 no access error, 12 angle valid,
 *         11:8 sensor number, 7:0 CRC. A low status bit stays low until STAT (0x00) is read
 *   p.33  MSB first; data changes on SCK's rising edge and is read on its falling edge
 *   p.34  CRC-8 SAE J1850 (x8+x4+x3+x2+1, seed 0xFF, inverted) over every byte of the transfer,
 *         the command included
 *   p.46  the E1000 leaves the factory with autocalibration mode 1 ON. It needs 1.5 revolutions
 *         to work and a lever never turns that far, so tle5012b_init() turns it off; the
 *         registers are RAM, so that is done at every start.
 * THE REGISTERS are not in the data sheet. They are read off Infineon's own library
 * (github.com/Infineon/TLE5012-Magnetic-Angle-Sensor v3.1.0, src/corelib), 2026-12-03:
 *   tle5012b_reg.hpp  enum Addr_t: REG_STAT 0x0000, REG_AVAL 0x0020, REG_MOD_2 0x0080 (the
 *                     address already shifted into the command word's bits 9:4)
 *   tle5012b_reg.cpp  bitFields[]: AVAL ANGVAL 0x7FFF (14:0), RDAV 0x8000; MOD_2 AUTOCAL 0x3
 *                     (1:0, 0 = off), PREDICT 0x4, ANGDIR 0x8, ANGRANGE 0x7FF0
 *   TLE5012b.cpp      crc8(): seed 0xFF, polynomial 0x1D, inverted, over the command word and
 *                     the data words, compared with the safety word's low byte -- as p.34
 *   tle5012b_util.hpp READ_SENSOR 0x8000, WRITE_SENSOR 0x5000 (= write with lock 1010)
 * ONE DIFFERENCE: that library READS the configuration registers with lock 0000, where p.31
 * asks for 1010. tle5012b_init() reads MOD_2 with 1010 and, if the safety word reports an
 * access error (bit 13 low), again with 0000.
 * Infineon's register manual itself was not reachable with tools/datasheet.py (LCSC carries
 * only the data sheet), so there are no manual page numbers here.
 * ⚠ NOT COMPILED AND NOT RUN ON A PART: no RISC-V toolchain on the machine it was written on.
 *
 * Zero and direction live in the MCU (lever.c), as they did for the MA730.
 */
#ifndef TLE5012B_H
#define TLE5012B_H

#include <stdint.h>

#define TLE_FAULT   0x40     /* lever_field()'s "field / sensor fault" bit (was the MA730's MGL) */

void tle5012b_init(void);            /* SPI1 + PA4, mode 1, 3 MHz at a 48 MHz PCLK2; autocal off */
/* 0 .. 16383 for one turn: the part's 15 bits less the lowest, so lever.c and its saved
 * calibrations keep the MA730's scale. On a CRC error the last good value is returned. */
uint16_t tle5012b_angle(void);
/* TLE_FAULT when the sensor reports a system error or an invalid angle (field out of range,
 * supply, self-test), else 0. Reads STAT, which is also what clears a latched error. */
uint8_t tle5012b_field(void);
uint16_t tle5012b_crc_errors(void);  /* transfers thrown away since start */

uint8_t tle5012b_crc8(const uint8_t *p, uint8_t n);   /* exposed for the native test */

#endif
