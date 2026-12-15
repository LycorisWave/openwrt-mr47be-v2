# OpenWrt для Mercusys MR47BE v2 (IPQ5322 / IPQ5332)

[![ru](https://img.shields.io/badge/lang-ru-green.svg)](./README.md)
[![en](https://img.shields.io/badge/lang-en-blue.svg)](./docs/README.en.md)

Порт OpenWrt (ядро Linux 6.18.67, `qualcommbe/ipq53xx`) и консольный установщик для Wi-Fi 7 роутера Mercusys MR47BE v2.

Поддерживается установка без вскрытия корпуса и без UART (через штатный веб-интерфейс Mercusys), работа с двумя слотами NAND (A/B), откат на сток и настройка Wi-Fi 7 MLO в LuCI.

***

- [Быстрый старт](#быстрый-старт)
- [Что работает](#что-работает)
- [Скриншоты LuCI и MLO](#скриншоты-luci-и-mlo)
- [Способы установки](#способы-установки)
- [Два слота NAND (A / B) и режим 100%](#два-слота-nand-a--b-и-режим-100)
- [Краткая сводка по SoC IPQ5322 / IPQ5332](#краткая-сводка-по-soc-ipq5322--ipq5332)
- [Полезные данные по семейству IPQ53xx / QCA8386](./docs/USEFUL-DATA.md)
- [Разборка, UART и подключение антенн](#разборка-uart-и-подключение-антенн)
- [Известные нерешённые проблемы](./docs/KNOWN-ISSUES.md)
- [Восстановление и откат на сток](#восстановление-и-откат-на-сток)
- [Сборка из исходников](#сборка-из-исходников)

***

## Быстрый старт

1. Скачайте архив установщика под вашу ОС (Windows x64/x86/ARM64 или Linux x64/x86/ARM64) из раздела [Releases](../../releases).
2. Подключите ПК кабелем к любому LAN-порту роутера.
3. Запустите `install-openwrt.cmd` (Windows) или `./install-openwrt.sh` (Linux).
4. Выберите язык интерфейса (поддерживаются 26 европейских языков, китайский и японский).
5. Выберите режим `[1] Стоковая панель Mercusys (HTTP API · без UART)` и введите IP роутера и пароль от его веб-панели.
6. Установщик зальёт переходной образ OpenWrt в неактивный слот NAND (стоковая прошивка во втором слоте останется нетронутой), переключит `tp_boot_idx` и после перезагрузки предложит снять резервную копию разделов NAND (с проверкой SHA-256).

После первого запуска OpenWrt доступна по адресу `http://192.168.1.1` (логин `root`, пароль пустой).

---

## Что работает

| Компонент | Статус | Детали |
|---|---|---|
| Wi-Fi 2.4 ГГц (IPQ5332 Q6/WCSS) | Работает | `ath12k` AHB, `802.11be`, калибровка `0:art` (`0x1000`, `0xf800`) |
| Wi-Fi 5 ГГц (QCN6274 PCIe1) | Работает | `ath12k` PCI, `802.11be`, до 160 МГц |
| Wi-Fi 6 ГГц (QCN6274 PCIe1) | Работает | `ath12k` PCI, `802.11be`, до 320 МГц, калибровка `0:art` (`0x58800`, `0x27800`) |
| Wi-Fi 7 MLO (Multi-Link Operation) | Работает | Аппаратный WSI (`wifi0` <-> `wifi1`), единый `phy0`, пакет `luci-app-mlo` встроен в прошивку (**Multi-Link (MLO)** в LuCI) |
| Роуминг и радио | Работает | `802.11r/k/v/MBO`, `wifi-nr-sync` (сохраняет внешние записи), AQL, `beacon_int` от 25 TU, `fw_ini_cfg.bin`, исправленный REO flush |
| Ethernet 4 × 2.5 Гбит/с + VLAN | Работает | Настоящий DSA-драйвер `qca8386` (`wan`, `lan1..lan3`), одновременная работа **802.1Q VLAN** (`wan.XXX`, `lanX.XXX`, `br-lan.XXX`, Bridge VLAN filtering) и 4-ядерного PPE/EDMA RSS через 802.1ad (`0x88a8`) QinQ |
| Заводские MAC-адреса | Работает | Читаются из `tp_data` в `preinit`, без пересечений между диапазонами |
| Dual-boot (Слот A / Слот B) | Работает | `sysupgrade` пишет в выбранный слот с проверкой SHA-256; переключение через `tp_boot_idx` |
| Светодиоды и кнопка Reset | Работает | `led-wan` (31), `lan1` (32), `lan2` (39), `lan3` (24), `status-green` (33), `status-red` (34), Reset (30) |
| Установщик без UART | Работает | HTTP API стоковой панели (AES-CBC + RSA-OAEP/GDPR) + SSH менеджер разделов |
| Пакеты `apk` | Работает | Несуществующий target-фид отключён, официальные `aarch64_cortex-a53` фиды обновляются без 404 |

---

## Скриншоты LuCI и MLO

В отличие от стандартного OpenWrt, где MLO приходится собирать вручную правкой UCI, в прошивку встроен отдельный интерфейс **Сеть -> Беспроводная сеть -> Multi-Link (MLO)**: создание AP MLD, выбор активных линков (2.4 / 5 / 6 ГГц), настройка ширины канала и мощности на каждый диапазон, список MLO-клиентов.

### Вкладка Multi-Link (MLO) — 2.4 + 5 + 6 ГГц (320 МГц)

![LuCI Multi-Link Operation (MLO)](./docs/img/luci-mlo-overview.png)

### Настройка линков внутри MLO-сети

![Настройка линков MLO](./docs/img/luci-mlo-links.png)

### Обзор беспроводных интерфейсов

![Обзор Wi-Fi в LuCI](./docs/img/luci-wireless.png)

---

## Способы установки

Консольный установщик (`installer/mr47be_terminal.py`) объединяет 6 режимов:

| Режим | Когда использовать | Нужен UART? |
|---|---|---|
| `[1] Стоковая панель Mercusys` | Первая установка поверх официальной прошивки Mercusys | Нет |
| `[2] Обновить OpenWrt (Upgrade)` | Обновление OpenWrt с **сохранением всех настроек** (`/etc/config`) по SSH | Нет |
| `[3] OpenWrt (SSH)` | Управление слотами A/B, установка, откат на сток, режим 100%, бэкап | Нет |
| `[4] UART + Ethernet` | Загрузка `initramfs` по TFTP в ОЗУ и запись NAND при проблемах с сетью | Да |
| `[5] Только UART` | Аварийная работа через последовательный порт (115200 8N1) | Да |
| `[6] Восстановление U-Boot HTTP` | Прошивка официального `.zip` Mercusys через `http://192.168.1.1` (Reset или UART) | Опционально |

---

## Два слота NAND (A / B) и режим 100%

SPI-NAND объёмом 128 МиБ разбит заводским `0:mibib` на два одинаковых системных слота:

| Слот | Раздел MTD | Имя | Размер | Значение `tp_boot_idx` |
|---|---|---|---|---|
| Слот A | `mtd12` | `rootfs` | 52.75 МиБ | `0` |
| Слот B | `mtd13` | `rootfs_1` | 52.75 МиБ | `1` |

В менеджере разделов установщика можно:
- записать в любой из слотов OpenWrt, стоковую прошивку, резервную копию или произвольный `.bin` / `.ubi`;
- переключать активный слот загрузки (`tp_boot_idx`) без перепрошивки;
- **отдать 100% памяти OpenWrt** — неиспользуемый слот (52.75 МиБ) форматируется в UBIFS (`mr47be_data`) и автоматически монтируется в `/mnt/extra` без правки `0:mibib` и U-Boot (обратимо в любой момент).

---

## Краткая сводка по SoC IPQ5322 / IPQ5332

Полный технический справочник со всеми адресами MMIO, картой DDR4, вызовами TrustZone SMC/SCM/PAS, каналами SMEM/SMP2P, регистрами QCA8386/EDMA, распиновкой GPIO, картой `0:art`, форматом SafeLoader v5 и тактовыми доменами вынесен в отдельный документ:

-> **[docs/IPQ5332-REFERENCE.md](./docs/IPQ5332-REFERENCE.md)** (полные таблицы MMIO, регистров QCA8386, GPIO, MTD, SMC/PAS)
-> **[docs/USEFUL-DATA.md](./docs/USEFUL-DATA.md)** (устройство памяти DDR4, CPU/Q6, QinQ VLAN, SPI-NAND и практические заметки для энтузиастов)

| Подсистема | Ключевые параметры |
|---|---|
| CPU / RAM | 4 × Cortex-A53 (`1.1 / 1.5 ГГц`), 1 ГиБ DDR4 (`0x40000000..0x7fffffff`) |
| Флеш | Winbond `W25N01GWZEIG` SPI-NAND 128 МиБ, page 2048, OOB 64, PEB 128 КиБ, BCH 4-bit / 512 |
| Резервы памяти | `tzapp@49b00000` (6M), `smem@4a800000` (1M), `wcss@4a900000` (35M), `host-ddr@4b500000` (23M), `q6-caldb@4ce00000` (5M), `mlo-global-mem@4db00000` (18M), `qcn9274@4ed00000` (50M) |
| TrustZone / PAS | `SCM_SVC_PIL (0x02)`: `init_image (0x01)`, `mem_setup (0x02)`, `auth_and_reset (0x05)`, `shutdown (0x06)`; PAS ID `0x0d` (Root PD), `0x22` (User PD) |
| Сеть | PPE `0x3a000000`, EDMA (12 TX + 4 RX), PCS0/1 `0x7a00000`/`0x7a10000`, MDIO `0x90000` -> QCA8386 (`0x10..0x18`, PHY 1..4) |
| Калибровка `0:art` | 2.4 ГГц: offset `0x1000`, len `0xf800`; 5+6 ГГц: offset `0x58800`, len `0x27800` |
| UART | J1 (`115200 8N1`, 3.3V TTL): от стрелки `-> () () J1 () ()` = `RX`, `TX`, `GND`, `3.3V` (3.3V не подключать) |

---

## Разборка, UART и подключение антенн

> Для обычной установки OpenWrt через штатную веб-панель Mercusys вскрывать корпус **не нужно**. Раздел ниже нужен для подключения UART, аппаратного восстановления или повторной сборки.

### Винты под резиновыми ножками

Под четырьмя резиновыми ножками на нижней крышке находятся 4 винта корпуса.

- Каждый винт расположен только во **внутренней половине** ножки (ближе к центру корпуса).
- Полностью отклеивать ножку **не нужно** — достаточно аккуратно поддеть и отогнуть внутренний край.

![4 винта под резиновыми ножками](./docs/img/hw/01-bottom-feet-screws.jpg)

### Защёлки корпуса

По всему периметру корпуса идут пластиковые защёлки (4 на каждой длинной стороне и по 2 на коротких торцах).

- Вскрывать пластиковой лопаткой или медиатором по шву, начиная с длинной стороны.
- Не заводить инструмент глубоко внутрь, чтобы не задеть антенные кабели вдоль стенок.

![Расположение защёлок корпуса](./docs/img/hw/02-case-clips.jpg)

### Общий вид платы (сторона BOTTOM)

После снятия крышки плата лежит стороной **`BOTTOM`** вверх.

- Разъём UART (`J1`) находится на **обратной** стороне платы (`TOP`) в углу, отмеченном красной рамкой.
- Перед снятием платы запомните прокладку длинного оранжевого и чёрного кабелей поверх радиатора.

![Общий вид платы и расположение UART](./docs/img/hw/03-board-bottom-overview.jpg)

### Радиатор и правильная установка 4 винтов

Две половины радиатора стягиваются через плату четырьмя винтами. При сборке важно не перепутать стороны:

- **Шляпки всех 4 винтов должны быть со стороны `BOTTOM`** (ориентир — белая маркировка `BOTTOM` на краю платы).
- Резьбовые втулки запрессованы в радиатор со стороны **`TOP`** — винты вкручиваются со стороны `BOTTOM` в эти втулки.

![Сторона BOTTOM и шляпки 4 винтов радиатора](./docs/img/hw/04-heatsink-bottom-screws.jpg)

![Сторона TOP и резьбовая втулка радиатора](./docs/img/hw/05-heatsink-top-screws.jpg)

### Разъём UART (J1) и распиновка контактов

Разъём `J1` расположен на стороне **`TOP`** рядом с маркировкой `TOP`, кнопкой `Reset` и разъёмом питания DC.

- Параметры порта: **`115200 8N1`**, уровни **3.3V TTL** (адаптер на 5V использовать нельзя).
- Рядом с первым отверстием на плате нанесена белая **стрелка (`->`)**, а посередине рамки — маркировка `J1`. Отсчёт отверстий идёт **начиная от стрелки**:

```text
-> (1)  (2)   J1   (3)   (4)
   RX   TX         GND  3.3V
```

| № от стрелки | Контакт на плате (`J1`) | Куда подключать на USB-UART адаптере | Назначение / примечание |
|---|---|---|---|
| **1** (у стрелки `->`) | **`RX`** (`GPIO19`) | **`TX`** адаптера | Приём данных роутером (подключение крест-накрест) |
| **2** | **`TX`** (`GPIO18`) | **`RX`** адаптера | Вывод консоли U-Boot и Linux с роутера |
| **3** | **`GND`** | **`GND`** адаптера | Общая земля |
| **4** | **`3.3V`** | **НЕ подключать** | Линия питания платы; роутер питается от своего БП 12V |

![Сторона TOP, разъём UART J1 и кнопка Reset](./docs/img/hw/06-pcb-top-uart.jpg)

![Распиновка каждого контакта UART J1 от стрелки](./docs/img/hw/06b-uart-j1-pinout.jpg)

### Карта подключения 6 антенн (IPEX / U.FL)

Все 6 коаксиальных разъёмов расположены в ряд вдоль одного края платы (сторона `BOTTOM`). Номера разъёмов совпадают с диапазонами: `J2x` = **2.4 ГГц**, `J5x` = **5 ГГц**, `J6x` = **6 ГГц**:

| Разъём | Диапазон | Цвет кабеля | Антенна на корпусе (вид снизу при вскрытии, порты сверху) |
|---|---|---|---|
| `J22` | **2.4 ГГц** | Серый (короткий) | Задняя 2 (у WAN / LAN) |
| `J21` | **2.4 ГГц** | Серый (длинный) | Правый торец (сторона DC / Reset) |
| `J62` | **6 ГГц** | Оранжевый (короткий) | Задняя 1 (крайняя левая, у WAN) |
| `J61` | **6 ГГц** | Оранжевый (длинный) | Задняя 4 (крайняя правая, у DC / Reset) |
| `J52` | **5 ГГц** | Чёрный (длинный) | Задняя 3 (у LAN / DC) |
| `J51` | **5 ГГц** | Чёрный (короткий) | Левый торец (сторона WAN) |

![Схема 6 антенн на корпусе (2.4 / 5 / 6 ГГц и разъёмы J21..J62)](./docs/img/hw/07b-antennas-housing-diagram.png)

![Карта подключения 6 антенн](./docs/img/hw/07-antennas-map.jpg)

![Крупный план разъёмов J21, J62, J61, J52](./docs/img/hw/08-antennas-macro.jpg)

**Осторожно с разъёмами IPEX / U.FL:** ответные площадки на плате хрупкие — при рывке вбок или за провод разъём легко отрывается вместе с контактными пятаками. Поддевайте металлическое основание пластиковой лопаткой строго **вертикально вверх**, а при сборке сначала точно совместите по центру и мягко нажмите сверху до щелчка.

![Предупреждение о хрупкости разъёмов U.FL](./docs/img/hw/09-ufl-warning.jpg)

---

## Восстановление и откат на сток

- **Через OpenWrt SSH (без вскрытия и без Reset):** режим `[2]` -> выбрать неактивный слот -> `[2] Оригинальная прошивка` -> записать UBI или резервную копию `slot-a.bin` / `slot-b.bin`, сделать слот активным и перезагрузить.
- **Через U-Boot HTTP (если OpenWrt не загружается):** отключить питание, зажать кнопку `Reset`, подать питание и держать ~10 секунд -> на `http://192.168.1.1` откроется веб-сервер U-Boot. В установщике режим `[5]` сам загрузит официальный ZIP Mercusys.
- **Не трогайте разделы `0:sbl1`, `0:mibib`, `0:qsee`, `0:appsbl`, `0:art`, `tp_data`.** Обязательно сохраняйте резервную копию `0:art` и `tp_data` сразу после первой установки.

---

## Сборка из исходников

Сборка выполняется в Linux или WSL2 (Ubuntu / Debian) на базе дерева OpenWrt `perceival/openwrt-flint3` (коммит `b442595547`, ядро `6.18.67`, target `qualcommbe/ipq53xx`, профиль `mercusys_mr47be-v2`).

### 1. Установка зависимостей (Debian / Ubuntu)

```bash
sudo apt update
sudo apt install -y build-essential clang flex bison g++ gawk gcc-multilib \
  gettext git libncurses-dev libssl-dev python3-setuptools rsync swig \
  unzip zlib1g-dev file wget
```

### 2. Клонирование базового дерева и этого репозитория

```bash
git clone https://github.com/perceival/openwrt-flint3.git
git clone https://github.com/LycorisWave/openwrt-mr47be-v2.git

cd openwrt-flint3
git checkout b442595547

./scripts/feeds update -a
./scripts/feeds install -a
```

### 3. Перенос файлов из `firmware/` в дерево OpenWrt

Из каталога `openwrt-flint3` скопируйте файлы проекта (`SRC=../openwrt-mr47be-v2/firmware`):

```bash
SRC=../openwrt-mr47be-v2/firmware

cp "$SRC/dts/ipq5332-mr47be-v2.dts"              target/linux/qualcommbe/dts/
cp "$SRC/image/ipq53xx.mk"                       target/linux/qualcommbe/image/
cp -a "$SRC/base-files/."                        target/linux/qualcommbe/ipq53xx/base-files/
cp "$SRC/base-files-core/sysupgrade"             package/base-files/files/sbin/sysupgrade
cp "$SRC/files-6.18/drivers/net/dsa/qca/qca8386.c" target/linux/qualcommbe/files-6.18/drivers/net/dsa/qca/

cp "$SRC/patches-6.18/"*.patch                   target/linux/qualcommbe/patches-6.18/
cp "$SRC/patches-qualcommbe/"*.patch             target/linux/qualcommbe/patches-6.18/
cp "$SRC/patches-mac80211/"*.patch               package/kernel/mac80211/patches/ath12k/

rm -rf package/luci-app-mlo
cp -a "$SRC/packages/luci-app-mlo"               package/luci-app-mlo

cp "$SRC/config/kernel-6.18"                     target/linux/generic/kernel-6.18
cp "$SRC/config/feeds.mk"                        include/feeds.mk
cp "$SRC/config/qualcommbe_ipq53xx"              package/boot/uboot-tools/uboot-envtools/files/qualcommbe_ipq53xx
```

Таблица соответствия каталогов `firmware/`:

| Откуда (`firmware/...`) | Куда (в дереве `openwrt-flint3`) |
|---|---|
| `dts/ipq5332-mr47be-v2.dts` | `target/linux/qualcommbe/dts/` |
| `image/ipq53xx.mk` | `target/linux/qualcommbe/image/` |
| `base-files/*` | `target/linux/qualcommbe/ipq53xx/base-files/` |
| `base-files-core/sysupgrade` | `package/base-files/files/sbin/sysupgrade` |
| `files-6.18/drivers/net/dsa/qca/qca8386.c` | `target/linux/qualcommbe/files-6.18/drivers/net/dsa/qca/` |
| `patches-6.18/*.patch` | `target/linux/qualcommbe/patches-6.18/` |
| `patches-qualcommbe/*.patch` | `target/linux/qualcommbe/patches-6.18/` |
| `patches-mac80211/*.patch` | `package/kernel/mac80211/patches/ath12k/` |
| `packages/luci-app-mlo/` | `package/luci-app-mlo/` |
| `config/kernel-6.18` | `target/linux/generic/kernel-6.18` |
| `config/feeds.mk` | `include/feeds.mk` |
| `config/qualcommbe_ipq53xx` | `package/boot/uboot-tools/uboot-envtools/files/qualcommbe_ipq53xx` |
| `config/diffconfig.seed` / `config/dot-config` | `.config` |

### 4. Конфигурация и добавление модулей ядра (`kmod-*`)

Для полной копии релизной сборки используйте `dot-config`, для минимальной базы под свой набор пакетов — `diffconfig.seed`:

```bash
cp "$SRC/config/dot-config" .config
make defconfig
```

Чтобы добавить дополнительные модули ядра или пакеты:

```bash
make menuconfig
```

- Нужные модули ядра находятся в разделе **`Kernel modules`**.
- Клавиша **`Y`** (`[*]`) — вшить модуль сразу в образ прошивки.
- Клавиша **`M`** (`[M]`) — собрать модуль отдельным `.apk` в `bin/targets/qualcommbe/ipq53xx/packages/` (без включения в rootfs).
- **Важно про `vermagic`:** любые изменения опций ядра меняют `vermagic`, поэтому после добавления `kmod-*` прошивайте собранный `squashfs-sysupgrade.bin` целиком. Если нужно дособрать отдельный модуль `[M]` под уже установленный релиз без перепрошивки, берите ровно `dot-config` без изменения встроенных опций ядра.

### 5. Сборка образов

```bash
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
make -j$(nproc)
```

> В WSL2 строка `export PATH=...` обязательна: Windows-пути с пробелами (вроде `Program Files`) ломают `find -execdir` на этапе `package/install`.

Готовые образы появляются в `bin/targets/qualcommbe/ipq53xx/`:
- `openwrt-qualcommbe-ipq53xx-mercusys_mr47be-v2-squashfs-sysupgrade.bin` — обновление через LuCI, `sysupgrade` или установщик по SSH;
- `openwrt-qualcommbe-ipq53xx-mercusys_mr47be-v2-squashfs-factory.ubi` — сырой UBI-образ (из него собирается `mr47be-factory-webui.bin`);
- `openwrt-qualcommbe-ipq53xx-mercusys_mr47be-v2-initramfs.itb` — образ в ОЗУ для TFTP / UART;
- `packages/*.apk` — собранные модули ядра и пакеты.

### 6. Сборка переходного образа для стоковой панели Mercusys (опционально)

```bash
python3 ../openwrt-mr47be-v2/installer/mr47be_terminal.py \
  --build-webui bin/targets/qualcommbe/ipq53xx/openwrt-qualcommbe-ipq53xx-mercusys_mr47be-v2-squashfs-factory.ubi
```
