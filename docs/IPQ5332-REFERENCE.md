# IPQ5322 / IPQ5332 (Mercusys MR47BE v2) — аппаратный справочник

Сводка адресов, вызовов SMC/SCM, карты памяти, периферии, регистров, флеша и загрузчика для Qualcomm IPQ5322 (семейство IPQ5332 / Miami, `compatible = "qcom,ipq5332"`) на плате Mercusys MR47BE v2 (`AP-MI01.6`).

Все значения сверены по живому устройству, дампу NAND (`W25N01GWZEIG`), стоковому DTB (`fdt@mi01.6`), разборке стокового `nvrammanager` и ядру Linux 6.18.

---

## 1. Общие характеристики платформы

| Параметр | Значение | Примечание |
|---|---|---|
| SoC | Qualcomm IPQ5322 (`IPQ5332LA`) | `cpu_type = 0x51020000`, `JTAG ID = 0x1023d0e1` |
| CPU | 4 × ARM Cortex-A53 (ARMv8-A, 64-bit) | OPP: `1.1 ГГц`, `1.5 ГГц` (`opp-table-cpu`, `nvmem` speed-bin `0xa401d`) |
| Кэш L2 | Единый L2 (unified) | `arm,cortex-a53-pmu`, `psci-1.0` через `smc` |
| ОЗУ | 1024 МиБ DDR4 (SEC K4A8G165WC) | Физический диапазон `0x40000000 – 0x7fffffff` |
| Флеш | SPI-NAND Winbond `W25N01GWZEIG`, 128 МиБ | ID `0xef 0x21ba`, страница 2048 Б, OOB 64 Б, блок (PEB) 128 КиБ, ECC 4 бит / 512 Б |
| Wi-Fi 2.4 ГГц | Встроенный в SoC (Q6 / WCSS, AHB) | `wifi@c000000`, `board_id = 0x12` (18), прошивка `IPQ5332/hw1.0` |
| Wi-Fi 5 + 6 ГГц | Внешний QCN6274 (`pci17cb,1109`) на PCIe1 ×2 | Dual-MAC в одном чипе, `board_id = 0x1015`, прошивка `QCN9274/hw2.0`, WSI MLO |
| Сеть / коммутатор | PPE (`ethernet@3a000000`) + QCA8386 (QCA8084) | 4 × 2.5GBASE-T (`wan`, `lan1..3`), аплинк `2500base-x` на `ppe_port1` (`eth0`) |
| Загрузчик | U-Boot 2016.01 (QSDK, `0:appsbl`) | `machid = 0x8060000` (CDT Platform 8, Major 6 = `MI01.6`), `Secure Boot: Off` |
| TrustZone / TZ | `CRM-TZ.WNS.5.3-00301` | Раздел `0:qsee`, активный `tzapp` в `0x49b00000` |
| UART | J1, 4 пина, 3.3V TTL, `115200 8N1` | `GPIO18` (TX), `GPIO19` (RX), GND (`blsp1_uart0` @ `0x078af000`) |

---

## 2. Карта оперативной памяти (DDR4, 1 ГиБ)

| Физический адрес | Размер | Узел DT / назначение | Флаги | Кто использует |
|---|---|---|---|---|
| `0x40000000` | `0x40000000` (1024 МиБ) | `memory@40000000` | RAM | Вся DDR4 |
| `0x46000000` | — | Рабочий адрес загрузки FIT (`tftpboot` / `bootm`) | RAM | U-Boot (`0x44000000` конфликтует) |
| `0x484f6000` | `0x00007000` (28 КиБ) | `/memreserve/` | reserved | Область загрузчика / TZ |
| `0x49b00000` | `0x00600000` (6 МиБ) | `tzapp@49b00000` | `no-map` | Приложения TrustZone (настраивается SBL1) |
| `0x4a100000` | `0x00400000` (4 МиБ) | `bootloader@4a100000` | `no-map` | U-Boot runtime |
| `0x4a500000` | `0x00100000` (1 МиБ) | `sbl@4a500000` | `no-map` | Secondary Boot Loader (SBL1) |
| `0x4a600000` | `0x00200000` (2 МиБ) | `tz@4a600000` | `no-map` | TrustZone / QSEE (EL3) |
| `0x4a800000` | `0x00100000` (1 МиБ) | `smem@4a800000` | `no-map` | Qualcomm Shared Memory (`hwlock = <&tcsr_mutex 3>`) |
| `0x4a900000` | `0x02300000` (35 МиБ) | `wcss@4a900000` (`q6_region`) | `no-map` | Q6 DSP (Root PD `q6_fw0` + User PD `q6_fw1`) |
| `0x4b500000` | `0x01700000` (23 МиБ) | `host-ddr@4b500000` | `no-map` | Host DDR pool для встроенного `wifi0` |
| `0x4cc00000` | `0x00100000` (1 МиБ) | `m3-dump@4cc00000` | `no-map` | Дамп M3 ядра при аварии |
| `0x4cd00000` | `0x00100000` (1 МиБ) | `q6-etr-dump@4cd00000` | `no-map` | Embedded Trace Router (ETR) буфер Q6 |
| `0x4ce00000` | `0x00500000` (5 МиБ) | `q6-caldb@4ce00000` | `no-map` | Калибровочная БД (coldboot caldb) |
| `0x4db00000` | `0x01200000` (18 МиБ) | `mlo-global-mem@4db00000` | `no-map` | Общая память MLO между IPQ5332 и QCN6274 |
| `0x4ed00000` | `0x03200000` (50 МиБ) | `qcn9274-host-ddr@4ed00000` | `no-map` | Host DDR для QCN6274 (`fw-memory-mode = 1`) |

> Внимание: в стоковом `ipq5332.dtsi` размер `q6_region` задан как `0x2b00000` (`0x4a900000..0x4d400000`), что перекрывает `m3-dump`, `q6-etr-dump` и `q6-caldb`. Для MR47BE v2 размер `q6_region` обязательно ограничивается `0x2300000`.

---

## 3. Карта MMIO периферии SoC

| Базовый адрес | Размер | Блок / контроллер | Compatible / драйвер | Назначение |
|---|---|---|---|---|
| `0x0007b000` | `0x12c` | USB2 HS-PHY | `qcom,ipq5332-usb-hsphy` | Отключён (разъёма USB на плате нет) |
| `0x00080000` | `0x3000` | PCIe0 PARF | `qcom,pcie-ipq5332` | Не используется |
| `0x00088000` | `0x3000` | PCIe1 PARF (`+0x3000` MHI) | `qcom,pcie-ipq5332` | Конфигурация PCIe1 для QCN6274 |
| `0x00090000` | `0x64` | MDIO контроллер | `qcom,ipq4019-mdio` | Шина к QCA8386 (PHY 1..4, окна `0x10..0x18`) |
| `0x0009b000` | `0x800` | CMN PLL | `qcom,ipq5332-cmn-pll` | Опорные 200/300 МГц и SerDes-такты |
| `0x000a4000` | `0x721` | QFPROM (eFuse) | `qcom,ipq5332-qfprom` | Speed-bin CPU (`0x1d`), калибровка TSENS (`0x3a5..0x3e2`) |
| `0x000e3000` | `0x1000` | TRNG | `qcom,ipq5332-trng` | Аппаратный генератор случайных чисел |
| `0x004a8000` | `0x2000` | TSENS (SROT + TM) | `qcom,ipq5332-tsens` | 5 термодатчиков (`rfa0/1`, `misc`, `cpu-top`, `top-glue`) |
| `0x004b0000` | `0x1000` | PCIe0 / USB3 combo PHY | `qcom,ipq5332-uniphy-pcie-phy` | Не используется |
| `0x004b1000` | `0x1000` | PCIe1 Gen3 ×2 PHY | `qcom,ipq5332-uniphy-pcie-phy` | Активен (`num-lanes = 2`, QCN6274) |
| `0x004b1800` | `0x1000` | PCIe2 Gen3 ×1 PHY | `qcom,ipq5332-uniphy-pcie-phy` | Не используется |
| `0x01000000` | `0x300000` | TLMM (GPIO / Pinmux) | `qcom,ipq5332-tlmm` | 53 пина (`GPIO0..GPIO52`), контроллер прерываний |
| `0x01800000` | `0x80000` | GCC (Global Clock Ctrl) | `qcom,ipq5332-gcc` | Основные тактовые домены и сбросы SoC |
| `0x01905000` | `0x20000` | TCSR Mutex | `qcom,tcsr-mutex` | Аппаратные спинлоки (канал 3 — SMEM) |
| `0x01937000` | `0x21000` | TCSR Syscon | `qcom,tcsr-ipq5332` | `dload-mode` (`+0x6100`), мультиплексор USB/PCIe (`+0x10540`) |
| `0x01941010` | `0x20` | PWM | `qcom,ipq5332-pwm` | Отключён |
| `0x07804000` | `0x2000` | SDHCI / eMMC | `qcom,ipq5332-sdhci` | Отключён (на плате SPI-NAND) |
| `0x07884000` | `0x1d000` | BLSP BAM DMA | `qcom,bam-v1.7.0` | DMA для UART/SPI/I2C |
| `0x078af000` | `0x200` | BLSP1 UART0 | `qcom,msm-uartdm-v1.4` | Консоль `serial0` (`115200n8`) |
| `0x07984000` | `0x1c000` | QPIC BAM DMA | `qcom,bam-v1.7.4` | Каналы DMA 0 (tx), 1 (rx), 2 (cmd) для NAND |
| `0x079b0000` | `0x10000` | QPIC SPI-NAND | `qcom,ipq5332-snand` | Контроллер NAND + аппаратный BCH ECC (`24 МГц` IOM) |
| `0x07a00000` | `0x10000` | UNIPHY / PCS0 | `qcom,ipq5332-pcs` | SerDes 2500BASE-X к порту 0 QCA8386 (`eth0`) |
| `0x07a10000` | `0x10000` | UNIPHY / PCS1 | `qcom,ipq5332-pcs` | SerDes 2500BASE-X к порту 5 QCA8386 (`eth1`) |
| `0x0b000000` | `0x10000` | GICv2 + GICv2m | `qcom,msm-qgic2` | Контроллер прерываний + 3 фрейма MSI (`0xb00c000..0xb00efff`) |
| `0x0b017000` | `0x1000` | APSS Watchdog | `qcom,apss-wdt-ipq5332` | Таймаут 30 с |
| `0x0b111000` | `0x1000` | APCS Global / IPC | `qcom,ipq5332-apcs-apps-global` | Mailbox IPC к Q6 (ch 8 — GLINK, ch 9 — SMP2P) |
| `0x0b116000` | `0x40` | A53 PLL | `qcom,ipq5332-a53pll` | PLL процессорных ядер |
| `0x0b120000` | `0x9000` | Arch Timer MMIO | `arm,armv7-timer-mem` | Системный таймер (фрейм 0 активен) |
| `0x0c000000` | `0x1000000` | WCSS / Wi-Fi 2.4 ГГц | `qcom,ipq5332-wifi` | AHB-регистры `ath12k` (CE0..11, TCL, REO, WBM, RXDMA) |
| `0x0d100000` | `0x10000` | Q6v5 WCSS Remoteproc | `qcom,ipq5332-wcss-sec-pil` | Управление запуском/сбросом Q6 через TZ PAS |
| `0x18000000` | `0x8000000` | PCIe1 (DBI/Config/MMIO) | `qcom,pcie-ipq5332` | Domain 1: QCN6274 (`0001:01:00.0`, 2 линии Gen3) |
| `0x39b00000` | `0x80000` | NSSCC | `qcom,ipq5332-nsscc` | Такты и сбросы PPE, EDMA, MAC/RX/TX портов 1–2 |
| `0x3a000000` | `0xbef800` | PPE + EDMA | `qcom,ipq5332-ppe` / `edma` | Пакетный движок и DMA (12 TX rings, 4 RX rings) |

---

## 4. Функции вызова TrustZone (SCM / SMC), PAS и IPC с Q6

Все защищённые операции выполняются из EL1 (ядро Linux) в EL3 (QSEE / TrustZone) через инструкцию `SMC` по соглашению Qualcomm SCM (SIP Service Calls).

### 4.1 Вызовы SCM / PAS (Peripheral Authentication Service)

| Функция ядра | Service ID | Command ID | Аргументы / поведение | Назначение на IPQ5332 |
|---|---|---|---|---|
| `qcom_scm_pas_init_image()` | `0x02` (`SCM_SVC_PIL`) | `0x01` | `(pas_id, metadata_phys)` | Передаёт ELF-заголовок + hash-сегмент `.mdt` в TZ для проверки подписи |
| `qcom_scm_pas_mem_setup()` | `0x02` (`SCM_SVC_PIL`) | `0x02` | `(pas_id, addr, size)` | Выделяет и защищает XPU-регион DDR для сегментов прошивки |
| `qcom_scm_pas_auth_and_reset()` | `0x02` (`SCM_SVC_PIL`) | `0x05` | `(pas_id)` | Проверяет SHA-хэши всех `.bXX` сегментов и снимает Q6 со сброса |
| `qcom_scm_pas_shutdown()` | `0x02` (`SCM_SVC_PIL`) | `0x06` | `(pas_id)` | Останавливает подсистему (Root PD / User PD) и снимает блокировку памяти |
| `qcom_scm_pas_supported()` | `0x02` (`SCM_SVC_PIL`) | `0x07` | `(pas_id)` | Проверяет поддержку `pas_id` текущей сборкой TZ |
| `qcom_scm_io_readl()` / `writel()` | `0x05` (`SCM_SVC_IO`) | `0x01` / `0x02` | `(phys_addr [, val])` | Безопасное чтение/запись защищённых регистров через TZ |
| `qcom_scm_set_dload_mode()` | `0x01` (`SCM_SVC_BOOT`) | `0x10` | `(enable)` / TCSR `0x1937000+0x6100` | Управление режимом аварийного дампа (download mode) |
| `qcom_scm_qseecom_*` / `tz_log` | `0x06` (`SCM_SVC_INFO`) | `0x07` | Чтение кольцевого буфера TZ | Диагностика ошибок TZ (`2092`/`2093`: лог TZ при сбое старта Q6) |
| PSCI (`CPU_ON`, `SYSTEM_RESET`) | `0x84000000` (Std) | `0x03`, `0x09` | ARM PSCI 1.0 (`method = "smc"`) | Включение ядер CPU 1–3, перезагрузка, выключение |

### 4.2 Идентификаторы PAS, SMEM и IPC для Wi-Fi (WCSS / Q6)

| Идентификатор / канал | Значение | Файл / объект | Примечание |
|---|---|---|---|
| PAS ID Root PD (Q6 ядро) | `0x0d` (13) | `ath12k/IPQ5332/hw1.0/q6_fw0.mdt` | Загружается `qcom_q6v5_wcss_sec`; `p_offset` hash-сегмента `0x1000` (требует `mdt_loader` verbatim-передачу, патч `2090`) |
| PAS ID User PD (WLAN) | `0x22` (34) | `ath12k/IPQ5332/hw1.0/q6_fw1.mdt` | Загружается `ath12k` через `qcom_mdt_load()` |
| IU Firmware (без PAS auth) | — | `ath12k/IPQ5332/hw1.0/iu_fw.mdt` | Загружается `qcom_mdt_load_no_init()` |
| SMEM `bootargs` | `0x1fb` (507), ver `2` | `q6v5_wcss` | Передача параметров User PD в Q6 перед стартом |
| SMEM `crash_reason` | `421` (host `1`) | `qcom_q6v5` | Причина падения Q6 (патч `2035` выводит все NUL-сегменты + hex-хвост) |
| SMEM `smp2p-wcss` | `435` (`0x1b3`) / `428` (`0x1ac`) | `smp2p-wcss` | Битовые флаги состояния (`shutdown=0/8`, `stop=1/9`, `spawn=10`; вход: `fatal`, `ready`, `handover`, `stop-ack`) |
| APCS Mailbox | ch `8` (GLINK), ch `9` (SMP2P) | `mailbox@b111000` | Doorbell прерывания CPU -> Q6; обратные GIC SPI `417` (GLINK), `418` (SMP2P), `421` (wdog) |
| QMI / MLO WSI | `qcom,wsi-controller` на `wifi0` | `wifi0` <-> `wifi1` | Соединяет встроенный 2.4 ГГц и PCIe QCN6274 в единый `phy0` с аппаратным MLO |

---

## 5. Сеть: PPE, EDMA, PCS и коммутатор QCA8386

### 5.1 Каналы EDMA и прерывания (GIC SPI)

| Ресурс | Диапазон / значение | GIC SPI | Назначение |
|---|---|---|---|
| TX completion rings | `txcmpl_4 .. txcmpl_15` (12 колец) | `163 .. 174` (`0xa3 .. 0xae`) | Передача пакетов, распределены по ядрам CPU (`smp_affinity`) |
| RX descriptor rings | `rxdesc_12 .. rxdesc_15` (4 кольца) | `139 .. 142` (`0x8b .. 0x8e`) | Приём пакетов, 1:1 по 4 ядрам (RSS через per-port VLAN 4081–4084) |
| EDMA Misc IRQ | `misc` | `191` (`0xbf`) | Служебные ошибки DMA |
| EDMA resets | `edma_rst` (`0x12`), `edma_cfg_rst` (`0x13`) | `nsscc` | Оба сброса снимаются массивом (патч `0370`) |
| PPE Port 1 (`eth0`) | `2500base-x`, `pcs0_ch0` | `0x7a00000` | Conduit-порт DSA к порту 0 коммутатора QCA8386 |
| PPE Port 2 (`eth1`) | `2500base-x`, `pcs1_ch0` | `0x7a10000` | Второй внутренний линк к порту 5 QCA8386 (резерв) |

### 5.2 Коммутатор QCA8386 (QCA8084 в режиме switch) на шине MDIO (`0x90000`)

| Порт коммутатора | MDIO PHY | Интерфейс Linux | Режим / скорость | Назначение |
|---|---|---|---|---|
| Port 0 | — (CPU) | `eth0` (conduit) | `2500base-x` fixed-link | Магистраль к `ppe_port1`, QCA 2-byte tag + VLAN 4081..4084 |
| Port 1 | PHY `0x01` (`004d.d180`) | `wan` | Internal 2.5GBASE-T | Порт WAN |
| Port 2 | PHY `0x02` (`004d.d180`) | `lan1` | Internal 2.5GBASE-T | Порт LAN 1 |
| Port 3 | PHY `0x03` (`004d.d180`) | `lan2` | Internal 2.5GBASE-T | Порт LAN 2 |
| Port 4 | PHY `0x04` (`004d.d180`) | `lan3` | Internal 2.5GBASE-T | Порт LAN 3 |
| Регистры коммутатора | MDIO `0x10..0x17`, стр. `0x18` reg `0x0c` | `qcom,qca8386` (DSA) | 32-bit окно | Драйвер `qca8386.c` (`0462`), совместим по карте с QCA8337/ISISC |

### 5.3 Проверенные регистры коммутатора QCA8386 (живые значения на железе)

Доступ через непрямой MDIO: `page = (addr >> 8) & 0xffff` -> PHY `0x18` reg `0x0c`; `phy = 0x10 | ((addr >> 5) & 0x7)`; младшие 16 бит -> `addr & 0x1f`, старшие 16 бит -> `(addr & 0x1f) | 2`. Живой просмотр: `/sys/kernel/debug/90000.mdio-1:10/reg`.

| Смещение | Имя | Проверенные биты / значения | Назначение |
|---|---|---|---|
| `0x000` | `MASK_CTRL` | `0x00001700` (`[15:8]=0x17`) | Идентификатор чипа QCA8386 (`rev 0`) |
| `0x048` | `SERVICE_TAG` | `[17]` `STAG_MODE`, `[15:0]` TPID (`0x88a8`) | Включает 802.1ad QinQ (`0x000288a8`) для внешнего тега порта; в паре с PPE `0x20020=0x11f` и `0x1e0004=0x1` даёт одновременно 802.1Q VLAN и 4-ядерный аппаратный RSS |
| `0x078` | `MAX_FRAME_SIZE` | `0x000005f8` (`1528` Б) / `0x600` (`1536` Б) | Предел длины кадра с учётом FCS, 2×VLAN и 2Б QCA-заголовка |
| `0x098` | `HEADER_CTRL` | `0x00000000` (в U-Boot `0x0001aaaa`) | Отключает 2-байтный префикс типа перед QCA-заголовком |
| `0x09c` | `PORT0_HDR_CTRL` | `0x8` (TX-QCA, RX-VLAN) / `0xa` (TX+RX QCA) | `[3:2]` RX от CPU, `[1:0]` TX к CPU (`2` = ALL) |
| `0x420 + 8*p` | `PORT_VLAN_CTRL0` | `[27:16]` `CVID`, `[11:0]` `SVID` | Порты `1..4`: `0x0ff10ff1`..`0x0ff40ff4` (VID `4081..4084`) |
| `0x424 + 8*p` | `PORT_VLAN_CTRL1` | `[13:12]` `EG_MODE`, `[9]` `COREP_EN`, `[7]` `TLS_EN`, `[6]` `PROP_EN` | CPU `0`: `0x0200` (`UNMOD` + `COREP_EN`); порты `1..4`: `0x3080` (`UNTOUCHED` + `TLS_EN`, `PROP_EN=0`) |
| `0x60c` | `ATU_FUNC` | `[31]` `BUSY/REQ`, `[3:0]` cmd (`1`=flush) | Таблица MAC (ATU); запуск и опрос готовности по `BIT(31)` |
| `0x610` | `VTU_FUNC0` | `[20]` `VALID`, `[19]` `IVL`, `[17:4]` `EG_MODE` портов | Данные записи таблицы VLAN (VTU, формат QCA8k/ISISC) |
| `0x614` | `VTU_FUNC1` | `[31]` `BUSY/REQ`, `[27:16]` `VID`, `[2:0]` cmd | Команды VTU (`1`=flush, `2`=load, `3`=purge, `6`=read) |
| `0x620` | `GLOBAL_FW_CTRL0` | `BIT(10)` `CPU_PORT_EN` | Включение CPU-порта (`0`) в матрице коммутации |
| `0x624` | `GLOBAL_FW_CTRL1` | `0x01010101` | Затопление unknown UC/MC/BC/IGMP на CPU-порт `0` |
| `0x660 + 0xc*p` | `PORT_LOOKUP_CTRL` | `[20]` `LEARN`, `[18:16]` `STATE`, `[9:8]` `VLAN_MODE`, `[6:0]` `MEMBER` | `VLAN_MODE=1` (`FALLBACK`) сохраняет клиентский 802.1Q тег; `LEARN=0` на CPU-порту |
| `0x0c70..0x0c78` | `ROUTER_DEFV` | По 12 бит на порт (`shift 16*(p%2)`) | Дефолтный VID маршрутизации портов |
| `0x800000 + 0x40*p` | `CLK_PORT_BASE` | TX `+0x00`, RX `+0x20`, `BRANCH0/1` `+0x14/+0x18` | Тактовые генераторы MAC0..MAC4 (делители 312.5 МГц: `0x600`=2.5G, `0x604`=1G, `0x618`=100M) |
| `0x90f030` | `WORK_MODE_CFG` | `[5:0] = BIT(4)` (`0x10`) | Режим пакета QCA8084 -> plain switch (порт 4 на внутренний PHY) |

> Примечание: `GPIO16` в стоковом DTB указан как `phy-reset-gpio`. Переключать его из Linux без полной реинициализации тактов/SerDes пакета QCA8084 нельзя — это сбросит коммутатор и отключит все порты.
> Также для встроенного радио 2.4 ГГц (`ath12k` AHB) обязательно регистрировать прерывание `host2rxdma-host-buf-ring-mac1` (`GIC_SPI 581`, патч `744`), а в `ppe_port_set_maxframe()` учитывать `+ 2 * VLAN_HLEN` (патч `0467`) для полноразмерных пакетов 1500 Б с двойным тегом.

---

## 6. Распиновка GPIO (TLMM @ `0x01000000`, 53 пина)

| GPIO | Функция / pinmux | Активный уровень / подтяжка | Назначение на MR47BE v2 |
|---|---|---|---|
| `GPIO8..11` | `qspi_data` (8 mA) | bias-disable | Шина данных Quad SPI-NAND (`W25N01GW`) |
| `GPIO12` | `qspi_cs` (8 mA) | bias-disable | Chip Select SPI-NAND |
| `GPIO13` | `qspi_clk` (8 mA) | bias-disable | Тактовый сигнал SPI-NAND |
| `GPIO16` | `gpio` (не трогать в Linux) | — | Аппаратный сброс QCA8386 (поднят в U-Boot) |
| `GPIO17` | `gpio` | — | Прерывание линка QCA8386 в стоке (`link-intr-gpio`) |
| `GPIO18` | `blsp0_uart0` (8 mA) | pull-up | UART0 TX (контакт на разъёме J1) |
| `GPIO19` | `blsp0_uart0` (8 mA) | pull-up | UART0 RX (контакт на разъёме J1) |
| `GPIO24` | `gpio` | Active High | Светодиод `led-lan-3` (зелёный) |
| `GPIO27` | `mdc1` (8 mA) | bias-disable | MDIO1 Clock к QCA8386 |
| `GPIO28` | `mdio1` (8 mA) | pull-up | MDIO1 Data к QCA8386 |
| `GPIO30` | `gpio` | Active Low, pull-up | Кнопка `Reset` (`KEY_RESTART`, debounce 60 мс) |
| `GPIO31` | `gpio` | Active High | Светодиод `led-wan` (зелёный) |
| `GPIO32` | `gpio` | Active High | Светодиод `led-lan-1` (зелёный) |
| `GPIO33` | `gpio` | Active High | Светодиод `led-status-green` (индикатор работы) |
| `GPIO34` | `gpio` | Active High | Светодиод `led-status-red` (загрузка / ошибка / failsafe) |
| `GPIO39` | `gpio` | Active High | Светодиод `led-lan-2` (зелёный) |
| `GPIO46` | `pcie1_clk` (8 mA) | pull-up | PCIe1 `CLKREQ#` (QCN6274) |
| `GPIO47` | `gpio` (8 mA) | Active Low, output-low | PCIe1 `PERST#` (QCN6274) |
| `GPIO48` | `pcie1_wake` (8 mA) | pull-up | PCIe1 `WAKE#` (QCN6274) |

---

## 7. Разметка SPI-NAND (128 МиБ, 17 разделов MTD)

| MTD | Имя | Смещение | Размер | Режим | Содержимое |
|---|---|---|---|---|---|
| `mtd0` | `0:sbl1` | `0x0000000` | `0x180000` (1.5 МиБ) | RO | Первичный загрузчик SBL1 |
| `mtd1` | `0:mibib` | `0x0180000` | `0x100000` (1 МиБ) | RO | Таблица разделов Qualcomm MIBIB |
| `mtd2` | `0:bootconfig` | `0x0280000` | `0x080000` (512 КиБ) | RO | Конфигурация загрузки A/B (основная) |
| `mtd3` | `0:bootconfig1` | `0x0300000` | `0x080000` (512 КиБ) | RO | Конфигурация загрузки A/B (резервная) |
| `mtd4` | `0:qsee` | `0x0380000` | `0x240000` (2.25 МиБ) | RO | TrustZone (QSEE) |
| `mtd5` | `0:devcfg` | `0x05c0000` | `0x080000` (512 КиБ) | RO | Device Config для TZ |
| `mtd6` | `0:tme` | `0x0640000` | `0x080000` (512 КиБ) | RO | Trust Management Engine |
| `mtd7` | `0:cdt` | `0x06c0000` | `0x080000` (512 КиБ) | RO | Configuration Data Table (`Platform 8, Major 6`) |
| `mtd8` | `0:appsblenv` | `0x0740000` | `0x080000` (512 КиБ) | RW | Переменные U-Boot (`tp_boot_idx=0\|1`, `fw_env.config` offset `0x0`, size `0x40000`, sector `0x20000`) |
| `mtd9` | `0:appsbl` | `0x07c0000` | `0x140000` (1.25 МиБ) | RO | U-Boot + встроенный HTTP-сервер восстановления (`httpd`) |
| `mtd10` | `0:art` | `0x0900000` | `0x200000` (2 МиБ) | RO | Заводская радиокалибровка (уникальна для каждого экземпляра!) |
| `mtd11` | `secure-binary` | `0x0b00000` | `0x080000` (512 КиБ) | RO | Служебный раздел Mercusys |
| `mtd12` | `rootfs` | `0x0b80000` | `0x34c0000` (52.75 МиБ) | RW | **Слот A** (`tp_boot_idx=0`): UBI (`kernel`, `ubi_rootfs`, `rootfs_data`) |
| `mtd13` | `rootfs_1` | `0x4040000` | `0x34c0000` (52.75 МиБ) | RW | **Слот B** (`tp_boot_idx=1`): UBI (`kernel`, `ubi_rootfs`, `rootfs_data`) |
| `mtd14` | `tp_data` | `0x7500000` | `0x0a00000` (10 МиБ) | RO | Вендорский UBI (содержит `default-mac`, серийник, регион, PIN) |
| `mtd15` | `data` | `0x7f00000` | `0x080000` (512 КиБ) | RW | Резерв (в стоке пуст) |
| `mtd16` | `reserved_data` | `0x7f80000` | `0x080000` (512 КиБ) | RW | Резерв (в стоке пуст) |

---

## 8. Калибровка радио (`0:art`) и MAC-адреса (`tp_data`)

### 8.1 Карта раздела `0:art` (`mtd10`)

| Радио | Смещение в `0:art` | Точный размер | Файл в `/lib/firmware` | Эталон в стоке |
|---|---|---|---|---|
| IPQ5332 2.4 ГГц (AHB) | `0x01000` | `0x0f800` (63 488 Б) | `ath12k/IPQ5332/hw1.0/cal-ahb-c000000.wifi.bin` | `bdwlan.b12` (63 488 Б), поле длины в заголовке `0x1008` = `0xf800` |
| QCN6274 5 + 6 ГГц (PCIe1) | `0x58800` | `0x27800` (161 792 Б) | `ath12k/QCN9274/hw2.0/cal-pci-0001:01:00.0.bin` | `bdwlan.b1015` (161 792 Б) |

### 8.2 Схема распределения MAC-адресов

Базовый MAC (`base`) читается при загрузке (в `preinit`) из тома `tp_data` (`default-mac`).

| Интерфейс | Формула | Примечание |
|---|---|---|
| `br-lan` (`lan1..3`) | `base` | Заводской LAN MAC |
| `wan` | `base + 1` | Заводской WAN MAC |
| `radio0` (2.4 ГГц) / `phy0` | `base + 2` | Совпадает со стоком |
| `radio1` (5 ГГц) | `base + 3` | Совпадает с QCN6274 в стоке |
| `radio2` (6 ГГц) | `LA(base + 4)` | Локально администрируемый (бит `0x02`), исключает пересечение BSSID |

---

## 9. Загрузчик U-Boot, переключение слотов и формат SafeLoader v5

### 9.1 Управление слотами и восстановление

| Механизм | Команда / параметр | Действие |
|---|---|---|
| Активный слот | `fw_setenv tp_boot_idx 0` / `1` | `0` = Слот A (`mtd12 rootfs`), `1` = Слот B (`mtd13 rootfs_1`) |
| FIT-конфигурация | `config@mi01.6` | U-Boot выбирает DTB по `machid = 0x8060000` |
| Аргументы ядра | `ubi.block=0,ubi_rootfs root=/dev/ubiblock0_1 rootwait` | Монтирование squashfs через `ubiblock` поверх тома `ubi_rootfs` |
| U-Boot HTTP Recovery | Удерживать `Reset` ~10 с при подаче питания | Поднимает `http://192.168.1.1` (ПК на `192.168.1.x/24`), принимает официальные `.bin` из ZIP Mercusys |
| Вход в консоль U-Boot | Любая клавиша по UART в первые 1 с | Приглашение `IPQ5332#`, доступны `tftpboot`, `bootm`, `httpd`, `nand` |

### 9.2 Формат переходного образа SafeLoader v5 (установка через WebUI без UART)

Стоковый `nvrammanager` (`CheckUpgradeFile @ 0x40ff40`) проверяет заголовок файла обновления: если в `0x14` не указано `fw-type:Cloud`, включается режим `mode = 1` (проверка MD5 с солью, без проверки RSA-подписи и без проверки понижения версии).

| Смещение | Размер | Поле | Значение |
|---|---|---|---|
| `0x0000` | 4 Б | `total_size` | Большой порядок байт (BE): общий размер файла (выровнен по 128 КиБ) |
| `0x0004` | 16 Б | `md5` | MD5 всего файла при подставленной соли `7a2b15ed9b98596de504ab44ac2a9f4e` |
| `0x0014` | до `0x1000` | Заголовок SafeLoader | НЕ содержит `fw-type:Cloud` |
| `0x1014` | переменный | Список `fwup-ptn` | Записи по 44 Б: `support-list` (12 регионов `MR47BE v2`), `soft-version` (`soft_ver:9.9.9`) |
| `0x1398` (выровн.) | кратно `0x20000` | Тело UBI (`UBI#`) | Стандартный `factory.ubi` (тома `kernel` + `ubi_rootfs`), записывается `ubiformat` в неактивный слот |

---

## 10. Тактовые домены и сбросы (основные)

| Контроллер | Такты / частоты | Потребители |
|---|---|---|
| `xo_clk` -> `ref_48mhz_clk` -> `xo_board` | `48 МГц` -> `48 МГц` -> `24 МГц` | Опорный кварц Wi-Fi, CMN PLL, GCC, UART |
| `sleep_clk` | `32 кГц` | Watchdog, WCSS sleep |
| `a53pll` (`0xb116000`) | `1.1 ГГц` / `1.5 ГГц` | 4 × Cortex-A53 |
| `cmn_pll` (`0x9b000`) | `200 МГц`, `300 МГц`, `6 ГГц` VCO | NSSCC, PPE, UNIPHY PCS0/PCS1 |
| `GCC_QPIC_IO_MACRO_CLK` (`110`) | `24 МГц` (assigned) | SPI-NAND IO Macro (`W25N01GW`) |
| `GCC_WCSS_BCR` (`138`), `GCC_WCSS_Q6_BCR` (`147`) | Reset | Сброс подсистемы WCSS и ядра Q6 |
| `NSS_CC_PORT1_*` / `PORT2_*` | MAC / RX / TX + ARES | Порты PPE 1 и 2 (`2500base-x`) |
