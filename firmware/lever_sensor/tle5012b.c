/* tle5012b.c -- see tle5012b.h for the wiring and the data sheet page each number comes from. */
#include "tle5012b.h"

uint8_t tle5012b_crc8(const uint8_t *p, uint8_t n)
{
    uint8_t c = 0xFF;

    while (n--) {
        c ^= *p++;
        for (uint8_t b = 0; b < 8; b++)
            c = (c & 0x80) ? (uint8_t)((c << 1) ^ 0x1D) : (uint8_t)(c << 1);
    }
    return (uint8_t)~c;
}

#ifndef TLE5012B_NATIVE
#include "ch32v20x.h"

#define CS_LO() (GPIOA->BCR = GPIO_Pin_4)
#define CS_HI() (GPIOA->BSHR = GPIO_Pin_4)

#define CMD_READ      0x8000u
#define LOCK_CFG      0x5000u            /* 1010: registers 0x05..0x11 */
#define REG(a)        ((uint16_t)(a) << 4)
#define REG_STAT      0x00
#define REG_AVAL      0x02
#define REG_MOD_2     0x08
#define MOD_2_AUTOCAL 0x0003u

#define SAFE_NO_ERR   0x4000u
#define SAFE_VALID    0x1000u
#define SAFE_ACCESS   0x2000u            /* low: wrong address or wrong lock */

static uint16_t last_angle, crc_errors;

static uint16_t word(uint16_t out)
{
    while (!(SPI1->STATR & SPI_I2S_FLAG_TXE))
        ;
    SPI1->DATAR = out;
    while (!(SPI1->STATR & SPI_I2S_FLAG_RXNE))
        ;
    return SPI1->DATAR;
}

static void cs_off(void)
{
    while (SPI1->STATR & SPI_I2S_FLAG_BSY)
        ;
    CS_HI();
    /* 600 ns high before the next transfer (p.29): 29 cycles at 48 MHz */
    for (volatile uint8_t i = 0; i < 12; i++)
        ;
}

/* Read one register. Returns 1 and fills *data and *safety when the CRC agrees. While the
 * sensor answers, the MCU sends ones: through R19 that is a weak pull, not a fight. Word by
 * word, so the gap between the command and the answer is far over the 130 ns of p.29. */
static uint8_t read_reg(uint16_t lock, uint8_t reg, uint16_t *data, uint16_t *safety)
{
    uint16_t cmd = CMD_READ | lock | REG(reg) | 1;
    uint16_t d, s;
    uint8_t b[4];

    CS_LO();
    word(cmd);
    d = word(0xFFFF);
    s = word(0xFFFF);
    cs_off();

    b[0] = cmd >> 8; b[1] = (uint8_t)cmd; b[2] = d >> 8; b[3] = (uint8_t)d;
    if (tle5012b_crc8(b, 4) != (uint8_t)s) {
        if (crc_errors != 0xFFFF) crc_errors++;
        return 0;
    }
    *data = d;
    *safety = s;
    return 1;
}

static void write_reg(uint16_t lock, uint8_t reg, uint16_t v)
{
    CS_LO();
    word(lock | REG(reg) | 1);
    word(v);
    word(0xFFFF);                        /* the sensor's safety word; the read-back checks the write */
    cs_off();
}

void tle5012b_init(void)
{
    GPIO_InitTypeDef g = {0};
    SPI_InitTypeDef s = {0};
    uint16_t v, safe;

    RCC_APB2PeriphClockCmd(RCC_APB2Periph_GPIOA | RCC_APB2Periph_SPI1, ENABLE);

    /* CSQ high BEFORE the pin is an output, so it never glitches low and starts a transfer */
    CS_HI();
    g.GPIO_Pin = GPIO_Pin_4;
    g.GPIO_Mode = GPIO_Mode_Out_PP;
    g.GPIO_Speed = GPIO_Speed_10MHz;
    GPIO_Init(GPIOA, &g);

    g.GPIO_Pin = GPIO_Pin_5 | GPIO_Pin_7;           /* SCK, MOSI (to DATA through R19) */
    g.GPIO_Mode = GPIO_Mode_AF_PP;
    GPIO_Init(GPIOA, &g);
    g.GPIO_Pin = GPIO_Pin_6;                        /* MISO: DATA itself */
    g.GPIO_Mode = GPIO_Mode_IN_FLOATING;
    GPIO_Init(GPIOA, &g);

    /* Mode 1 (CPOL 0, CPHA 1): out on the rising edge, read on the falling one (p.33). /16 at
     * a 48 MHz PCLK2 is 3 MHz against the part's 8: R19 and the two pins' capacitance make
     * about 35 ns of time constant on the command, and 167 ns of half period is five of them. */
    s.SPI_Direction = SPI_Direction_2Lines_FullDuplex;
    s.SPI_Mode = SPI_Mode_Master;
    s.SPI_DataSize = SPI_DataSize_16b;
    s.SPI_CPOL = SPI_CPOL_Low;
    s.SPI_CPHA = SPI_CPHA_2Edge;
    s.SPI_NSS = SPI_NSS_Soft;
    s.SPI_BaudRatePrescaler = SPI_BaudRatePrescaler_16;
    s.SPI_FirstBit = SPI_FirstBit_MSB;
    s.SPI_CRCPolynomial = 7;
    SPI_Init(SPI1, &s);
    SPI_Cmd(SPI1, ENABLE);

    /* Autocalibration off (see the header). Writes are refused during the 7 ms power-on time
     * (p.19, note 4): the caller's clock and watchdog start take longer than that, and if the
     * write did not take, the read-back differs and it is tried again, three times at most. */
    uint16_t lock = LOCK_CFG;
    for (uint8_t i = 0; i < 4; i++) {
        if (!read_reg(lock, REG_MOD_2, &v, &safe)) continue;
        if (!(safe & SAFE_ACCESS)) {            /* refused: Infineon's library reads with lock 0000 */
            lock = 0;
            read_reg(0, REG_STAT, &v, &safe);   /* the error bit stays low until STAT is read (p.32) */
            continue;
        }
        if (!(v & MOD_2_AUTOCAL)) break;
        write_reg(LOCK_CFG, REG_MOD_2, v & (uint16_t)~MOD_2_AUTOCAL);
    }
}

uint16_t tle5012b_angle(void)
{
    uint16_t d, safe;

    if (read_reg(0, REG_AVAL, &d, &safe))
        last_angle = (d & 0x7FFF) >> 1;
    return last_angle;
}

uint8_t tle5012b_field(void)
{
    uint16_t d, safe;

    if (!read_reg(0, REG_STAT, &d, &safe)) return 0;    /* a bad transfer is not a field fault */
    return ((safe & SAFE_NO_ERR) && (safe & SAFE_VALID)) ? 0 : TLE_FAULT;
}

uint16_t tle5012b_crc_errors(void)
{
    return crc_errors;
}
#endif
